"""Recalculation from the recorder's statistics and the day-ahead prices."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import logging

import aiohttp

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .calc import Comparison, compare, grid_stat_ids, hourly_spot, period_start
from .const import (
    CONF_COUNTRY,
    CONF_EXTRA_FEE,
    CONF_GRID_ENTITY,
    CONF_MARKUP,
    CONF_PRICE,
    COUNTRIES,
    DEFAULT_COUNTRY,
    DEFAULT_EXTRA_FEE,
    DOMAIN,
    HISTORY_MONTHS,
    PRICE_API,
    PRICE_STORE_KEY,
    STORAGE_VERSION,
    UPDATE_INTERVAL_HOURS,
)

_LOGGER = logging.getLogger(__name__)

CHUNK_DAYS = 366  # one request covers a whole year
HOUR = 3600
# Hours with grid import but no spot price (the API answered without them):
# asked again in one request, at most this often per bidding zone.
GAP_RETRY_HOURS = 24


@dataclass
class TariffData:
    """Result of one calculation run."""

    comparison: Comparison
    current_month: str
    last_month: str
    fixed_price: float  # currency/kWh
    markup: float  # currency/kWh
    vat: float
    extra_fee: float  # currency/month
    country: str
    grid_ids: list[str]
    price_complete: bool  # False: some hours had no spot price
    calculated_at: str
    # dynamic end price per hour from today 00:00 local, today and (from
    # about 13:00) tomorrow: [(hour start, currency/kWh incl. VAT and markup)]
    upcoming: list[tuple[int, float]] = field(default_factory=list)


async def async_grid_ids(hass: HomeAssistant, settings: dict) -> list[str]:
    """Grid import statistics: the chosen meter, else the energy dashboard's."""
    if settings.get(CONF_GRID_ENTITY):
        return [settings[CONF_GRID_ENTITY]]
    try:
        from homeassistant.components.energy.data import async_get_manager

        manager = await async_get_manager(hass)
        prefs = manager.data or {}
    except Exception:  # noqa: BLE001 - energy not set up: nothing to read
        _LOGGER.debug("Energy dashboard prefs not available", exc_info=True)
        return []
    return grid_stat_ids(prefs.get("energy_sources", []))


class TariffCoordinator(DataUpdateCoordinator[TariffData]):
    """Compares both tariffs every few hours."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=UPDATE_INTERVAL_HOURS),

        )
        self._store: Store = Store(hass, STORAGE_VERSION, PRICE_STORE_KEY)
        self._cache: dict | None = None  # {bzn: {"from", "until", "prices": {hour: €/kWh}}}

    @property
    def settings(self) -> dict:
        return {**self.config_entry.data, **self.config_entry.options}

    # --- spot prices -------------------------------------------------------

    async def _fetch_chunk(self, bzn: str, start: int, end: int) -> dict[int, float]:
        session = async_get_clientsession(self.hass)
        params = {
            "bzn": bzn,
            "start": datetime.fromtimestamp(start, dt_util.UTC).strftime("%Y-%m-%dT%H:%MZ"),
            "end": datetime.fromtimestamp(end, dt_util.UTC).strftime("%Y-%m-%dT%H:%MZ"),
        }
        async with asyncio.timeout(60):
            resp = await session.get(PRICE_API, params=params)
            resp.raise_for_status()
            data = await resp.json()
        unit = str(data.get("unit", "")).replace(" ", "").upper()
        if unit and unit != "EUR/MWH":
            raise ValueError(f"Unexpected price unit {data.get('unit')}")
        spot = hourly_spot(data.get("unix_seconds") or [], data.get("price") or [])
        # the API includes the end; keep the hours of this chunk only
        return {h: p for h, p in spot.items() if start <= h < end}

    @staticmethod
    def _loaded_until(prices: dict[int, float], have_from: int, have_until: int) -> int:
        """The newer end counts as loaded only up to the last real price."""
        last = max((h for h in prices if h < have_until), default=None)
        return have_from if last is None else max(have_from, min(have_until, last + HOUR))

    async def _async_spot(
        self, bzn: str, start: int, end: int, needed: set[int] | frozenset[int] = frozenset()
    ) -> tuple[dict[int, float], bool]:
        """Hourly spot prices for [start, end), from the cache plus new data.

        The cached range only grows up to the last hour with a real price, so
        an empty or short answer is asked again next time. Hours in `needed`
        (hours with grid import) that still have no price inside the cached
        range are asked again in one request, GAP_RETRY_HOURS after they were
        first seen and then at most that often.

        Returns the prices and whether every fetch worked.
        """
        if self._cache is None:
            self._cache = await self._store.async_load() or {}
        entry = self._cache.get(bzn) or {}
        prices = {int(h): p for h, p in (entry.get("prices") or {}).items()}
        have_from, have_until = entry.get("from"), entry.get("until")
        gap_try = entry.get("gap_try")

        ok = True
        try:
            if have_from is None or have_until is None or have_until < start:
                have_from = have_until = start
            # older hours first (backwards from what we have), then newer ones;
            # the cached range grows with every chunk, so a failure keeps it
            while have_from > start:
                chunk_start = max(have_from - CHUNK_DAYS * 86400, start)
                prices.update(await self._fetch_chunk(bzn, chunk_start, have_from))
                have_from = chunk_start
            while have_until < end:
                chunk_end = min(have_until + CHUNK_DAYS * 86400, end)
                prices.update(await self._fetch_chunk(bzn, have_until, chunk_end))
                have_until = chunk_end
            have_until = self._loaded_until(prices, have_from, have_until)
            # hours with import but without a price inside the loaded range
            gaps = [h for h in needed if have_from <= h < have_until and h not in prices]
            now = dt_util.utcnow().timestamp()
            if not gaps:
                gap_try = None
            elif gap_try is None:
                gap_try = now  # first seen: the API may fill them later
            elif now - gap_try >= GAP_RETRY_HOURS * HOUR:
                gap_try = now
                lo = min(gaps)
                hi = min(max(gaps) + HOUR, lo + CHUNK_DAYS * 86400)
                _LOGGER.debug("Asking again for %d hours without a price for %s", len(gaps), bzn)
                prices.update(await self._fetch_chunk(bzn, lo, hi))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.warning("Could not load day-ahead prices for %s: %s", bzn, err)
            ok = False

        have_from = max(have_from, start)  # drop what fell out of the window
        have_until = self._loaded_until(prices, have_from, have_until)
        prices = {h: p for h, p in prices.items() if h >= have_from}
        self._cache[bzn] = {
            "from": have_from,
            "until": have_until,
            "gap_try": gap_try,
            "prices": {str(h): p for h, p in prices.items()},
        }
        await self._store.async_save(self._cache)
        return prices, ok

    async def _async_upcoming(self, bzn: str, vat: float, markup: float) -> list[tuple[int, float]]:
        """Day-ahead prices for today and tomorrow (local time), as end prices.

        A small request on every update; a failure only hides the day curve.
        """
        today = dt_util.start_of_local_day()
        # up to midnight after tomorrow, local time: 47, 48 or 49 hours when
        # the clocks change
        end = dt_util.start_of_local_day(today + timedelta(hours=60))
        start = int(today.timestamp())
        try:
            spot = await self._fetch_chunk(bzn, start, int(end.timestamp()))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("No day-ahead prices for today: %s", err)
            return []
        return [(h, spot[h] * (1 + vat) + markup) for h in sorted(spot)]

    async def async_refresh_upcoming(self, _now=None) -> None:
        """Hourly: fetch the day curve again when a day is missing.

        Tomorrow's prices come out around 13:00; without this they would show
        only with the next full update, up to 6 hours later. The data is
        replaced in place, so the 6-hour schedule of the full update stays.
        """
        data = self.data
        if data is None:
            return
        today = dt_util.start_of_local_day()
        tomorrow = dt_util.start_of_local_day(today + timedelta(hours=36))
        hours = [h for h, _ in data.upcoming]
        have_today = any(today.timestamp() <= h < tomorrow.timestamp() for h in hours)
        have_tomorrow = any(h >= tomorrow.timestamp() for h in hours)
        if have_today and (have_tomorrow or dt_util.now().hour < 13):
            return
        info = COUNTRIES.get(data.country, COUNTRIES[DEFAULT_COUNTRY])
        upcoming = await self._async_upcoming(info["bzn"], data.vat, data.markup)
        if not upcoming or upcoming == data.upcoming:
            return
        self.data = replace(data, upcoming=upcoming)
        self.async_update_listeners()

    # --- grid import -------------------------------------------------------

    async def _async_hourly_import(self, ids: list[str], start, end) -> dict[int, float]:
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass, start, end, set(ids), "hour", {"energy": "kWh"}, {"change"},
        )
        hourly: dict[int, float] = {}
        for stat_rows in rows.values():
            for row in stat_rows:
                change = row.get("change")
                if change is None:
                    continue
                start_ts = row["start"]
                hour = int(start_ts.timestamp() if hasattr(start_ts, "timestamp") else start_ts)
                hourly[hour] = hourly.get(hour, 0.0) + change
        return hourly

    # --- update ------------------------------------------------------------

    async def _async_update_data(self) -> TariffData:
        settings = self.settings
        country = str(settings.get(CONF_COUNTRY) or DEFAULT_COUNTRY).upper()
        info = COUNTRIES.get(country, COUNTRIES[DEFAULT_COUNTRY])
        fixed_price = float(settings[CONF_PRICE]) / 100
        markup = float(settings.get(CONF_MARKUP, info["markup"])) / 100
        extra_fee = float(settings.get(CONF_EXTRA_FEE, DEFAULT_EXTRA_FEE))

        ids = await async_grid_ids(self.hass, settings)
        if not ids:
            raise UpdateFailed("No grid import meter: add one in the energy dashboard")

        end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        # whole calendar months, the same 12 the card shows as bars
        start = dt_util.as_utc(period_start(dt_util.now(), HISTORY_MONTHS))
        hourly = await self._async_hourly_import(ids, start, end)
        if hourly:
            start_ts = min(hourly)
        else:
            start_ts = int(end.timestamp())
        spot, ok = await self._async_spot(info["bzn"], start_ts, int(end.timestamp()), set(hourly))
        if hourly and not spot:
            raise UpdateFailed("Day-ahead prices could not be loaded")

        tz = dt_util.get_default_time_zone()
        result = compare(
            hourly, spot, fixed_price, markup, info["vat"], extra_fee, tz, int(end.timestamp())
        )
        upcoming = await self._async_upcoming(info["bzn"], info["vat"], markup)
        now_local = dt_util.now()
        first_of_month = now_local.replace(day=1)
        last_month = (first_of_month - timedelta(days=1)).strftime("%Y-%m")
        return TariffData(
            comparison=result,
            current_month=now_local.strftime("%Y-%m"),
            last_month=last_month,
            fixed_price=fixed_price,
            markup=markup,
            vat=info["vat"],
            extra_fee=extra_fee,
            country=country,
            grid_ids=ids,
            price_complete=ok and result.missing_kwh == 0,
            calculated_at=dt_util.utcnow().isoformat(),
            upcoming=upcoming,
        )
