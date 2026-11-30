"""Constants for Dynamic Tariff Check."""

DOMAIN = "dynamic_tariff_check"

CONF_PRICE = "price"  # own fixed energy price, ct/kWh incl. VAT
CONF_COUNTRY = "country"
CONF_MARKUP = "markup"  # dynamic tariff: ct/kWh on top of the spot price, incl. VAT
CONF_EXTRA_FEE = "extra_fee"  # dynamic tariff: extra base fee, currency/month
CONF_GRID_ENTITY = "grid_entity"  # only when the energy dashboard has no grid source

# Default markup of a dynamic tariff: everything per kWh on top of the spot
# price, incl. VAT. A typical value; users change it in the options.
#
# DE, 21 ct/kWh (BDEW-Strompreisanalyse Oktober 2026, households, 3,500 kWh,
# p. 9, net components):
#   9.24 ct grid charge (incl. the share of the fixed fee)
#   6.66 ct electricity tax 2.050 + concession levy 1.666 + special grid use
#        surcharge 1.559 + offshore grid levy 0.941 + CHP levy 0.446
#   (9.24 + 6.66) x 1.19 = 18.92 ct; the remaining ~2.1 ct incl. VAT is the
#   supplier margin of a dynamic tariff. VAT on the spot price is added
#   separately, so the BDEW VAT line (5.95 ct) is not part of the markup.
#
# AT, 14 ct/kWh (as of 2026), net components x 1.20 VAT:
#   9.40 ct grid charge, Austrian average, grid level 7 not metered,
#        3,500 kWh/year (E-Control press release 18 Dec 2025,
#        "Stromnetzentgelte für Haushalte ab 2026")
#   0.10 ct electricity levy for households in 2026 (Elektrizitätsabgabegesetz,
#        amendment passed by the Nationalrat on 16 Dec 2025; 1.5 ct before)
#   0.74 ct renewables levy, grid level 7 not metered (Erneuerbaren-
#        Förderbeitragsverordnung 2025, BGBl. II Nr. 419/2024)
#   1.50 ct supplier margin of an hourly tariff (aWATTar HOURLY, awattar.at)
#   (9.40 + 0.10 + 0.74 + 1.50) x 1.20 = 14.09
COUNTRIES = {
    # bidding zone at Energy-Charts, VAT, default markup ct/kWh incl. VAT
    "DE": {"bzn": "DE-LU", "vat": 0.19, "markup": 21.0},
    "AT": {"bzn": "AT", "vat": 0.20, "markup": 14.0},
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
