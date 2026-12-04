"""Constants for Dynamic Tariff Check."""

DOMAIN = "dynamic_tariff_check"

CONF_PRICE = "price"  # own fixed energy price, ct/kWh incl. VAT
CONF_COUNTRY = "country"
CONF_MARKUP = "markup"  # dynamic tariff: ct/kWh on top of the spot price, incl. VAT
CONF_EXTRA_FEE = "extra_fee"  # base fee difference (dynamic minus current), currency/month, may be negative
CONF_GRID_ENTITY = "grid_entity"  # only when the energy dashboard has no grid source

# Default markup of a dynamic tariff: everything per kWh on top of the spot
# price, incl. VAT. A typical value; users change it in the options.
#
# The supplier's own margin is NOT in the markup when the supplier takes it as
# a monthly fee: that is what the extra base fee (CONF_EXTRA_FEE) covers.
#
# DE, 18.9 ct/kWh, BDEW-Strompreisanalyse Oktober 2026, households, 3,500 kWh.
# Two bases in it, both give ~18.9 ct (grid + taxes/levies, incl. VAT):
#   Reference date 1 Oct 2026, new-customer tariffs (slide "Durchschnittlicher
#   Strompreis nach Tarifart", also used by smartlifenow.de): 38.9 ct total,
#   9.2 grid, 12.9 taxes/levies incl. VAT, 16.8 procurement/sales.
#   VAT in it 38.9 x 0.19/1.19 = 6.21, so levies without VAT 6.69;
#   (9.2 + 6.69) x 1.19 = 18.91 ct.
#   Year average 2026 (slide "Strompreis für Haushalte 2026"): 37.3 ct,
#   grid 9.24, levies without VAT 6.66 (electricity tax 2.050, concession
#   1.666, special grid use 1.559, offshore 0.941, CHP 0.446);
#   (9.24 + 6.66) x 1.19 = 18.92 ct.
# German dynamic suppliers (e.g. Tibber) charge their margin as a monthly fee,
# not per kWh, so no margin is added here. VAT on the spot price is added
# separately, so the BDEW VAT is not in the markup.
#
# AT, 14 ct/kWh (as of 2026), net components x 1.20 VAT:
#   9.40 ct grid charge, Austrian average, grid level 7 not metered,
#        3,500 kWh/year (E-Control press release 18 Dec 2025,
#        "Stromnetzentgelte für Haushalte ab 2026")
#   0.10 ct electricity levy for households in 2026 (Elektrizitätsabgabegesetz,
#        amendment passed by the Nationalrat on 16 Dec 2025; 1.5 ct before)
#   0.74 ct renewables levy, grid level 7 not metered (Erneuerbaren-
#        Förderbeitragsverordnung 2025, BGBl. II Nr. 419/2024)
#   1.50 ct supplier margin of an hourly tariff (aWATTar HOURLY, awattar.at).
#        aWATTar charges it per kWh on top of its monthly fee (4.79 EUR net),
#        so it belongs in the markup and is not counted twice.
#   (9.40 + 0.10 + 0.74 + 1.50) x 1.20 = 14.09
COUNTRIES = {
    # bidding zone at Energy-Charts, VAT, default markup ct/kWh incl. VAT
    "DE": {"bzn": "DE-LU", "vat": 0.19, "markup": 18.9},
    "AT": {"bzn": "AT", "vat": 0.20, "markup": 14.0},
}
DEFAULT_COUNTRY = "DE"
DEFAULT_EXTRA_FEE = 6.0

HISTORY_MONTHS = 12  # the current calendar month and the 11 before
UPDATE_INTERVAL_HOURS = 6

# Verdict: below this share of the fixed cost the difference counts as "about equal"
VERDICT_MARGIN = 0.03

PRICE_API = "https://api.energy-charts.info/price"
PRICE_SOURCE = "Energy-Charts (Fraunhofer ISE), Bundesnetzagentur | SMARD.de, CC BY 4.0"
STORAGE_VERSION = 1
PRICE_STORE_KEY = f"{DOMAIN}.prices"  # cached spot prices in .storage

CARD_URL_PATH = "/dynamic_tariff_check_card"
CARD_FILENAME = "dynamic-tariff-check-card.js"
