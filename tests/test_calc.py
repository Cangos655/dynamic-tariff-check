"""Tests for the cost calculation.

Run with:  python3 -m unittest discover -s tests
No Home Assistant needed: calc.py is loaded without the integration's
__init__ (which imports Home Assistant).
"""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path

PKG_DIR = (
    Path(__file__).resolve().parent.parent / "custom_components" / "dynamic_tariff_check"
)
PKG = "dtc_under_test"


def _load(name: str):
    if PKG not in sys.modules:
        pkg = types.ModuleType(PKG)
        pkg.__path__ = [str(PKG_DIR)]
        sys.modules[PKG] = pkg
    full = f"{PKG}.{name}"
    if full in sys.modules:
        return sys.modules[full]
    spec = importlib.util.spec_from_file_location(full, PKG_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full] = module
    spec.loader.exec_module(module)
    return module


_load("const")
calc = _load("calc")

from datetime import datetime, timezone  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

BERLIN = ZoneInfo("Europe/Berlin")


def ts(*args, tz=BERLIN):
    return int(datetime(*args, tzinfo=tz).timestamp())


class SpotTest(unittest.TestCase):
    def test_quarter_hours_are_averaged(self):
        base = ts(2026, 11, 1, 0)
        secs = [base, base + 900, base + 1800, base + 2700, base + 3600]
        prices = [100.0, 200.0, 300.0, 400.0, 50.0]  # EUR/MWh
        spot = calc.hourly_spot(secs, prices)
        self.assertAlmostEqual(spot[base], 0.25)
        self.assertAlmostEqual(spot[base + 3600], 0.05)

    def test_hourly_and_missing(self):
        spot = calc.hourly_spot([0, 3600], [None, -10.0])
        self.assertEqual(list(spot), [3600])
        self.assertAlmostEqual(spot[3600], -0.01)


class GridIdsTest(unittest.TestCase):
    def test_flat_and_flow_from(self):
        sources = [
            {"type": "grid", "stat_energy_from": "sensor.a", "stat_energy_to": "sensor.x"},
            {"type": "grid", "flow_from": [{"stat_energy_from": "sensor.b"}, {"stat_energy_from": "sensor.a"}]},
            {"type": "solar", "stat_energy_from": "sensor.pv"},
        ]
        self.assertEqual(calc.grid_stat_ids(sources), ["sensor.a", "sensor.b"])
        self.assertEqual(calc.grid_stat_ids([]), [])


class CompareTest(unittest.TestCase):
    def test_one_full_month(self):
        start = ts(2026, 11, 1, 0)
        end = ts(2026, 12, 1, 0)
        hours = range(start, end, 3600)
        kwh = {h: 0.5 for h in hours}
        spot = {h: 0.10 for h in hours}
        r = calc.compare(kwh, spot, 0.30, 0.21, 0.19, 6.0, BERLIN, end)
        self.assertEqual(len(r.months), 1)
        m = r.months[0]
        self.assertEqual(m.key, "2026-11")
        self.assertEqual(m.hours, 720)
        self.assertAlmostEqual(m.kwh, 360)
        self.assertAlmostEqual(m.cost_fixed, 108.0)
        self.assertAlmostEqual(m.cost_dynamic, 360 * (0.119 + 0.21))
        self.assertAlmostEqual(m.extra_fee, 6.0)
        self.assertAlmostEqual(r.savings, 108.0 - 360 * 0.329 - 6.0)
        self.assertAlmostEqual(r.avg_dynamic_price, 0.329)
        self.assertAlmostEqual(r.days, 30)
        self.assertEqual(r.verdict(0.03), "fixed")

    def test_cheap_hours_win(self):
        start = ts(2026, 11, 1, 0)
        kwh = {start: 1.0, start + 3600: 0.0}
        spot = {start: -0.05, start + 3600: 0.50}
        r = calc.compare(kwh, spot, 0.30, 0.10, 0.0, 0.0, BERLIN, start + 7200)
        self.assertAlmostEqual(r.cost_dynamic, 0.05)
        self.assertEqual(r.verdict(0.03), "dynamic")

    def test_months_split_in_local_time_and_fee_pro_rata(self):
        # 31 Oct 23:00 local and 1 Nov 00:00 local belong to different months
        a = ts(2026, 10, 31, 23)
        b = ts(2026, 11, 1, 0)
        end = ts(2026, 11, 16, 0)  # half of November
        r = calc.compare({a: 1.0, b: 1.0}, {a: 0.1, b: 0.1}, 0.3, 0.2, 0.0, 6.0, BERLIN, end)
        self.assertEqual([m.key for m in r.months], ["2026-10", "2026-11"])
        self.assertAlmostEqual(r.months[0].extra_fee, 6.0 * (1 / 24) / 31)
        self.assertAlmostEqual(r.months[1].extra_fee, 3.0)

    def test_negative_base_fee_difference(self):
        # dynamic base fee 4 EUR/month lower than the current one
        start = ts(2026, 11, 1, 0)
        end = ts(2026, 12, 1, 0)
        hours = range(start, end, 3600)
        kwh = {h: 0.5 for h in hours}
        spot = {h: 0.10 for h in hours}
        r = calc.compare(kwh, spot, 0.30, 0.21, 0.19, -4.0, BERLIN, end)
        m = r.months[0]
        self.assertAlmostEqual(m.extra_fee, -4.0)
        self.assertAlmostEqual(m.total_dynamic, 360 * 0.329 - 4.0)
        self.assertAlmostEqual(r.savings, 108.0 - 360 * 0.329 + 4.0)

    def test_missing_spot_hours_left_out_of_both(self):
        a = ts(2026, 11, 1, 0)
        r = calc.compare({a: 1.0, a + 3600: 2.0}, {a: 0.1}, 0.3, 0.2, 0.0, 0.0, BERLIN, a + 7200)
        self.assertAlmostEqual(r.kwh, 1.0)
        self.assertAlmostEqual(r.missing_kwh, 2.0)
        self.assertAlmostEqual(r.cost_fixed, 0.3)

    def test_equal_and_empty(self):
        a = ts(2026, 11, 1, 0)
        r = calc.compare({a: 1.0}, {a: 0.1}, 0.30, 0.20, 0.0, 0.0, BERLIN, a + 3600)
        self.assertEqual(r.verdict(0.03), "equal")
        empty = calc.compare({}, {}, 0.3, 0.2, 0.0, 0.0, BERLIN, a)
        self.assertEqual(empty.months, [])
        self.assertIsNone(empty.verdict(0.03))
        self.assertIsNone(empty.avg_dynamic_price)

    def test_negative_change_ignored(self):
        a = ts(2026, 11, 1, 0)
        r = calc.compare({a: 1.0, a + 3600: -500.0}, {a: 0.1, a + 3600: 0.1}, 0.3, 0.2, 0.0, 0.0, BERLIN, a + 7200)
        self.assertAlmostEqual(r.kwh, 1.0)


class PeriodStartTest(unittest.TestCase):
    def test_twelve_calendar_months(self):
        from zoneinfo import ZoneInfo
        from datetime import datetime as _dt
        from custom_components.dynamic_tariff_check.calc import period_start

        tz = ZoneInfo("Europe/Berlin")
        self.assertEqual(period_start(_dt(2026, 11, 30, 23, 5, tzinfo=tz), 12), _dt(2025, 12, 1, tzinfo=tz))
        self.assertEqual(period_start(_dt(2026, 1, 15, 8, 0, tzinfo=tz), 12), _dt(2025, 2, 1, tzinfo=tz))
        self.assertEqual(period_start(_dt(2026, 12, 1, 0, 30, tzinfo=tz), 12), _dt(2026, 1, 1, tzinfo=tz))


if __name__ == "__main__":
    unittest.main()
