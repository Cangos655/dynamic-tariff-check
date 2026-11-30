"""Sensors: cost with both tariffs and the savings, per month and in total."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .calc import MonthResult
from .const import DOMAIN, PRICE_SOURCE, VERDICT_MARGIN
from .coordinator import TariffCoordinator, TariffData


def _month(data: TariffData, key: str) -> MonthResult | None:
    return next((m for m in data.comparison.months if m.key == key), None)


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


@dataclass(frozen=True, kw_only=True)
class TariffSensorDescription(SensorEntityDescription):
    value_fn: Callable[[TariffData], float | None]
    money: bool = True


def _month_value(which: str, attr: str) -> Callable[[TariffData], float | None]:
    def value(data: TariffData) -> float | None:
        month = _month(data, data.current_month if which == "current" else data.last_month)
        return None if month is None else getattr(month, attr)

    return value


SENSORS: tuple[TariffSensorDescription, ...] = (
    TariffSensorDescription(key="savings_total", translation_key="savings_total",
                            value_fn=lambda d: d.comparison.savings if d.comparison.months else None),
    TariffSensorDescription(key="cost_fixed_total", translation_key="cost_fixed_total",
                            value_fn=lambda d: d.comparison.cost_fixed if d.comparison.months else None),
    TariffSensorDescription(key="cost_dynamic_total", translation_key="cost_dynamic_total",
                            value_fn=lambda d: d.comparison.cost_dynamic if d.comparison.months else None),
    TariffSensorDescription(key="savings_month", translation_key="savings_month",
                            value_fn=_month_value("current", "savings")),
    TariffSensorDescription(key="cost_fixed_month", translation_key="cost_fixed_month",
                            value_fn=_month_value("current", "cost_fixed")),
    TariffSensorDescription(key="cost_dynamic_month", translation_key="cost_dynamic_month",
                            value_fn=_month_value("current", "total_dynamic")),
    TariffSensorDescription(key="savings_last_month", translation_key="savings_last_month",
                            value_fn=_month_value("last", "savings")),
    TariffSensorDescription(key="cost_fixed_last_month", translation_key="cost_fixed_last_month",
                            value_fn=_month_value("last", "cost_fixed")),
    TariffSensorDescription(key="cost_dynamic_last_month", translation_key="cost_dynamic_last_month",
                            value_fn=_month_value("last", "total_dynamic")),
    TariffSensorDescription(
        key="avg_dynamic_price", translation_key="avg_dynamic_price", money=False,
        native_unit_of_measurement="ct/kWh", suggested_display_precision=1,
        value_fn=lambda d: None if d.comparison.avg_dynamic_price is None
        else d.comparison.avg_dynamic_price * 100,
    ),
    TariffSensorDescription(
        key="evaluated_days", translation_key="evaluated_days", money=False,
        native_unit_of_measurement="d", suggested_display_precision=0,
        value_fn=lambda d: d.comparison.days,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TariffCoordinator = entry.runtime_data
    async_add_entities(TariffSensor(coordinator, entry, d) for d in SENSORS)


class TariffSensor(CoordinatorEntity[TariffCoordinator], SensorEntity):
    """One number of the comparison."""

    _attr_has_entity_name = True
    # the month list changes every run: keep it out of the database
    _unrecorded_attributes = frozenset(
        {"months", "upcoming", "calculated_at", "price_source", "grid_meters"}
    )
    entity_description: TariffSensorDescription

    def __init__(self, coordinator: TariffCoordinator, entry: ConfigEntry,
                 description: TariffSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Dynamic Tariff Check",
            entry_type=DeviceEntryType.SERVICE,
        )
        if description.money:
            self._attr_device_class = SensorDeviceClass.MONETARY
            self._attr_native_unit_of_measurement = coordinator.hass.config.currency
            self._attr_suggested_display_precision = 2

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        return _round(self.entity_description.value_fn(self.coordinator.data), 4)

    @property
    def extra_state_attributes(self) -> dict | None:
        data = self.coordinator.data
        if data is None or self.entity_description.key != "savings_total":
            return None
        c = data.comparison
        return {
            "dynamic_tariff_check": True,
            "verdict": c.verdict(VERDICT_MARGIN),
            "savings_per_year": _round(c.savings_per_year),
            "currency": self.hass.config.currency,
            "country": data.country,
            "fixed_price": _round(data.fixed_price * 100),
            "markup": _round(data.markup * 100),
            "vat": data.vat,
            "extra_fee": data.extra_fee,
            "kwh": _round(c.kwh, 1),
            "days": _round(c.days, 1),
            "since": c.start,
            "avg_dynamic_price": _round(None if c.avg_dynamic_price is None else c.avg_dynamic_price * 100),
            "missing_kwh": _round(c.missing_kwh, 1),
            "price_complete": data.price_complete,
            "price_source": PRICE_SOURCE,
            "grid_meters": data.grid_ids,
            "months": [
                {
                    "month": m.key,
                    "kwh": _round(m.kwh, 1),
                    "fixed": _round(m.cost_fixed),
                    "dynamic": _round(m.total_dynamic),
                    "savings": _round(m.savings),
                    "days": _round(m.days, 1),
                }
                for m in c.months
            ],
            # hourly end prices in ct/kWh from today 00:00 (for the day curve)
            "upcoming": [{"start": h, "price": round(p * 100, 2)} for h, p in data.upcoming],
            "calculated_at": data.calculated_at,
        }
