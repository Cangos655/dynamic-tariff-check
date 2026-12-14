/**
 * Dynamic Tariff Check card – would a dynamic electricity tariff have paid off?
 *
 * Config (all optional, the card finds the integration's sensor itself):
 *   type: custom:dynamic-tariff-check-card
 *   title: "Dynamic tariff?"
 */

const CARD_VERSION = "0.1.1";
const SETUP_LINK = "/config/integrations/integration/dynamic_tariff_check";

const TEXT = {
  en: {
    title: "Dynamic tariff?",
    verdict: {
      dynamic: "Dynamic would have been cheaper",
      fixed: "Your fixed tariff fits",
      equal: "Hardly any difference",
    },
    big: {
      dynamic: (v) => `about ${v} less`,
      fixed: (v) => `${v} cheaper`,
      equal: (v) => `about ${v} difference`,
    },
    sub: {
      dynamic: "with a dynamic tariff",
      fixed: "than a dynamic tariff",
      equal: "between fixed and dynamic",
    },
    period: (d) => `in the last ${d} ${d === 1 ? "day" : "days"}`,
    since: (date) => `since ${date}`,
    per_year: (v) => `about ${v} per year`,
    fixed: "Fixed",
    dynamic: "Dynamic",
    avg: "Average price",
    yours: "your price",
    months: "Per month",
    prev: "Previous month",
    next: "Next month",
    month_detail: (kwh) => `${kwh} kWh from the grid`,
    month_saved: (v) => `dynamic ${v} cheaper`,
    month_more: (v) => `dynamic ${v} more expensive`,
    assumptions: (markup, fee, vat) =>
      `Assumed dynamic tariff: spot price + ${vat} VAT + ${markup}, base fee ${fee}/month. Grid import only.`,
    change: "Change assumptions",
    disclaimer: "Estimate based on typical values, not tariff advice.",
    sources: (country) =>
      `Spot prices: Energy-Charts (Fraunhofer ISE), data Bundesnetzagentur | SMARD.de, CC BY 4.0. Default markup: ${
        country === "AT" ? "E-Control, as of 18 Dec 2025" : "BDEW electricity price analysis, as of 1 Oct 2026"}.`,
    today: "Today, dynamic price per hour",
    your_price: (v) => `your price ${v}`,
    now: (v) => `now ${v}`,
    at_hour: (h, v) => `${h}:00 ${v}`,
    back_now: "Show current hour",
    day_today: "Today",
    day_tomorrow: "Tomorrow",
    day_avg: (v) => `average ${v}`,
    tomorrow: "Tomorrow, dynamic price per hour",
    back_avg: "Show average",
    cheaper_hours: (n, total) => `${n} of ${total} hours cheaper than your price`,
    cheapest: (h, v) => `cheapest ${h}:00 at ${v}`,
    dearest: (h, v) => `most expensive ${h}:00 at ${v}`,
    missing: (kwh) => `${kwh} kWh had no spot price and are left out.`,
    not_set_up: "Dynamic Tariff Check is not set up yet.",
    set_up: "Set up",
    no_data: "No grid import found yet. The comparison appears once the energy dashboard has recorded at least one hour.",
    unavailable: "The comparison is not available right now. Usually the spot prices could not be loaded.",
    retry: "Try again",
    month_names: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  },
  de: {
    title: "Dynamischer Tarif?",
    verdict: {
      dynamic: "Dynamisch wäre günstiger gewesen",
      fixed: "Dein fester Tarif passt",
      equal: "Kaum ein Unterschied",
    },
    big: {
      dynamic: (v) => `ca. ${v} weniger`,
      fixed: (v) => `${v} günstiger`,
      equal: (v) => `ca. ${v} Unterschied`,
    },
    sub: {
      dynamic: "mit einem dynamischen Tarif",
      fixed: "als ein dynamischer Tarif",
      equal: "zwischen fest und dynamisch",
    },
    period: (d) => `in den letzten ${d} ${d === 1 ? "Tag" : "Tagen"}`,
    since: (date) => `seit ${date}`,
    per_year: (v) => `etwa ${v} pro Jahr`,
    fixed: "Fest",
    dynamic: "Dynamisch",
    avg: "Durchschnittspreis",
    yours: "dein Preis",
    months: "Je Monat",
    prev: "Vorheriger Monat",
    next: "Nächster Monat",
    month_detail: (kwh) => `${kwh} kWh aus dem Netz`,
    month_saved: (v) => `dynamisch ${v} günstiger`,
    month_more: (v) => `dynamisch ${v} teurer`,
    assumptions: (markup, fee, vat) =>
      `Angenommener dynamischer Tarif: Börsenpreis + ${vat} MwSt. + ${markup}, Grundgebühr ${fee}/Monat. Nur Netzbezug.`,
    change: "Annahmen ändern",
    disclaimer: "Schätzung mit typischen Werten, keine Tarifberatung.",
    sources: (country) =>
      `Börsenpreise: Energy-Charts (Fraunhofer ISE), Daten Bundesnetzagentur | SMARD.de, CC BY 4.0. Vorgabe-Aufschlag: ${
        country === "AT" ? "E-Control, Stand 18.12.2025" : "BDEW-Strompreisanalyse, Stand 01.10.2026"}.`,
    today: "Heute, dynamischer Preis je Stunde",
    your_price: (v) => `dein Preis ${v}`,
    now: (v) => `jetzt ${v}`,
    at_hour: (h, v) => `${h} Uhr ${v}`,
    back_now: "Aktuelle Stunde zeigen",
    day_today: "Heute",
    day_tomorrow: "Morgen",
    day_avg: (v) => `Ø ${v}`,
    tomorrow: "Morgen, dynamischer Preis je Stunde",
    back_avg: "Durchschnitt zeigen",
    cheaper_hours: (n, total) => `${n} von ${total} Stunden günstiger als dein Preis`,
    cheapest: (h, v) => `günstigste ${h} Uhr mit ${v}`,
    dearest: (h, v) => `teuerste ${h} Uhr mit ${v}`,
    missing: (kwh) => `Für ${kwh} kWh fehlte der Börsenpreis, sie sind nicht eingerechnet.`,
    not_set_up: "Dynamic Tariff Check ist noch nicht eingerichtet.",
    set_up: "Einrichten",
    no_data: "Noch kein Netzbezug gefunden. Der Vergleich erscheint, sobald das Energie-Dashboard mindestens eine Stunde aufgezeichnet hat.",
    unavailable: "Der Vergleich ist gerade nicht verfügbar. Meist ließen sich die Börsenpreise nicht laden.",
    retry: "Erneut versuchen",
    month_names: ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"],
  },
};

// Colour and sign follow what is good for the user, never red: a fixed
// tariff that is cheaper is a good result, too.
const ICON = {
  dynamic: '<path d="M12 11v6M12 7.6v.01" />',
  fixed: '<path d="M5 12.5l4.5 4.5L19 7.5" />',
  equal: '<path d="M6 9.5h12M6 14.5h12" />',
};

class DynamicTariffCheckCard extends HTMLElement {
  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const de = (document.documentElement.lang || navigator.language || "en").startsWith("de");
    return {
      schema: [{ name: "title", selector: { text: {} } }],
      computeLabel: () => (de ? "Titel" : "Title"),
    };
  }

  setConfig(config) {
    this._config = { ...config };
    this._month = null;
    this._hour = null; // start (Unix s) of the tapped hour of the day curve, null = current hour
    this._tomorrow = false; // day curve shows tomorrow
    this._sig = null;
    this._render(true);
  }

  set hass(hass) {
    this._hass = hass;
    this._render(false);
  }

  getCardSize() {
    return 7;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  /* ---------- helpers ---------- */

  get _lang() {
    return this._hass?.locale?.language || this._hass?.language || "en";
  }

  get _t() {
    return TEXT[this._lang.split("-")[0]] || TEXT.en;
  }

  _findEntity() {
    const states = this._hass?.states || {};
    const entities = this._hass?.entities || {};
    // Only trust entities created by this integration, never a look-alike from MQTT or templates.
    const ours = (id) => entities[id]?.platform === "dynamic_tariff_check";
    const configured = this._config?.entity;
    if (configured && ours(configured) && states[configured]?.attributes?.dynamic_tariff_check === true) {
      return configured;
    }
    const byAttr = Object.keys(states).find(
      (id) => id.startsWith("sensor.") && ours(id) && states[id].attributes?.dynamic_tariff_check === true
    );
    if (byAttr) return byAttr;
    // Unavailable entities lose their attributes: fall back to the registry.
    return Object.keys(entities).find(
      (id) => entities[id].platform === "dynamic_tariff_check"
        && entities[id].translation_key === "savings_total" && states[id]
    ) || null;
  }

  _signedMoney(value, currency) {
    // base fee difference: "+6,00 €" or "−3,00 €" (negative = dynamic is cheaper)
    return `${value < 0 ? "\u2212" : "+"}${this._money(Math.abs(value), currency)}`;
  }

  _money(value, currency, digits) {
    const d = digits ?? (Math.abs(value) >= 1000 ? 0 : 2);
    try {
      return new Intl.NumberFormat(this._lang, {
        style: "currency", currency: currency || "EUR",
        minimumFractionDigits: d, maximumFractionDigits: d,
      }).format(value);
    } catch (e) {
      return `${value.toFixed(d)} ${currency || ""}`;
    }
  }

  _num(value, digits = 0) {
    return new Intl.NumberFormat(this._lang, {
      minimumFractionDigits: digits, maximumFractionDigits: digits,
    }).format(value);
  }

  _ct(value) {
    return `${this._num(value, 2)} ct/kWh`;
  }

  _monthLabel(key, long) {
    const [y, m] = key.split("-").map(Number);
    if (long) {
      try {
        return new Intl.DateTimeFormat(this._lang, { month: "long", year: "numeric" })
          .format(new Date(y, m - 1, 1));
      } catch (e) { /* fall through */ }
    }
    return `${this._t.month_names[m - 1]} ${String(y).slice(2)}`;
  }

  _esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[c]);
  }

  /* ---------- render ---------- */

  _render(force) {
    if (!this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    if (!this._hass) return;
    this.toggleAttribute("dark", !!this._hass.themes?.darkMode);

    const entityId = this._findEntity();
    const stateObj = entityId ? this._hass.states[entityId] : null;
    const sig = JSON.stringify([
      stateObj?.state, stateObj?.attributes?.calculated_at, stateObj?.attributes?.upcoming?.length, this._month, this._lang,
      !!this._hass.themes?.darkMode, Math.floor(Date.now() / 3600000),
    ]);
    if (!force && sig === this._sig) return;
    this._sig = sig;

    const t = this._t;
    let body;
    if (!stateObj) {
      body = this._message(t.not_set_up, t.set_up, SETUP_LINK);
    } else if (stateObj.state === "unavailable") {
      body = this._message(t.unavailable, t.retry, null, entityId);
    } else {
      const a = stateObj.attributes;
      const months = Array.isArray(a.months) ? a.months : [];
      body = months.length && a.verdict
        ? this._result(Number(stateObj.state), a, months)
        : this._message(t.no_data);
    }

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <h2 class="title">${this._esc(this._config.title || t.title)}</h2>
        ${body}
      </ha-card>`;
    this._bind(entityId);
  }

  _message(text, buttonLabel, link, retryEntity) {
    let button = "";
    if (buttonLabel && link) {
      button = `<a class="btn" href="${link}" data-nav="${link}">${this._esc(buttonLabel)}</a>`;
    } else if (buttonLabel && retryEntity) {
      button = `<button class="btn" data-retry="${this._esc(retryEntity)}">${this._esc(buttonLabel)}</button>`;
    }
    return `<div class="empty"><p>${this._esc(text)}</p>${button}</div>`;
  }

  _result(savings, a, months) {
    const t = this._t;
    const cur = a.currency;
    const days = Math.max(1, Math.round(a.days || 0));
    // under 10 a year is no real difference either, whatever the share
    const yearly = a.savings_per_year != null ? Math.abs(a.savings_per_year) : Math.abs(savings) * 365 / days;
    const verdict = a.verdict === "equal" || yearly < 10 ? "equal"
      : savings > 0 ? "dynamic" : "fixed";
    const amount = this._money(Math.abs(savings), cur);
    const headline = t.big[verdict](amount);
    const fixedTotal = months.reduce((s, m) => s + (m.fixed || 0), 0);
    const dynTotal = months.reduce((s, m) => s + (m.dynamic || 0), 0);
    const perYear = days < 360 && a.savings_per_year != null
      ? ` · ${t.per_year(this._money(Math.abs(a.savings_per_year), cur, 0))}`
      : "";

    // month selection: default is the last full month (or the only one)
    const keys = months.map((m) => m.month);
    let idx = keys.indexOf(this._month);
    if (idx < 0) idx = months.length >= 2 ? months.length - 2 : months.length - 1;
    const sel = months[idx];

    const top = Math.max(...months.map((m) => Math.max(m.fixed || 0, m.dynamic || 0)), 0.01);
    const bars = months.map((m, i) => `
      <button type="button" class="col${i === idx ? " sel" : ""}" data-month="${this._esc(m.month)}"
        tabindex="-1" aria-hidden="true">
        <span class="pair">
          <span class="b fixed" style="height:${Math.max(1, ((m.fixed || 0) / top) * 100)}%"></span>
          <span class="b dyn" style="height:${Math.max(1, ((m.dynamic || 0) / top) * 100)}%"></span>
        </span>
        <span class="mlabel">${this._esc(this._t.month_names[Number(m.month.slice(5)) - 1])}</span>
      </button>`).join("");

    const diff = (sel.fixed || 0) - (sel.dynamic || 0);
    const selText = diff >= 0
      ? t.month_saved(this._money(diff, cur))
      : t.month_more(this._money(-diff, cur));

    const vat = `${this._num((a.vat || 0) * 100)} %`;
    const missing = a.missing_kwh > 0.05
      ? `<p class="warn">${this._esc(t.missing(this._num(a.missing_kwh, 1)))}</p>` : "";

    return `
      ${this._day(a)}
      <div class="verdict v-${this._esc(verdict)}">
        <svg class="sign" viewBox="0 0 24 24" aria-hidden="true">${ICON[verdict] || ""}</svg>
        <div>
          <div class="vtext">${this._esc(t.verdict[verdict] || "")}</div>
          <div class="big">${this._esc(headline)}</div>
          <div class="sub">${this._esc(t.sub[verdict])} · ${this._esc(this._since(a) || t.period(days))}${this._esc(perYear)}</div>
        </div>
      </div>
      <div class="stats">
        <div><span class="k"><i class="sw fixed"></i>${this._esc(t.fixed)}</span>
          <span class="v">${this._esc(this._money(fixedTotal, cur))}</span>
          <span class="s">${this._esc(this._ct(a.fixed_price || 0))}</span></div>
        <div><span class="k"><i class="sw dyn"></i>${this._esc(t.dynamic)}</span>
          <span class="v">${this._esc(this._money(dynTotal, cur))}</span>
          <span class="s">${this._esc(t.avg)} ${this._esc(this._ct(a.avg_dynamic_price || 0))}</span></div>
      </div>
      <div class="months">
        <div class="mhead">
          <span class="k">${this._esc(t.months)}</span>
        </div>
        <div class="chart${months.length > 7 ? " many" : ""}">${bars}</div>
        <div class="msel">
          <button type="button" class="nav" data-step="-1" aria-label="${this._esc(t.prev)}"
            ${idx === 0 ? "disabled" : ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
          <div class="mdetail" aria-live="polite">
            <div class="mname">${this._esc(this._monthLabel(sel.month, true))}</div>
            <div class="mvals">${this._esc(t.fixed)} ${this._esc(this._money(sel.fixed || 0, cur))} ·
              ${this._esc(t.dynamic)} ${this._esc(this._money(sel.dynamic || 0, cur))}</div>
            <div class="s">${this._esc(selText)} · ${this._esc(t.month_detail(this._num(sel.kwh || 0)))}</div>
          </div>
          <button type="button" class="nav" data-step="1" aria-label="${this._esc(t.next)}"
            ${idx === months.length - 1 ? "disabled" : ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
        </div>
      </div>
      ${missing}
      <div class="foot">
        <p>${this._esc(t.assumptions(this._ct(a.markup || 0), this._signedMoney(a.extra_fee || 0, cur), vat))}</p>
        <p>${this._esc(t.disclaimer)} ${this._esc(t.sources(a.country))}</p>
        <div class="links">
          <a href="${SETUP_LINK}" data-nav="${SETUP_LINK}">${this._esc(t.change)}</a>
        </div>
      </div>`;
  }

  _since(a) {
    // start of the evaluated period, the same months the bars show
    if (!Number.isFinite(Number(a.since)) || !a.since) return "";
    try {
      const date = new Intl.DateTimeFormat(this._lang.startsWith("de") ? "de-DE" : "en-GB", {
        timeZone: this._hass?.config?.time_zone, day: "numeric", month: "long", year: "numeric",
      }).format(new Date(Number(a.since) * 1000));
      return this._t.since(date);
    } catch (e) {
      return "";
    }
  }

  _local(ts) {
    // date and hour in Home Assistant's time zone, not the browser's
    const tz = this._hass?.config?.time_zone;
    try {
      const parts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
        timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit",
        hour: "2-digit", hourCycle: "h23",
      }).formatToParts(new Date(ts * 1000)).map((p) => [p.type, p.value]));
      const date = `${parts.year}-${parts.month}-${parts.day}`;
      return { date, hour: Number(parts.hour), key: `${date} ${parts.hour}` };
    } catch (e) {
      const d = new Date(ts * 1000);
      const date = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
      return { date, hour: d.getHours(), key: `${date} ${d.getHours()}` };
    }
  }

  _day(a) {
    const t = this._t;
    const nowTs = Date.now() / 1000;
    const now = this._local(nowTs);
    // keyed by the hour start: on the day the clocks go back, 02:00 comes twice
    const all = (Array.isArray(a.upcoming) ? a.upcoming : [])
      .map((p) => ({ ...this._local(p.start), start: Number(p.start), price: Number(p.price) }))
      .filter((p) => Number.isFinite(p.price));
    const todayHours = all.filter((p) => p.date === now.date);
    const next = all.find((p) => p.date > now.date)?.date;
    const nextHours = next ? all.filter((p) => p.date === next) : [];
    const hasNext = nextHours.length >= 2;
    if (!hasNext) this._tomorrow = false;
    const showNext = this._tomorrow && hasNext;
    const hours = showNext ? nextHours : todayHours;
    if (hours.length < 2) return "";
    const isToday = !showNext;
    const fixed = Number(a.fixed_price) || 0;
    // Scale from a little below the lowest value, so the day's swing shows;
    // the dashed line and the numbers below give the absolute level.
    const hi = Math.max(...hours.map((h) => h.price), fixed);
    const lo = Math.min(...hours.map((h) => h.price), fixed);
    const span = Math.max(hi - lo, 1);
    const floor = Math.max(0, lo - span * 0.6);
    const top = hi + span * 0.15;
    const pct = (v) => Math.max(0, Math.min(100, ((v - floor) / (top - floor)) * 100));
    const cheap = hours.filter((h) => h.price < fixed);
    const min = hours.reduce((m, h) => (h.price < m.price ? h : m));
    const max = hours.reduce((m, h) => (h.price > m.price ? h : m));
    const cur = isToday ? hours.find((h) => h.start <= nowTs && nowTs < h.start + 3600) : null;
    const picked = this._hour != null ? hours.find((h) => h.start === this._hour) || null : null;
    if (!picked) this._hour = null;
    const two = (n) => String(n).padStart(2, "0");
    const bars = hours.map((h) => {
      const label = t.at_hour(two(h.hour), this._ct(h.price));
      const sel = picked ? h === picked : h === cur;
      return `
      <button type="button" class="hc${sel ? " sel" : ""}" data-hour="${h.start}"
        aria-pressed="${sel ? "true" : "false"}" aria-label="${this._esc(label)}" title="${this._esc(label)}">
        <span class="hb${h.price < fixed ? " low" : ""}${h === cur ? " now" : ""}"
          style="height:${Math.max(1, pct(h.price))}%"></span></button>`;
    }).join("");
    const head = picked
      ? `<button type="button" class="nowval pick" data-hour-reset title="${this._esc(isToday ? t.back_now : t.back_avg)}"
          aria-label="${this._esc(isToday ? t.back_now : t.back_avg)}">${this._esc(t.at_hour(two(picked.hour), this._ct(picked.price)))}</button>`
      : cur ? `<span class="nowval">${this._esc(t.now(this._ct(cur.price)))}</span>`
      : `<span class="nowval">${this._esc(t.day_avg(this._ct(hours.reduce((x, h) => x + h.price, 0) / hours.length)))}</span>`;
    const title = isToday ? t.today : t.tomorrow;
    const label = hasNext
      ? `<span class="seg" role="group" aria-label="${this._esc(title)}">
          <button type="button" data-day="0" aria-pressed="${isToday}">${this._esc(t.day_today)}</button>
          <button type="button" data-day="1" aria-pressed="${!isToday}">${this._esc(t.day_tomorrow)}</button></span>`
      : `<span class="k">${this._esc(title)}</span>`;
    const summary = [
      t.cheaper_hours(cheap.length, hours.length),
      t.cheapest(two(min.hour), this._ct(min.price)),
      t.dearest(two(max.hour), this._ct(max.price)),
    ].join(" · ");
    return `
      <div class="day">
        <div class="mhead">${label}
          <span aria-live="polite">${head}</span></div>
        <div class="dchart" role="group" aria-label="${this._esc(title + ": " + summary)}">
          <div class="hbars">${bars}</div>
          <div class="fixline" style="bottom:${pct(fixed)}%">
            <span>${this._esc(t.your_price(this._ct(fixed)))}</span></div>
        </div>
        <div class="hlabels" aria-hidden="true"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>
        <div class="s">${this._esc(summary)}</div>
      </div>`;
  }

  _bind(entityId) {
    const root = this.shadowRoot;
    const keys = () => {
      const a = this._hass?.states?.[entityId]?.attributes;
      return (a?.months || []).map((m) => m.month);
    };
    root.querySelectorAll("[data-month]").forEach((el) =>
      el.addEventListener("click", () => {
        this._month = el.dataset.month;
        this._render(true);
      })
    );
    root.querySelectorAll("[data-hour]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        const h = Number(el.dataset.hour);
        const nowTs = Date.now() / 1000;
        const same = this._hour === h;
        const isNow = h <= nowTs && nowTs < h + 3600;
        this._hour = same || isNow ? null : h;
        this._render(true);
        // keep the keyboard focus after the re-render; a tap shows no ring
        if (ev.detail === 0) root.querySelector(`[data-hour="${h}"]`)?.focus();
      })
    );
    root.querySelectorAll("[data-day]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        this._tomorrow = el.dataset.day === "1";
        this._hour = null;
        this._render(true);
        if (ev.detail === 0) root.querySelector(`[data-day="${el.dataset.day}"]`)?.focus();
      })
    );
    root.querySelector("[data-hour-reset]")?.addEventListener("click", () => {
      this._hour = null;
      this._render(true);
    });
    root.querySelectorAll("[data-step]").forEach((el) =>
      el.addEventListener("click", () => {
        const list = keys();
        const current = root.querySelector(".col.sel")?.dataset.month;
        const i = Math.min(Math.max(list.indexOf(current) + Number(el.dataset.step), 0), list.length - 1);
        this._month = list[i];
        this._render(true);
        const again = root.querySelector(`[data-step="${el.dataset.step}"]`);
        (again && !again.disabled ? again : root.querySelector("[data-step]:not([disabled])"))?.focus();
      })
    );
    root.querySelectorAll("[data-nav]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        ev.preventDefault();
        history.pushState(null, "", el.dataset.nav);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      })
    );
    root.querySelector("[data-retry]")?.addEventListener("click", (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      this._hass
        .callService("homeassistant", "update_entity", { entity_id: btn.dataset.retry })
        .finally(() => { btn.disabled = false; });
    });
  }
}

const STYLE = `
  :host { display: block;
    --dtc-good: #1b873f; --dtc-info: #00796b; --dtc-even: #6b6b6b;
    --dtc-fixed: var(--secondary-text-color); --dtc-dyn: var(--primary-color); }
  :host([dark]) { --dtc-good: #4cc26f; --dtc-info: #4db6ac; --dtc-even: #9e9e9e; --dtc-sign: #121212; }
  ha-card { padding: 16px; container: dtc / inline-size; }
  .title { margin: 0 0 12px; font-size: 1.25rem; font-weight: 500; line-height: 1.3;
    color: var(--primary-text-color); }
  .verdict { display: flex; gap: 12px; align-items: flex-start; padding: 12px; border-radius: 12px;
    border: 1px solid var(--divider-color); border-left: 6px solid var(--vc); }
  .v-fixed { --vc: var(--dtc-good); } .v-dynamic { --vc: var(--dtc-info); } .v-equal { --vc: var(--dtc-even); }
  .sign { flex: 0 0 32px; width: 32px; height: 32px; border-radius: 50%; background: var(--vc);
    fill: none; stroke: var(--dtc-sign, #fff); stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; padding: 4px;
    box-sizing: border-box; }
  .vtext { font-weight: 600; color: var(--primary-text-color); line-height: 1.3; }
  .big { font-size: 1.75rem; font-weight: 600; line-height: 1.15; margin-top: 4px;
    color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .sub, .s { font-size: 0.8125rem; color: var(--secondary-text-color); line-height: 1.4; }
  .stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
  .stats > div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .k { font-size: 0.8125rem; color: var(--secondary-text-color); display: inline-flex; align-items: center; gap: 6px; }
  .v { font-size: 1.25rem; font-weight: 600; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; }
  .sw.fixed, .b.fixed { background: var(--dtc-fixed); opacity: 0.55; }
  .sw.dyn, .b.dyn { background: var(--dtc-dyn); }
  .day { border-bottom: 1px solid var(--divider-color); padding-bottom: 12px; margin-bottom: 16px; }
  .day .mhead { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .nowval { font-size: 0.8125rem; font-weight: 600; color: var(--primary-text-color); white-space: nowrap;
    font-variant-numeric: tabular-nums; }
  .seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 24px; padding: 2px; gap: 2px; }
  .seg button { min-height: 44px; min-width: 64px; padding: 0 14px; border: 0; border-radius: 20px; cursor: pointer;
    background: transparent; color: var(--secondary-text-color); font: inherit; font-size: 0.875rem; }
  .seg button[aria-pressed="true"] { background: var(--secondary-background-color); color: var(--primary-text-color);
    font-weight: 600; box-shadow: inset 0 0 0 2px var(--primary-color); }
  .seg button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .day .mhead { align-items: center; }
  .dchart { position: relative; height: 110px; margin-top: 4px; }
  .hbars { position: absolute; inset: 0; display: flex; align-items: flex-end; gap: 2px; }
  .hc { flex: 1; min-width: 0; height: 100%; display: flex; align-items: flex-end; padding: 0; margin: 0;
    border: 0; background: transparent; cursor: pointer; color: inherit; -webkit-tap-highlight-color: transparent; }
  .hc:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; border-radius: 2px; }
  .hb { flex: 1; min-width: 0; border-radius: 2px 2px 0 0; background: var(--dtc-fixed); opacity: 0.45; }
  .hc.sel .hb { opacity: 1; outline: 2px solid var(--primary-text-color); outline-offset: 1px; }
  .hb.low { background: var(--dtc-good); opacity: 0.75; }
  .hb.now { opacity: 0.9; }
  .nowval.pick { border: 0; background: transparent; padding: 0; font-family: inherit; cursor: pointer;
    color: var(--primary-color); text-decoration: underline; text-underline-offset: 2px; }
  .fixline { position: absolute; left: 0; right: 0; border-top: 2px dashed var(--primary-text-color);
    pointer-events: none; }
  .fixline span { position: absolute; right: 0; bottom: 3px; font-size: 0.6875rem; padding: 0 4px;
    border-radius: 4px; background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color); white-space: nowrap; }
  .hlabels { display: flex; justify-content: space-between; font-size: 0.625rem; color: var(--secondary-text-color);
    margin: 4px 0 6px; }
  .months { border-top: 1px solid var(--divider-color); padding-top: 12px; }
  .mhead { margin-bottom: 8px; }
  .chart { display: flex; align-items: stretch; gap: 2px; height: 120px; }
  .col { flex: 1; min-width: 0; display: flex; flex-direction: column; justify-content: flex-end; gap: 4px;
    padding: 0; border: 0; background: transparent; cursor: pointer; border-radius: 6px; color: inherit; font: inherit; }
  .col.sel { background: var(--secondary-background-color); }
  .pair { flex: 1; display: flex; align-items: flex-end; justify-content: center; gap: 1px; padding: 0 1px; }
  .b { flex: 1; max-width: 12px; border-radius: 2px 2px 0 0; }
  .mlabel { font-size: 0.625rem; line-height: 1.2; color: var(--secondary-text-color); text-align: center;
    white-space: nowrap; }
  .chart .col:nth-last-child(even) .mlabel { visibility: var(--dtc-odd-labels, visible); }
  .msel { display: flex; align-items: center; gap: 8px; margin-top: 8px; }
  .nav { flex: 0 0 44px; height: 44px; border-radius: 50%; border: 1px solid var(--divider-color);
    background: transparent; color: var(--primary-text-color); cursor: pointer; display: grid; place-items: center; }
  .nav svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.2;
    stroke-linecap: round; stroke-linejoin: round; }
  .nav[disabled] { opacity: 0.35; cursor: default; }
  .mdetail { flex: 1; min-width: 0; text-align: center; }
  .mname { font-weight: 600; color: var(--primary-text-color); }
  .mvals { color: var(--primary-text-color); font-variant-numeric: tabular-nums; font-size: 0.9375rem; }
  .warn { margin: 12px 0 0; font-size: 0.8125rem; color: var(--secondary-text-color); }
  .foot { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--divider-color);
    font-size: 0.75rem; color: var(--secondary-text-color); }
  .foot p { margin: 0 0 6px; line-height: 1.45; }
  .links { display: flex; flex-wrap: wrap; gap: 4px 16px; }
  .links a { color: var(--secondary-text-color); text-decoration: underline; text-underline-offset: 2px;
    min-height: 32px; display: inline-flex; align-items: center; }
  .links a:first-child { color: var(--primary-color); font-weight: 500; }
  .empty { padding: 8px 0 4px; color: var(--primary-text-color); }
  .empty p { margin: 0 0 12px; line-height: 1.45; }
  .btn { display: inline-flex; align-items: center; min-height: 44px; padding: 0 18px; border-radius: 999px;
    border: 0; background: var(--primary-color); color: var(--text-primary-color, #fff); font: inherit;
    font-weight: 500; text-decoration: none; cursor: pointer; }
  .btn[disabled] { opacity: 0.6; cursor: progress; }
  button:focus-visible, a:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  @container dtc (max-width: 400px) { .chart.many { --dtc-odd-labels: hidden; } }
  @media (hover: hover) {
    .col:hover { background: var(--secondary-background-color); }
    .nav:not([disabled]):hover { background: var(--secondary-background-color); }
  }
`;

if (!customElements.get("dynamic-tariff-check-card")) {
  customElements.define("dynamic-tariff-check-card", DynamicTariffCheckCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "dynamic-tariff-check-card",
    name: "Dynamic Tariff Check",
    description: "Shows whether a dynamic electricity tariff would have paid off for you.",
    preview: true,
    documentationURL: "https://github.com/Cangos655/dynamic-tariff-check",
  });
  console.info(`%c DYNAMIC-TARIFF-CHECK-CARD %c ${CARD_VERSION} `,
    "color:#fff;background:#1b873f;font-weight:700", "color:#1b873f");
}
