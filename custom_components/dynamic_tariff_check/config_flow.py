"""Config and options flow: one required field, everything else prefilled."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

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
)
from .coordinator import async_grid_ids


def _default_country(hass: HomeAssistant) -> str:
    country = (hass.config.country or "").upper()
    return country if country in COUNTRIES else DEFAULT_COUNTRY


def _ct_selector() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0, max=200, step=0.01, unit_of_measurement="ct/kWh",
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _upper_country(user_input: dict) -> dict:
    """The form uses lower-case option values (translation keys); entries keep "DE"/"AT"."""
    if isinstance(user_input.get(CONF_COUNTRY), str):
        return {**user_input, CONF_COUNTRY: user_input[CONF_COUNTRY].upper()}
    return user_input


def _schema(hass: HomeAssistant, values: dict, with_grid: bool) -> vol.Schema:
    country = str(values.get(CONF_COUNTRY) or _default_country(hass)).upper()
    if country not in COUNTRIES:
        country = _default_country(hass)
    currency = hass.config.currency or "EUR"
    fields: dict = {
        vol.Required(CONF_PRICE, **({"default": values[CONF_PRICE]} if CONF_PRICE in values else {})): _ct_selector(),
        vol.Required(CONF_COUNTRY, default=country.lower()): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[c.lower() for c in COUNTRIES], translation_key="country",
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Required(CONF_MARKUP, default=values.get(CONF_MARKUP, COUNTRIES[country]["markup"])): _ct_selector(),
        vol.Required(CONF_EXTRA_FEE, default=values.get(CONF_EXTRA_FEE, DEFAULT_EXTRA_FEE)): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=-100, max=100, step=0.01, unit_of_measurement=currency,
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
    }
    if with_grid:
        key = vol.Optional(CONF_GRID_ENTITY, description={"suggested_value": values.get(CONF_GRID_ENTITY)})
        fields[key] = _grid_selector()
    return vol.Schema(fields)


def _grid_selector() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor", device_class="energy")
    )


def _follow_country(user_input: dict, shown_country: str) -> dict:
    """Markup of the new country when the country changed and the markup didn't.

    The form shows the default markup of the country it was opened with. If
    the user picks another country and leaves that markup as it is, the
    default of the new country applies; a markup the user typed stays.
    """
    country = user_input.get(CONF_COUNTRY)
    if country == shown_country or country not in COUNTRIES or shown_country not in COUNTRIES:
        return user_input
    markup = user_input.get(CONF_MARKUP)
    if markup is None or float(markup) == COUNTRIES[shown_country]["markup"]:
        return {**user_input, CONF_MARKUP: COUNTRIES[country]["markup"]}
    return user_input


def _check_price(user_input: dict) -> dict[str, str]:
    if float(user_input.get(CONF_PRICE) or 0) <= 0:
        return {CONF_PRICE: "price_required"}
    return {}


class DynamicTariffCheckConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the comparison."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._shown_country: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return DynamicTariffCheckOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        # One entry only. raise_on_progress=False: a form left open (e.g. a
        # request that timed out while Home Assistant was starting) must not
        # block a new setup until the next restart.
        await self.async_set_unique_id(DOMAIN, raise_on_progress=False)
        self._abort_if_unique_id_configured()

        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = _follow_country(
                _upper_country(user_input), self._shown_country or _default_country(self.hass)
            )
            errors = _check_price(user_input)
            if not errors:
                self._data = dict(user_input)
                if not await async_grid_ids(self.hass, self._data):
                    return await self.async_step_grid()
                return self._create()
        self._shown_country = (user_input or {}).get(CONF_COUNTRY) or _default_country(self.hass)
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(self.hass, user_input or {}, with_grid=False),
            errors=errors,
        )

    async def async_step_grid(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Only when the energy dashboard has no grid import."""
        if user_input is not None and user_input.get(CONF_GRID_ENTITY):
            self._data[CONF_GRID_ENTITY] = user_input[CONF_GRID_ENTITY]
            return self._create()
        return self.async_show_form(
            step_id="grid",
            data_schema=vol.Schema({vol.Required(CONF_GRID_ENTITY): _grid_selector()}),
        )

    def _create(self) -> ConfigFlowResult:
        return self.async_create_entry(title="Dynamic Tariff Check", data=self._data)


class DynamicTariffCheckOptionsFlow(OptionsFlow):
    """Change price, markup, base fee or the meter."""

    _shown_country: str | None = None  # country the form was last shown with

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            user_input = _upper_country(user_input)
            shown = self._shown_country or current.get(CONF_COUNTRY) or _default_country(self.hass)
            user_input = _follow_country(user_input, shown)
            errors = _check_price(user_input)
            if not errors:
                data = dict(user_input)
                data.setdefault(CONF_GRID_ENTITY, None)
                return self.async_create_entry(data=data)
            current.update(user_input)
        self._shown_country = current.get(CONF_COUNTRY) or _default_country(self.hass)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(self.hass, current, with_grid=True),
            errors=errors,
        )
