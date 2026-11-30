"""Comparison of a fixed and a dynamic electricity tariff.

Pure functions without Home Assistant imports, so they can be tested on
their own. Hourly series are keyed by the hour start as a Unix timestamp
(int seconds). Prices are in currency per kWh.
"""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import datetime, timedelta, tzinfo

HOUR = 3600


def hourly_spot(unix_seconds: list, prices_per_mwh: list) -> dict[int, float]:
    """Hourly mean spot price in currency/kWh.

    Since October 2025 the day-ahead market trades quarter hours: each hour
    is the mean of its (up to) four quarter-hour prices. Older data comes
    hourly and passes through unchanged. Missing prices (None) are skipped.
    """
    sums: dict[int, list[float]] = {}
    for ts, price in zip(unix_seconds, prices_per_mwh):
        if price is None:
            continue
        hour = int(ts) - int(ts) % HOUR
        sums.setdefault(hour, []).append(float(price))
    return {hour: sum(v) / len(v) / 1000 for hour, v in sums.items()}


def grid_stat_ids(energy_sources: list) -> list[str]:
    """Statistic IDs of the grid import from the energy dashboard prefs.

    Handles both layouts: the older one with a "flow_from" list per grid
    source and the newer flat one with "stat_energy_from" on the source.
    """
    ids: list[str] = []
    for source in energy_sources or []:
        if source.get("type") != "grid":
            continue
        flows = source.get("flow_from")
        if flows is None:
            flows = [source]
        for flow in flows:
            stat = flow.get("stat_energy_from")
            if stat and stat not in ids:
                ids.append(stat)
    return ids


@dataclass
class MonthResult:
    """One calendar month (local time)."""

    key: str  # "YYYY-MM"
    kwh: float = 0.0
    cost_fixed: float = 0.0
    cost_dynamic: float = 0.0  # energy only, without the extra base fee
    extra_fee: float = 0.0
    missing_kwh: float = 0.0  # grid import in hours without a spot price
    hours: int = 0
    days: float = 0.0  # days of this month covered by the data

    @property
    def total_dynamic(self) -> float:
        return self.cost_dynamic + self.extra_fee

    @property
    def savings(self) -> float:
        """Positive: the dynamic tariff would have been cheaper."""
        return self.cost_fixed - self.total_dynamic

    @property
    def avg_dynamic_price(self) -> float | None:
        return self.cost_dynamic / self.kwh if self.kwh > 0 else None


@dataclass
class Comparison:
    """Result over the whole period."""

    months: list[MonthResult] = field(default_factory=list)
    start: int | None = None
    end: int | None = None

    def _sum(self, attr: str) -> float:
        return sum(getattr(m, attr) for m in self.months)

    @property
    def kwh(self) -> float:
        return self._sum("kwh")

    @property
    def cost_fixed(self) -> float:
        return self._sum("cost_fixed")

    @property
    def cost_dynamic(self) -> float:
        return self._sum("total_dynamic")

    @property
    def savings(self) -> float:
        return self.cost_fixed - self.cost_dynamic

    @property
    def missing_kwh(self) -> float:
        return self._sum("missing_kwh")

    @property
    def days(self) -> float:
        if self.start is None or self.end is None:
            return 0.0
        return (self.end - self.start) / 86400

    @property
    def avg_dynamic_price(self) -> float | None:
        energy = self._sum("cost_dynamic")
        return energy / self.kwh if self.kwh > 0 else None

    @property
    def savings_per_year(self) -> float | None:
        return self.savings / self.days * 365 if self.days >= 1 else None

    def verdict(self, margin: float) -> str | None:
        """"dynamic", "fixed" or "equal" (difference within margin of the fixed cost)."""
        if not self.months or self.cost_fixed <= 0:
            return None
        share = self.savings / self.cost_fixed
        if share > margin:
            return "dynamic"
        if share < -margin:
            return "fixed"
        return "equal"


def _month_key(ts: int, tz: tzinfo) -> str:
    return datetime.fromtimestamp(ts, tz).strftime("%Y-%m")


def _covered_days(key: str, start: int, end: int, tz: tzinfo) -> tuple[float, int]:
    """Days of month `key` inside [start, end) and the month's length."""
    year, month = (int(x) for x in key.split("-"))
    length = monthrange(year, month)[1]
    first = datetime(year, month, 1, tzinfo=tz)
    nxt = (first + timedelta(days=32)).replace(day=1)
    lo = max(first.timestamp(), start)
    hi = min(nxt.timestamp(), end)
    return max(hi - lo, 0) / 86400, length


def period_start(now_local: datetime, months: int) -> datetime:
    """Start of the calendar month `months - 1` months before now (local)."""
    year, month = now_local.year, now_local.month - (months - 1)
    while month <= 0:
        month += 12
        year -= 1
    return now_local.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0)


def compare(
    hourly_kwh: dict[int, float],
    spot: dict[int, float],
    fixed_price: float,
    markup: float,
    vat: float,
    extra_fee_month: float,
    tz: tzinfo,
    end: int,
) -> Comparison:
    """Price the real grid import with both tariffs, month by month.

    fixed_price, markup: currency/kWh incl. VAT. The dynamic price of an
    hour is spot * (1 + vat) + markup. Hours without a spot price are left
    out of both tariffs (counted as missing_kwh), so the comparison stays
    fair. Negative hourly changes (meter reset) are ignored.
    extra_fee_month: extra base fee of the dynamic tariff per month,
    pro rata for months the data covers only in part.
    end: end of the period (the last full hour), Unix seconds.
    """
    result = Comparison()
    rows = {h: v for h, v in hourly_kwh.items() if v is not None}
    if not rows:
        return result
    result.start = min(rows)
    result.end = end

    months: dict[str, MonthResult] = {}
    for hour in sorted(rows):
        kwh = max(float(rows[hour]), 0.0)
        key = _month_key(hour, tz)
        month = months.get(key)
        if month is None:
            month = months[key] = MonthResult(key)
        month.hours += 1
        price = spot.get(hour)
        if price is None:
            month.missing_kwh += kwh
            continue
        month.kwh += kwh
        month.cost_fixed += kwh * fixed_price
        month.cost_dynamic += kwh * (price * (1 + vat) + markup)

    for key, month in months.items():
        days, length = _covered_days(key, result.start, end, tz)
        month.days = days
        month.extra_fee = extra_fee_month * min(days / length, 1.0)

    result.months = [months[k] for k in sorted(months)]
    return result
