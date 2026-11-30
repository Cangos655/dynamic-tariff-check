"""Constants for Dynamic Tariff Check."""

DOMAIN = "dynamic_tariff_check"

CONF_PRICE = "price"  # own fixed energy price, ct/kWh incl. VAT
CONF_COUNTRY = "country"
CONF_MARKUP = "markup"  # dynamic tariff: ct/kWh on top of the spot price, incl. VAT
CONF_EXTRA_FEE = "extra_fee"  # dynamic tariff: extra base fee, currency/month
CONF_GRID_ENTITY = "grid_entity"  # only when the energy dashboard has no grid source

COUNTRIES = {
    # bidding zone at Energy-Charts, VAT, default markup ct/kWh incl. VAT
    "DE": {"bzn": "DE-LU", "vat": 0.19, "markup": 21.0},
    "AT": {"bzn": "AT", "vat": 0.20, "markup": 16.0},
}
DEFAULT_COUNTRY = "DE"
DEFAULT_EXTRA_FEE = 6.0

HISTORY_DAYS = 365  # at most 12 months back
UPDATE_INTERVAL_HOURS = 6

# Verdict: below this share of the fixed cost the difference counts as "about equal"
VERDICT_MARGIN = 0.03

PRICE_API = "https://api.energy-charts.info/price"
PRICE_SOURCE = "Energy-Charts (Fraunhofer ISE), Bundesnetzagentur | SMARD.de, CC BY 4.0"
STORAGE_VERSION = 1

CARD_URL_PATH = "/dynamic_tariff_check_card"
CARD_FILENAME = "dynamic-tariff-check-card.js"
