# Dynamic Tariff Check

Would a dynamic electricity tariff have paid off for you? Dynamic Tariff Check takes your real grid import from the Home Assistant energy dashboard, prices every hour with your fixed tariff and with a dynamic tariff, and tells you the difference, in total and month by month.

Works in Germany and Austria (day-ahead zones DE-LU and AT). English and German.

**Deutsch:** [Anleitung auf Deutsch weiter unten](#deutsch).

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5)](https://github.com/hacs/default)

[![Open your Home Assistant instance and open this repository in the Marketplace / Repository im Marketplace deiner Home-Assistant-Instanz öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Cangos655&repository=dynamic-tariff-check&category=integration)

![The Dynamic Tariff Check card in light and dark mode](docs/card-light-dark.webp)

*Example values, not real data.*

## Quick start

1. Open **Settings → Marketplace** (Home Assistant 2026.11 or newer) or HACS (older versions), search for **Dynamic Tariff Check** and install it. Or use the button above.
2. Only with HACS (older versions): restart Home Assistant. The Marketplace needs no restart for the first installation.
3. **Settings → Devices & services → Add integration → Dynamic Tariff Check.**
4. Enter your energy price from your electricity bill (ct/kWh incl. VAT). Everything else is filled in already.
5. Add the card to a dashboard: **Edit dashboard → Add card → Dynamic Tariff Check.**

## Installation

**Home Assistant 2026.11 or newer: Marketplace**

1. Open **Settings → Marketplace** and search for **Dynamic Tariff Check**, or use the button above.
2. Install it. No restart is needed.
3. Go to **Settings → Devices & services → Add integration → Dynamic Tariff Check**.

**Older versions: HACS**

1. Open HACS and search for **Dynamic Tariff Check**.
2. Download it and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Dynamic Tariff Check**.

If you added this repository to HACS as a custom repository before, you can remove that entry now. The integration stays installed.

## Setup

<img src="docs/setup.webp" alt="Setup dialog: only the energy price needs to be entered" width="432">

One field needs your input: **your energy price** in ct/kWh including VAT, as it is on your electricity bill. In Austria the bill shows the energy price and the grid charges separately: enter both together per kWh (energy price + grid charges + levies, incl. VAT), because the markup below includes the grid as well.

Already filled in, change them if you like:

| Field | Default | Meaning |
|---|---|---|
| Country | from your Home Assistant settings | Sets the day-ahead price zone and the VAT |
| Dynamic tariff markup | DE 18.9 ct/kWh, AT 14 ct/kWh | What a dynamic tariff costs per kWh on top of the spot price: grid fees and levies (plus the supplier's per-kWh charge, if it has one), incl. VAT. A typical value, check offers and your grid area (see below) |
| Base fee difference | 6 €/month | The dynamic tariff's base fee minus yours. Dynamic suppliers usually take their margin here, as a monthly fee. Negative if the dynamic tariff's base fee is lower than yours |

**Already on a dynamic tariff?** Enter the fixed price of an offer you are considering in the energy price field. The card then shows an estimate of what the dynamic tariff cost you and what that offer would have cost.

The grid import comes from the energy dashboard (**Settings → Dashboards → Energy → Electricity grid**). If no grid import is set there, the setup asks for a kWh meter. All settings can be changed later under **Configure**.

## Card

The card is installed with the integration. Add it to a dashboard: **Edit dashboard → Add card → Dynamic Tariff Check**. It finds the integration on its own.

<img src="docs/result-months.webp" alt="Result with the verdict, both totals and one bar pair per month" width="366">

It shows a clear verdict, the difference in euros, both totals, today's dynamic price per hour against your fixed price, a bar per month (fixed vs. dynamic) and the assumptions used. The spot price source is named in the setup dialog, in the small print of the card and below.

## Sensors

| Sensor | |
|---|---|
| Dynamic savings total | Positive: the dynamic tariff would have been cheaper. Carries the month list as attributes |
| Fixed cost / dynamic cost total | Over the whole evaluated period |
| … this month / … last month | The same per calendar month |
| Average dynamic price | ct/kWh you would have paid on average, weighted by your consumption |
| Evaluated days | Length of the period |

## Calculation

- Period: the current calendar month and the 11 before it (12 months, like the bars of the card), or from the first hourly long-term statistics of the grid import if they start later. Updated every 6 hours.
- Fixed: grid import of the hour × your energy price.
- Dynamic: grid import of the hour × (spot price of the hour × (1 + VAT) + markup). Since October 2025 the spot market trades quarter hours: the hour uses the mean of its four quarter-hour prices.
- The base fee difference is added per month (subtracted if negative), pro rata for months only partly covered.
- Hours without a spot price count for neither tariff. The card then shows how many kWh were left out, and the missing prices are asked for again later.
- Only grid import counts. Solar self-consumption, battery and feed-in are not part of the comparison.
- Behaviour stays as it was: the check does not simulate shifting consumption into cheap hours.

Spot prices: [Energy-Charts](https://www.energy-charts.info/) (Fraunhofer ISE), data from Bundesnetzagentur | SMARD.de, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They are loaded once at startup for the whole period and then only for new hours, and kept locally.

### Where the default markup comes from

- **Germany, 18.9 ct/kWh (as of October 2026):** BDEW-Strompreisanalyse Oktober 2026, households with 3,500 kWh/year. On the reference date 1 Oct 2026 (new-customer tariffs) the average price is 38.9 ct: 9.2 ct grid charge and 12.9 ct taxes and levies incl. 6.2 ct VAT. Grid charge plus taxes and levies without VAT, plus 19 % VAT: (9.2 + 6.7) × 1.19 = 18.9 ct. The 2026 year average in the same analysis (37.3 ct; 9.24 ct grid, 6.66 ct taxes and levies without VAT) gives the same 18.9 ct. German dynamic suppliers (e.g. Tibber) take their margin as a monthly fee, which the base fee difference covers, so no margin is added per kWh.
- **Austria, 14 ct/kWh (as of 2026):** net 9.40 ct average grid charge (E-Control, press release of 18 Dec 2025, households, grid level 7 not metered, 3,500 kWh/year) + 0.10 ct electricity levy for households in 2026 (Elektrizitätsabgabegesetz, amended Dec 2025; 1.5 ct before and, unless extended, again from 2027) + 0.74 ct renewables levy (Erneuerbaren-Förderbeitragsverordnung 2025, BGBl. II Nr. 419/2024) + 1.50 ct supplier charge per kWh of an hourly tariff (aWATTar HOURLY, which charges this per kWh in addition to its monthly fee), all plus 20 % VAT. Grid charges differ by area, from 6.93 ct (Vorarlberg) to 19.67 ct (Kleinwalsertal) net in the same E-Control table: adjust the markup to your area.

This is an estimate based on typical values, not an offer and not advice.

## Deutsch

Hätte sich ein dynamischer Stromtarif für dich gelohnt? Dynamic Tariff Check nimmt deinen echten Netzbezug aus dem Energie-Dashboard von Home Assistant. Jede Stunde wird einmal mit deinem festen Tarif und einmal mit einem dynamischen Tarif berechnet. Du siehst den Unterschied gesamt und für jeden Monat.

Für Deutschland und Österreich (Börsenpreis-Zonen DE-LU und AT). Die Oberfläche gibt es auf Deutsch und Englisch.

### Schnellstart

1. **Einstellungen → Marketplace** öffnen (Home Assistant 2026.11 oder neuer) oder HACS (ältere Versionen), nach **Dynamic Tariff Check** suchen und installieren. Oder den Knopf oben nutzen.
2. Nur bei HACS (ältere Versionen): Home Assistant neu starten. Beim Marketplace ist für die erste Installation kein Neustart nötig.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Dynamic Tariff Check.**
4. Deinen Arbeitspreis von der Stromrechnung eintragen (ct/kWh inkl. MwSt.). Alles andere ist schon ausgefüllt.
5. Die Karte auf ein Dashboard legen: **Dashboard bearbeiten → Karte hinzufügen → Dynamic Tariff Check.**

Wer das Repository früher als benutzerdefiniertes Repository in HACS hinzugefügt hat, kann diesen Eintrag jetzt entfernen. Die Integration bleibt installiert.

### Einrichtung

Nur ein Feld musst du ausfüllen: **deinen Arbeitspreis** in ct/kWh inklusive MwSt., so wie er auf der Stromrechnung steht. In Österreich stehen Energiepreis und Netzentgelte getrennt auf der Rechnung. Trag beides zusammen je kWh ein (Energiepreis + Netzentgelte + Abgaben, inkl. MwSt.), weil auch der Aufschlag unten das Netz enthält.

Schon ausgefüllt, du kannst die Werte ändern:

| Feld | Vorgabe | Bedeutung |
|---|---|---|
| Land | aus den Einstellungen von Home Assistant | Bestimmt die Börsenpreis-Zone und die MwSt. |
| Aufschlag dynamischer Tarif | DE 18,9 ct/kWh, AT 14 ct/kWh | Was ein dynamischer Tarif je kWh zusätzlich zum Börsenpreis kostet: Netzentgelte und Abgaben (plus ein Arbeitspreis-Aufschlag des Anbieters, falls er einen hat), inkl. MwSt. Ein Richtwert, vergleiche mit Angeboten und deinem Netzgebiet |
| Unterschied Grundgebühr pro Monat | 6 €/Monat | Grundgebühr des dynamischen Tarifs minus deine jetzige. Dynamische Anbieter nehmen ihre Marge meist hier, als Monatsgebühr. Negativ, wenn der dynamische Tarif die günstigere Grundgebühr hat |

**Du hast schon einen dynamischen Tarif?** Trag ins Feld Arbeitspreis den Festpreis eines Angebots ein, das du dir überlegst. Die Karte zeigt dann geschätzt, was dich der dynamische Tarif gekostet hat und was das Angebot gekostet hätte.

Den Netzbezug liest die Integration aus dem Energie-Dashboard (**Einstellungen → Dashboards → Energie → Stromnetz**). Ist dort kein Netzbezug eingetragen, fragt die Einrichtung nach einem kWh-Zähler. Alles lässt sich später unter **Konfigurieren** ändern.

### Karte

Die Karte kommt mit der Integration und findet sie von selbst. Sie zeigt ein klares Urteil, den Unterschied in Euro und beide Summen. Dazu kommen der dynamische Preis jeder Stunde von heute (und morgen, sobald die Börse ihn kennt) im Vergleich zu deinem festen Preis, ein Balkenpaar je Monat (fest und dynamisch) und die Annahmen der Rechnung.

### Sensoren

| Sensor | |
|---|---|
| Ersparnis dynamisch gesamt | Positiv: Der dynamische Tarif wäre günstiger gewesen. Enthält die Monate als Attribute |
| Kosten fest gesamt / Kosten dynamisch gesamt | Über den ganzen ausgewerteten Zeitraum |
| … dieser Monat / … letzter Monat | Dasselbe je Kalendermonat |
| Durchschnittspreis dynamisch | ct/kWh, die du im Schnitt gezahlt hättest, gewichtet nach deinem Verbrauch |
| Ausgewertete Tage | Länge des Zeitraums |

### Rechnung

- Zeitraum: der laufende Kalendermonat und die 11 davor (12 Monate, wie die Balken der Karte). Fangen die stündlichen Langzeitstatistiken des Netzbezugs später an, gilt ihr Beginn. Neu gerechnet wird alle 6 Stunden.
- Fest: Netzbezug der Stunde × dein Arbeitspreis.
- Dynamisch: Netzbezug der Stunde × (Börsenpreis der Stunde × (1 + MwSt.) + Aufschlag). Seit Oktober 2025 handelt die Börse Viertelstunden, für die Stunde zählt der Mittelwert ihrer vier Viertelstunden-Preise.
- Der Unterschied bei der Grundgebühr kommt je Monat dazu (oder wird abgezogen, wenn er negativ ist), anteilig für angefangene Monate.
- Stunden ohne Börsenpreis zählen für keinen der beiden Tarife. Die Karte zeigt dann, wie viele kWh fehlen. Die fehlenden Preise werden später noch einmal abgefragt.
- Es zählt nur der Netzbezug. Eigenverbrauch aus Solarstrom, Batterie und Einspeisung gehören nicht zum Vergleich.
- Dein Verhalten bleibt, wie es war: Der Check rechnet nicht durch, was es bringt, Verbrauch in günstige Stunden zu verschieben.

Börsenpreise: [Energy-Charts](https://www.energy-charts.info/) (Fraunhofer ISE), Daten von Bundesnetzagentur | SMARD.de, Lizenz [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Sie werden beim Start einmal für den ganzen Zeitraum geladen, danach nur noch für neue Stunden, und lokal gespeichert. Woher die Vorgaben für den Aufschlag kommen, steht oben unter [Where the default markup comes from](#where-the-default-markup-comes-from) (BDEW-Strompreisanalyse für Deutschland, E-Control für Österreich).

Eine Schätzung mit typischen Werten, kein Angebot und keine Beratung.

Mehr zur Frage, ob sich ein dynamischer Stromtarif lohnt: [Ratgeber auf SmartLifeNow](https://smartlifenow.de/ratgeber/dynamischer-stromtarif-lohnt-sich/).

## Support

Dynamic Tariff Check is free and stays free. If it is useful to you and you would like to support the project, I'd appreciate a coffee: [paypal.me/itrend24](https://www.paypal.me/itrend24)

**Auf Deutsch:** Dynamic Tariff Check ist kostenlos und bleibt es. Wenn es dir hilft, freue ich mich über einen Kaffee: [paypal.me/itrend24](https://www.paypal.me/itrend24)
