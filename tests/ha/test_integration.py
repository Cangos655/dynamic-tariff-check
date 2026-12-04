"""Integration tests with a real Home Assistant core.

Needs:  pip install pytest-homeassistant-custom-component
Run from the repository root:  PYTHONPATH=. pytest tests/ha
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.dynamic_tariff_check.const import (
    CONF_COUNTRY,
    CONF_EXTRA_FEE,
    CONF_GRID_ENTITY,
    CONF_MARKUP,
    CONF_PRICE,
    DOMAIN,
    PRICE_API,
)
from custom_components.dynamic_tariff_check.coordinator import async_grid_ids

FLOW = "custom_components.dynamic_tariff_check.config_flow.async_grid_ids"


@pytest.fixture
def no_frontend(hass):
    """The card registration needs the real frontend; not part of these tests."""
    hass.config.components.update({"frontend", "lovelace", "http"})
    with patch("custom_components.dynamic_tariff_check._async_register_frontend_resources"):
        yield


# --- config flow -----------------------------------------------------------


async def test_flow_one_field(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    hass.config.country = "AT"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    schema = {str(k): k for k in result["data_schema"].schema}
    assert schema[CONF_COUNTRY].default() == "at"
    assert schema[CONF_MARKUP].default() == 14.0
    assert schema[CONF_EXTRA_FEE].default() == 6.0

    with patch(FLOW, return_value=["sensor.grid"]), patch(
        "custom_components.dynamic_tariff_check.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 31.5, CONF_COUNTRY: "at", CONF_MARKUP: 14.0, CONF_EXTRA_FEE: 6.0}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PRICE] == 31.5
    assert result["data"][CONF_COUNTRY] == "AT"  # entries keep upper case
    assert CONF_GRID_ENTITY not in result["data"]

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert again["type"] is FlowResultType.ABORT


async def test_flow_default_markup_germany(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    hass.config.country = "DE"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    schema = {str(k): k for k in result["data_schema"].schema}
    assert schema[CONF_MARKUP].default() == 18.9


async def test_open_form_does_not_block_a_new_setup(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    first = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    second = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert first["type"] is FlowResultType.FORM
    assert second["type"] is FlowResultType.FORM


async def test_flow_without_dashboard_grid_asks_for_meter(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    with patch(FLOW, return_value=[]):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 0, CONF_COUNTRY: "de", CONF_MARKUP: 21.0, CONF_EXTRA_FEE: 6.0}
        )
        assert result["errors"] == {CONF_PRICE: "price_required"}
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 30, CONF_COUNTRY: "de", CONF_MARKUP: 21.0, CONF_EXTRA_FEE: 6.0}
        )
    assert result["step_id"] == "grid"
    with patch("custom_components.dynamic_tariff_check.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_GRID_ENTITY: "sensor.meter"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_GRID_ENTITY] == "sensor.meter"


async def test_grid_ids_from_energy_dashboard(recorder_mock, enable_custom_integrations, hass: HomeAssistant) -> None:
    from homeassistant.components.energy.data import async_get_manager

    manager = await async_get_manager(hass)
    await manager.async_update(
        {
            "energy_sources": [
                {
                    "type": "grid",
                    "flow_from": [{"stat_energy_from": "sensor.grid_in", "stat_cost": None,
                                   "entity_energy_price": None, "number_energy_price": 0.3}],
                    "flow_to": [],
                    "cost_adjustment_day": 0,
                }
            ]
        }
    )
    assert await async_grid_ids(hass, {}) == ["sensor.grid_in"]
    assert await async_grid_ids(hass, {CONF_GRID_ENTITY: "sensor.other"}) == ["sensor.other"]


# --- calculation through the recorder ---------------------------------------


async def test_sensors_from_statistics(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend, aioclient_mock) -> None:
    end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    hours = [end - timedelta(hours=48 - i) for i in range(48)]
    total, rows = 0.0, []
    for start in hours:
        total += 0.5
        rows.append({"start": start, "state": total, "sum": total})
    async_import_statistics(
        hass,
        {"has_sum": True, "mean_type": StatisticMeanType.NONE, "name": "grid", "source": "recorder",
         "statistic_id": "sensor.grid", "unit_of_measurement": "kWh", "unit_class": "energy"},
        rows,
    )
    await async_wait_recording_done(hass)

    first = int(hours[0].timestamp()) - 3600
    secs = list(range(first, int(end.timestamp()) + 3600, 900))
    aioclient_mock.get(PRICE_API, json={"unix_seconds": secs, "price": [100.0] * len(secs), "unit": "EUR / MWh"})

    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN,
        data={CONF_PRICE: 30.0, CONF_COUNTRY: "DE", CONF_MARKUP: 21.0, CONF_EXTRA_FEE: 0.0, CONF_GRID_ENTITY: "sensor.grid"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    states = {s.entity_id: s for s in hass.states.async_all("sensor")}
    total_state = next(s for s in states.values() if s.attributes.get("dynamic_tariff_check"))
    attrs = total_state.attributes
    # 48 hours x 0.5 kWh (the first row counts from sum 0)
    assert attrs["kwh"] == pytest.approx(24.0)
    fixed = 24.0 * 0.30
    dynamic = 24.0 * (0.10 * 1.19 + 0.21)
    assert float(total_state.state) == pytest.approx(fixed - dynamic, abs=0.01)
    assert attrs["avg_dynamic_price"] == pytest.approx(32.9)
    assert attrs["verdict"] == "fixed"
    assert attrs["price_complete"] is True
    assert sum(m["kwh"] for m in attrs["months"]) == pytest.approx(24.0)
    # period start: the first hour with data (inside the 12 calendar months)
    assert attrs["since"] == int(hours[0].timestamp())
    # day curve: end prices (0.10 x 1.19 + 0.21 = 32.9 ct) for hours from today
    assert attrs["upcoming"]
    assert attrs["upcoming"][0]["price"] == pytest.approx(32.9)

    # second run: old hours come from the cache, only today's prices are asked
    calls = aioclient_mock.call_count
    await entry.runtime_data.async_refresh()
    assert aioclient_mock.call_count == calls + 1


async def test_day_curve_refreshes_without_full_update(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend, aioclient_mock) -> None:
    """A missing day is fetched by the hourly check; the 6-hour data stays."""
    start = int(dt_util.start_of_local_day().timestamp())
    secs = list(range(start, start + 2 * 86400, 900))
    aioclient_mock.get(PRICE_API, json={"unix_seconds": secs, "price": [100.0] * len(secs), "unit": "EUR / MWh"})
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN,
        data={CONF_PRICE: 30.0, CONF_COUNTRY: "DE", CONF_MARKUP: 21.0, CONF_EXTRA_FEE: 0.0, CONF_GRID_ENTITY: "sensor.grid"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    calculated = coordinator.data.calculated_at

    # complete: no request
    calls = aioclient_mock.call_count
    await coordinator.async_refresh_upcoming()
    assert aioclient_mock.call_count == calls

    # today missing (e.g. old data): fetched again, sensor attributes follow
    from dataclasses import replace
    coordinator.data = replace(coordinator.data, upcoming=[])
    await coordinator.async_refresh_upcoming()
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == calls + 1
    assert len(coordinator.data.upcoming) == 48
    assert coordinator.data.calculated_at == calculated
    total = next(s for s in hass.states.async_all("sensor") if s.attributes.get("dynamic_tariff_check"))
    assert len(total.attributes["upcoming"]) == 48


# --- spot price cache: empty or short answers --------------------------------


def _fake_api(coordinator, available: dict[int, float]) -> list[tuple[int, int]]:
    """Replace the request with a lookup in `available`; returns the call log."""
    calls: list[tuple[int, int]] = []

    async def fetch(bzn, start, end):
        calls.append((start, end))
        return {h: p for h, p in available.items() if start <= h < end}

    coordinator._fetch_chunk = fetch
    return calls


def _coordinator(hass: HomeAssistant):
    from custom_components.dynamic_tariff_check.coordinator import TariffCoordinator

    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={CONF_PRICE: 30.0})
    entry.add_to_hass(hass)
    return TariffCoordinator(hass, entry)


async def test_empty_answer_does_not_mark_the_range_loaded(recorder_mock, hass: HomeAssistant) -> None:
    """HTTP 200 without prices: the range is asked again on the next run."""
    end = int(dt_util.utcnow().timestamp()) // 3600 * 3600
    start = end - 48 * 3600
    hours = set(range(start, end, 3600))
    coordinator = _coordinator(hass)
    available: dict[int, float] = {}
    calls = _fake_api(coordinator, available)

    prices, ok = await coordinator._async_spot("DE-LU", start, end, hours)
    assert prices == {} and ok
    assert coordinator._cache["DE-LU"]["until"] == start

    available.update({h: 0.1 for h in hours})
    prices, _ = await coordinator._async_spot("DE-LU", start, end, hours)
    assert calls[-1] == (start, end)
    assert set(prices) == hours
    assert coordinator._cache["DE-LU"]["until"] == end


async def test_short_answer_stops_at_the_last_price(recorder_mock, hass: HomeAssistant) -> None:
    end = int(dt_util.utcnow().timestamp()) // 3600 * 3600
    start = end - 48 * 3600
    hours = set(range(start, end, 3600))
    coordinator = _coordinator(hass)
    available = {h: 0.1 for h in hours if h < start + 24 * 3600}
    calls = _fake_api(coordinator, available)

    await coordinator._async_spot("DE-LU", start, end, hours)
    assert coordinator._cache["DE-LU"]["until"] == start + 24 * 3600

    available.update({h: 0.1 for h in hours})
    prices, _ = await coordinator._async_spot("DE-LU", start, end, hours)
    assert calls[-1] == (start + 24 * 3600, end)
    assert set(prices) == hours


async def test_gaps_are_asked_again_but_rarely(recorder_mock, hass: HomeAssistant) -> None:
    """Hours with import but a null price: one request a day at most."""
    end = int(dt_util.utcnow().timestamp()) // 3600 * 3600
    start = end - 48 * 3600
    hours = set(range(start, end, 3600))
    hole = {start + 10 * 3600, start + 11 * 3600, start + 30 * 3600}
    coordinator = _coordinator(hass)
    available = {h: 0.1 for h in hours - hole}
    calls = _fake_api(coordinator, available)

    prices, _ = await coordinator._async_spot("DE-LU", start, end, hours)
    assert len(calls) == 1 and hole.isdisjoint(prices)
    assert coordinator._cache["DE-LU"]["until"] == end  # the hole is inside

    # next runs the same day: no request
    for _ in range(3):
        await coordinator._async_spot("DE-LU", start, end, hours)
    assert len(calls) == 1

    # a day later the API has them: one request over the hole only
    coordinator._cache["DE-LU"]["gap_try"] -= 24 * 3600
    available.update({h: 0.2 for h in hole})
    prices, _ = await coordinator._async_spot("DE-LU", start, end, hours)
    assert calls[1:] == [(min(hole), max(hole) + 3600)]
    assert set(prices) == hours

    # complete: nothing more to ask, the retry clock is reset
    await coordinator._async_spot("DE-LU", start, end, hours)
    assert len(calls) == 2
    assert coordinator._cache["DE-LU"]["gap_try"] is None


# --- markup follows the country ----------------------------------------------


async def test_flow_markup_follows_country(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    """Form opened with DE (18.9 ct), country set to AT, markup untouched: 14 ct."""
    hass.config.country = "DE"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    with patch(FLOW, return_value=["sensor.grid"]), patch(
        "custom_components.dynamic_tariff_check.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 30, CONF_COUNTRY: "at", CONF_MARKUP: 18.9, CONF_EXTRA_FEE: 6.0}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MARKUP] == 14.0


async def test_flow_typed_markup_stays(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    hass.config.country = "DE"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    with patch(FLOW, return_value=["sensor.grid"]), patch(
        "custom_components.dynamic_tariff_check.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 30, CONF_COUNTRY: "at", CONF_MARKUP: 16.5, CONF_EXTRA_FEE: 6.0}
        )
    assert result["data"][CONF_MARKUP] == 16.5


async def test_flow_error_form_shows_markup_of_new_country(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    hass.config.country = "DE"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PRICE: 0, CONF_COUNTRY: "at", CONF_MARKUP: 18.9, CONF_EXTRA_FEE: 6.0}
    )
    assert result["errors"] == {CONF_PRICE: "price_required"}
    schema = {str(k): k for k in result["data_schema"].schema}
    assert schema[CONF_MARKUP].default() == 14.0
    # back to DE without touching the markup: the German default again
    with patch(FLOW, return_value=["sensor.grid"]), patch(
        "custom_components.dynamic_tariff_check.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PRICE: 30, CONF_COUNTRY: "de", CONF_MARKUP: 14.0, CONF_EXTRA_FEE: 6.0}
        )
    assert result["data"][CONF_MARKUP] == 18.9


async def test_options_markup_follows_country(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN,
        data={CONF_PRICE: 30.0, CONF_COUNTRY: "DE", CONF_MARKUP: 18.9, CONF_EXTRA_FEE: 6.0},
    )
    entry.add_to_hass(hass)
    with patch("custom_components.dynamic_tariff_check.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        schema = {str(k): k for k in result["data_schema"].schema}
        assert schema[CONF_COUNTRY].default() == "de"  # stored "DE" shows as the option "de"
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_PRICE: 30.0, CONF_COUNTRY: "at", CONF_MARKUP: 18.9, CONF_EXTRA_FEE: 6.0}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MARKUP] == 14.0
    assert result["data"][CONF_COUNTRY] == "AT"

    # a markup of one's own stays when the country changes
    with patch("custom_components.dynamic_tariff_check.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_PRICE: 30.0, CONF_COUNTRY: "de", CONF_MARKUP: 12.0, CONF_EXTRA_FEE: 6.0}
        )
    assert result["data"][CONF_MARKUP] == 12.0


# --- small things --------------------------------------------------------------


@pytest.mark.parametrize(("day", "hours"), [("2026-10-24", 49), ("2026-03-28", 47), ("2026-12-04", 48)])
async def test_day_curve_until_midnight_after_tomorrow(recorder_mock, hass: HomeAssistant, freezer, day, hours) -> None:
    """Clock changes: the day after has 25 or 23 hours, all of them shown."""
    from zoneinfo import ZoneInfo

    await hass.config.async_set_time_zone("Europe/Berlin")
    berlin = ZoneInfo("Europe/Berlin")
    freezer.move_to(f"{day} 15:00:00+01:00")
    coordinator = _coordinator(hass)
    today = dt_util.start_of_local_day()
    available = {h: 0.1 for h in range(int(today.timestamp()), int(today.timestamp()) + 4 * 86400, 3600)}
    _fake_api(coordinator, available)

    upcoming = await coordinator._async_upcoming("DE-LU", 0.19, 0.2)
    assert len(upcoming) == hours
    last = dt_util.utc_from_timestamp(upcoming[-1][0]).astimezone(berlin)
    assert last.hour == 23
    assert last.date() == (today + timedelta(hours=36)).date()


async def test_remove_entry_deletes_price_cache(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend, hass_storage) -> None:
    from custom_components.dynamic_tariff_check.const import PRICE_STORE_KEY

    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN,
        data={CONF_PRICE: 30.0, CONF_COUNTRY: "DE", CONF_MARKUP: 18.9, CONF_EXTRA_FEE: 6.0},
    )
    entry.add_to_hass(hass)
    hass_storage[PRICE_STORE_KEY] = {"version": 1, "minor_version": 1, "key": PRICE_STORE_KEY, "data": {"DE-LU": {}}}
    with patch("custom_components.dynamic_tariff_check._async_sync_lovelace_resource"):
        assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert PRICE_STORE_KEY not in hass_storage


async def test_single_config_entry(recorder_mock, enable_custom_integrations, hass: HomeAssistant, no_frontend) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={CONF_PRICE: 30.0}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
