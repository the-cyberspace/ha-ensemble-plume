/*
 * Ensemble plume card — dashboard card for the Ensemble plume integration
 * (https://github.com/the-cyberspace/ha-ensemble-plume).
 * Draws the fan charts and the daily table from the attributes of the
 * "Plume updated" sensor of that integration. It makes no network requests
 * of its own: the integration fetches the data (Open-Meteo, CC BY 4.0) every
 * 3 hours. MIT licence. No third-party code.
 * Comes with the integration, which serves this file and adds it as a
 * dashboard resource. The guard below keeps a second copy (for example an
 * older separate install of the card) from defining the element twice.
 */
(() => {
  const EPC_VERSION = "0.3.1";
  const TAG = "ensemble-plume-card";
  if (customElements.get(TAG)) return;

  const VIEWS = ["temperature", "precipitation", "gusts", "days", "dunkelflaute"];

  const I18N = {
    en: {
      name: "Ensemble plume",
      description: "Fan charts and daily chances from the ECMWF ensemble (51 members), via the Ensemble plume integration.",
      temperature: "Temperature", precipitation: "Precipitation", gusts: "Wind gusts", days: "Days", dunkelflaute: "Dunkelflaute",
      median: "median", band50: "50 % of members", band90: "90 % of members",
      no_entity: "Choose the “Plume updated” sensor of the Ensemble plume integration.",
      not_found: "Entity not found: {e}", no_data: "No plume data yet.",
      df_off: "Turn on the Dunkelflaute option of the integration to see this view.",
      df_note: "Heuristic: share of members with a mean wind at 100 m below 18 km/h and irradiance below 35 % of a clear day.",
      threshold: "threshold", day: "Day", max: "Max", min: "Min", rain: "Rain", rain_chance: "Rain ≥ 1 mm", frost: "Frost",
      snow: "Snow", storm: "Storm", thunder: "Thunder", slippery: "Slippery", sun: "Sun", spread: "Spread",
      chance: "chance", members: "{n} members", updated: "updated {t}", confident_until: "confident until {d}",
      data_by: "Weather data by Open-Meteo.com", ecmwf: "based on data and products of ECMWF", licence: "CC BY 4.0", derived: "statistics computed by Ensemble plume",
      f_entity: "Plume sensor", f_title: "Title", f_icon: "Icon", f_view: "View", f_days: "Days to show", f_show_tabs: "Show view buttons",
      f_show_strip: "Show day strip", f_language: "Language", auto: "Automatic", h: "h",
      err_config: "Invalid configuration.",
      err_entity: "The entity must be a sensor: the “Plume updated” sensor of the integration.",
      err_view: "The view must be one of: {v}.",
      err_days: "The number of days must be between 1 and 15.",
    },
    nl: {
      name: "Ensemblepluim",
      description: "Waaiergrafieken en dagkansen uit het ECMWF-ensemble (51 leden), via de integratie Ensemble plume.",
      temperature: "Temperatuur", precipitation: "Neerslag", gusts: "Windstoten", days: "Dagen", dunkelflaute: "Duisterluwte",
      median: "mediaan", band50: "50 % van de leden", band90: "90 % van de leden",
      no_entity: "Kies de sensor “Pluim bijgewerkt” van de integratie Ensemble plume.",
      not_found: "Entiteit niet gevonden: {e}", no_data: "Nog geen pluimgegevens.",
      df_off: "Zet de duisterluwte-optie van de integratie aan om deze weergave te zien.",
      df_note: "Vuistregel: aandeel leden met een gemiddelde wind op 100 m onder 18 km/u en straling onder 35 % van een heldere dag.",
      threshold: "drempel", day: "Dag", max: "Max", min: "Min", rain: "Regen", rain_chance: "Regen ≥ 1 mm", frost: "Vorst",
      snow: "Sneeuw", storm: "Storm", thunder: "Onweer", slippery: "Gladheid", sun: "Zon", spread: "Spreiding",
      chance: "kans", members: "{n} leden", updated: "bijgewerkt {t}", confident_until: "zeker tot {d}",
      data_by: "Weergegevens van Open-Meteo.com", ecmwf: "gebaseerd op gegevens en producten van het ECMWF", licence: "CC BY 4.0", derived: "statistiek berekend door Ensemble plume",
      f_entity: "Pluimsensor", f_title: "Titel", f_icon: "Icoon", f_view: "Weergave", f_days: "Aantal dagen", f_show_tabs: "Weergaveknoppen tonen",
      f_show_strip: "Dagstrook tonen", f_language: "Taal", auto: "Automatisch", h: "u",
      err_config: "Ongeldige configuratie.",
      err_entity: "De entiteit moet een sensor zijn: de sensor “Pluim bijgewerkt” van de integratie.",
      err_view: "De weergave moet een van deze zijn: {v}.",
      err_days: "Het aantal dagen moet tussen 1 en 15 liggen.",
    },
    de: {
      name: "Ensemble-Vorhersage",
      description: "Fächerdiagramme und Tageswahrscheinlichkeiten aus dem ECMWF-Ensemble (51 Mitglieder), über die Integration Ensemble plume.",
      temperature: "Temperatur", precipitation: "Niederschlag", gusts: "Windböen", days: "Tage", dunkelflaute: "Dunkelflaute",
      median: "Median", band50: "50 % der Mitglieder", band90: "90 % der Mitglieder",
      no_entity: "Wähle den Sensor „Ensemble-Vorhersage aktualisiert“ der Integration Ensemble plume.",
      not_found: "Entität nicht gefunden: {e}", no_data: "Noch keine Vorhersagedaten.",
      df_off: "Aktiviere die Dunkelflaute-Option der Integration, um diese Ansicht zu sehen.",
      df_note: "Faustregel: Anteil der Mitglieder mit mittlerem Wind in 100 m Höhe unter 18 km/h und Einstrahlung unter 35 % eines wolkenlosen Tages.",
      threshold: "Schwelle", day: "Tag", max: "Max", min: "Min", rain: "Regen", rain_chance: "Regen ≥ 1 mm", frost: "Frost",
      snow: "Schnee", storm: "Sturm", thunder: "Gewitter", slippery: "Glätte", sun: "Sonne", spread: "Streuung",
      chance: "Wahrscheinlichkeit", members: "{n} Mitglieder", updated: "aktualisiert {t}", confident_until: "verlässlich bis {d}",
      data_by: "Wetterdaten von Open-Meteo.com", ecmwf: "basiert auf Daten und Produkten des EZMW (ECMWF)", licence: "CC BY 4.0", derived: "Statistik berechnet von Ensemble plume",
      f_entity: "Sensor der Ensemble-Vorhersage", f_title: "Titel", f_icon: "Symbol", f_view: "Ansicht", f_days: "Anzahl Tage", f_show_tabs: "Ansichtsschaltflächen anzeigen",
      f_show_strip: "Tagesleiste anzeigen", f_language: "Sprache", auto: "Automatisch", h: "h",
      err_config: "Ungültige Konfiguration.",
      err_entity: "Die Entität muss ein Sensor sein: der Sensor „Ensemble-Vorhersage aktualisiert“ der Integration.",
      err_view: "Die Ansicht muss eine der folgenden sein: {v}.",
      err_days: "Die Anzahl der Tage muss zwischen 1 und 15 liegen.",
    },
    fr: {
      name: "Panache d'ensemble",
      description: "Graphiques en éventail et probabilités journalières issus de l'ensemble ECMWF (51 membres), via l'intégration Ensemble plume.",
      temperature: "Température", precipitation: "Précipitations", gusts: "Rafales", days: "Jours", dunkelflaute: "Dunkelflaute",
      median: "médiane", band50: "50 % des membres", band90: "90 % des membres",
      no_entity: "Choisissez le capteur « Panache mis à jour » de l'intégration Ensemble plume.",
      not_found: "Entité introuvable : {e}", no_data: "Pas encore de données de panache.",
      df_off: "Activez l'option Dunkelflaute de l'intégration pour afficher cette vue.",
      df_note: "Règle empirique : part des membres avec un vent moyen à 100 m inférieur à 18 km/h et un rayonnement inférieur à 35 % de celui d'une journée claire (Dunkelflaute : période sombre et sans vent).",
      threshold: "seuil", day: "Jour", max: "Max", min: "Min", rain: "Pluie", rain_chance: "Pluie ≥ 1 mm", frost: "Gel",
      snow: "Neige", storm: "Tempête", thunder: "Orage", slippery: "Verglas", sun: "Soleil", spread: "Dispersion",
      chance: "probabilité", members: "{n} membres", updated: "mis à jour {t}", confident_until: "fiable jusqu'au {d}",
      data_by: "Données météo par Open-Meteo.com", ecmwf: "basé sur des données et produits du CEPMMT (ECMWF)", licence: "CC BY 4.0", derived: "statistiques calculées par Ensemble plume",
      f_entity: "Capteur du panache", f_title: "Titre", f_icon: "Icône", f_view: "Vue", f_days: "Nombre de jours", f_show_tabs: "Afficher les boutons de vue",
      f_show_strip: "Afficher le bandeau des jours", f_language: "Langue", auto: "Automatique", h: "h",
      err_config: "Configuration non valide.",
      err_entity: "L'entité doit être un capteur : le capteur « Panache mis à jour » de l'intégration.",
      err_view: "La vue doit être l'une des suivantes : {v}.",
      err_days: "Le nombre de jours doit être compris entre 1 et 15.",
    },
  };

  const lang = (hass, config) => {
    const wanted = (config && config.language) || (hass && hass.locale && hass.locale.language) || (hass && hass.language) || "en";
    const short = String(wanted).toLowerCase().split("-")[0];
    return I18N[short] ? short : "en";
  };
  const tr = (l, key, vars) => {
    let s = (I18N[l] && I18N[l][key]) || I18N.en[key] || key;
    if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
    return s;
  };
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  // attribute values are untrusted (the card accepts any sensor): only numbers and web links reach the HTML
  const isNum = (v) => v !== null && v !== undefined && v !== "" && Number.isFinite(Number(v));
  const num = (v) => (isNum(v) ? Number(v) : "–");
  const round = (v) => (isNum(v) ? Math.round(Number(v)) : "–");
  const link = (url, fallback) => (/^https?:\/\//i.test(String(url)) ? String(url) : fallback);

  // WMO weather code -> mdi icon
  const ICON = (c) => {
    if (c === 0) return "mdi:weather-sunny";
    if (c <= 2) return "mdi:weather-partly-cloudy";
    if (c === 3) return "mdi:weather-cloudy";
    if (c === 45 || c === 48) return "mdi:weather-fog";
    if (c === 56 || c === 57 || c === 66 || c === 67) return "mdi:weather-snowy-rainy";
    if (c >= 71 && c <= 77) return c === 75 ? "mdi:weather-snowy-heavy" : "mdi:weather-snowy";
    if (c === 85 || c === 86) return "mdi:weather-snowy-heavy";
    if (c === 65 || c === 82 || c === 63 || c === 81) return "mdi:weather-pouring";
    if (c >= 95) return c === 95 ? "mdi:weather-lightning-rainy" : "mdi:weather-hail";
    if (c >= 51) return "mdi:weather-rainy";
    return "mdi:weather-cloudy";
  };

  // every view uses the card accent (STYLE.md); the old per-view variables still override it
  const COLORS = {
    temperature: "var(--ensemble-plume-temperature-color, var(--tc-accent))",
    precipitation: "var(--ensemble-plume-precipitation-color, var(--tc-accent))",
    gusts: "var(--ensemble-plume-gusts-color, var(--tc-accent))",
    dunkelflaute: "var(--ensemble-plume-dunkelflaute-color, var(--tc-accent))",
  };
  // one state line (STYLE.md section 6): kind "", "warning" or "error"
  const msg = (kind, icon, text) => `<div class="tc-msg${kind ? " " + kind : ""}" role="${kind ? "alert" : "status"}"><ha-icon icon="${icon}"></ha-icon><span>${esc(text)}</span></div>`;
  const UNITS = { temperature: "°C", precipitation: "mm / 6 h", gusts: "km/h" };

  const findPlumeEntity = (hass) => {
    if (!hass) return undefined;
    return Object.keys(hass.states).find((id) => {
      const a = hass.states[id].attributes;
      return id.startsWith("sensor.") && a && a.plume_version !== undefined && Array.isArray(a.days);
    });
  };

  const niceStep = (range, target) => {
    const raw = range / Math.max(target, 1);
    const pow = Math.pow(10, Math.floor(Math.log10(raw || 1)));
    for (const m of [1, 2, 2.5, 5, 10]) if (raw <= m * pow) return m * pow;
    return 10 * pow;
  };

  class EnsemblePlumeCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._view = null;
      this._lastState = null;
      this._lastLang = null;
      this._hover = null;
    }

    static getStubConfig(hass) {
      return { entity: findPlumeEntity(hass) || "", view: "temperature", days: 10, show_tabs: true, show_strip: true };
    }

    static getConfigForm() {
      const nl = (navigator.language || "en").split("-")[0];
      const ol = I18N[nl] ? nl : "en";
      return {
        schema: [
          { name: "entity", required: true, selector: { entity: { filter: { integration: "ensemble_plume", domain: "sensor", device_class: "timestamp" } } } },
          { name: "title", selector: { text: {} } },
          { name: "icon", selector: { icon: {} } },
          {
            type: "grid", name: "", schema: [
              { name: "view", selector: { select: { mode: "dropdown", options: VIEWS.map((v) => ({ value: v, label: tr(ol, v) })) } } },
              { name: "days", selector: { number: { min: 3, max: 15, step: 1, mode: "slider" } } },
            ],
          },
          {
            type: "grid", name: "", schema: [
              { name: "show_tabs", selector: { boolean: {} } },
              { name: "show_strip", selector: { boolean: {} } },
            ],
          },
          { name: "language", selector: { select: { mode: "dropdown", options: [{ value: "", label: tr(ol, "auto") }, { value: "en", label: "English" }, { value: "nl", label: "Nederlands" }, { value: "de", label: "Deutsch" }, { value: "fr", label: "Français" }] } } },
        ],
        computeLabel: (s, hass) => {
          const l = lang(hass, null);
          return tr(l, "f_" + s.name);
        },
      };
    }

    setConfig(config) {
      // error messages in the card language (the config language, else Home Assistant, else the browser)
      const el = lang(this._hass || { language: navigator.language }, config && typeof config === "object" ? config : null);
      if (!config || typeof config !== "object") throw new Error(tr(el, "err_config"));
      if (config.entity !== undefined && config.entity !== "" && (typeof config.entity !== "string" || !config.entity.startsWith("sensor."))) {
        throw new Error(tr(el, "err_entity"));
      }
      if (config.view !== undefined && !VIEWS.includes(config.view)) throw new Error(tr(el, "err_view", { v: VIEWS.join(", ") }));
      if (config.days !== undefined && !(Number(config.days) >= 1 && Number(config.days) <= 15)) throw new Error(tr(el, "err_days"));
      this._config = { view: "temperature", days: 10, show_tabs: true, show_strip: true, ...config };
      this._view = this._config.view;
      this._lastState = null;
      if (this._hass) this._render();
    }

    set hass(hass) {
      this._hass = hass;
      if (!this._config) return;
      const id = this._entityId();
      const st = id ? hass.states[id] : undefined;
      const l = lang(hass, this._config);
      const dark = hass.themes && hass.themes.darkMode;
      // only update what changed: the plume state object, the language or the theme
      if (st === this._lastState && l === this._lastLang && dark === this._lastDark) return;
      this._lastState = st;
      this._lastLang = l;
      this._lastDark = dark;
      this._render();
    }

    getCardSize() {
      return 6;
    }

    getGridOptions() {
      // height follows the content (tabs, chart, strip, table)
      return { columns: 12, min_columns: 6 };
    }

    _entityId() {
      return (this._config && this._config.entity) || findPlumeEntity(this._hass);
    }

    _fmtDay(iso, opts) {
      const l = lang(this._hass, this._config);
      const [y, m, d] = iso.split("-").map(Number);
      return new Date(y, m - 1, d, 12).toLocaleDateString(l, opts);
    }

    _render() {
      const hass = this._hass;
      const cfg = this._config;
      const l = lang(hass, cfg);
      const id = this._entityId();
      const st = id ? hass.states[id] : undefined;
      let body, sub = "";
      if (!id) body = msg("", "mdi:cog-outline", tr(l, "no_entity"));
      else if (!st) body = msg("warning", "mdi:alert-circle-outline", tr(l, "not_found", { e: id }));
      else if (!Array.isArray(st.attributes.days) || !st.attributes.series) body = msg("", "mdi:information-outline", tr(l, "no_data"));
      else {
        body = this._content(st, l);
        const updated = new Date(st.state);
        sub = [
          tr(l, "members", { n: st.attributes.members }),
          isNaN(updated) ? "" : tr(l, "updated", { t: updated.toLocaleString(l, { weekday: "long", hour: "2-digit", minute: "2-digit" }) }),
        ].filter(Boolean).join(" · ");
      }

      const title = cfg.title !== undefined ? cfg.title : tr(l, "name");
      const head = title === "" ? "" : `<div class="tc-head"><ha-icon class="tc-icon" icon="${esc(cfg.icon || "mdi:chart-bell-curve")}"></ha-icon>
          <div class="tc-titles"><div class="tc-title">${esc(title)}</div>${sub ? `<div class="tc-sub">${esc(sub)}</div>` : ""}</div></div>`;
      this.shadowRoot.innerHTML = `
        <style>${EnsemblePlumeCard.styles}</style>
        <ha-card>${head}${body}</ha-card>`;
      this._wire(st, l);
    }

    _content(st, l) {
      const cfg = this._config;
      const a = st.attributes;
      const days = a.days.slice(0, Number(cfg.days) || 10);
      const view = this._view;
      let tabs = "";
      if (cfg.show_tabs) {
        tabs = `<div class="tc-btns tabs" role="tablist">${VIEWS.filter((v) => v !== "dunkelflaute" || a.dunkelflaute)
          .map((v) => `<button class="tc-btn" role="tab" data-view="${v}" aria-selected="${v === view}">${esc(tr(l, v))}</button>`)
          .join("")}</div>`;
      }
      let main;
      if (view === "days") main = this._table(days, l, a);
      else if (view === "dunkelflaute") main = this._dunkelflaute(days, l, a);
      else main = this._fanChart(a.series[view], view, days, l);
      const strip = cfg.show_strip && view !== "days" ? this._strip(days.slice(0, 7), l) : "";
      const credit = `<div class="tc-foot"><span><a href="${esc(link(a.attribution_url, "https://open-meteo.com/"))}" target="_blank" rel="noopener">${esc(tr(l, "data_by"))}</a>
        · <a href="https://www.ecmwf.int/en/forecasts/datasets/open-data" target="_blank" rel="noopener">${esc(tr(l, "ecmwf"))}</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">${esc(tr(l, "licence"))}</a>
        · ${esc(tr(l, "derived"))}</span></div>`;
      return `${tabs}${main}${strip}${credit}`;
    }

    _fanChart(s, view, days, l) {
      if (!s || !Array.isArray(s.p50)) return msg("", "mdi:information-outline", tr(l, "no_data"));
      const W = 600, H = 230, L = 40, R = 8, T = 10, B = 26;
      const stepMs = s.step_h * 3600000;
      const lastDay = days.length ? days[days.length - 1].date : null;
      let end = s.p50.length;
      if (lastDay) {
        const [y, m, d] = lastDay.split("-").map(Number);
        const limit = new Date(y, m - 1, d + 1).getTime();
        end = Math.min(end, Math.max(1, Math.ceil((limit - s.start * 1000) / stepMs)));
      }
      const idx = [];
      for (let i = 0; i < end; i++) if (s.p50[i] !== null && s.p05[i] !== null) idx.push(i);
      if (idx.length < 2) return msg("", "mdi:information-outline", tr(l, "no_data"));
      const t0 = s.start * 1000, t1 = t0 + (end - 1) * stepMs;
      let lo = Infinity, hi = -Infinity;
      for (const i of idx) { lo = Math.min(lo, s.p05[i]); hi = Math.max(hi, s.p95[i]); }
      if (view !== "temperature") lo = 0;
      if (hi - lo < 2) hi = lo + 2;
      const step = niceStep(hi - lo, 5);
      lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
      const x = (t) => L + ((t - t0) / Math.max(t1 - t0, 1)) * (W - L - R);
      const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
      const pt = (i, key) => `${x(t0 + i * stepMs).toFixed(1)},${y(s[key][i]).toFixed(1)}`;
      const band = (a, b) => idx.map((i) => pt(i, a)).join(" ") + " " + idx.slice().reverse().map((i) => pt(i, b)).join(" ");
      const color = COLORS[view];
      let grid = "";
      for (let v = lo; v <= hi + 1e-9; v += step) {
        grid += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="tc-grid"/><text x="${L - 4}" y="${y(v) + 4}" class="ylab">${+v.toFixed(1)}</text>`;
      }
      if (view === "temperature" && lo < 0 && hi > 0) grid += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" class="tc-mark"/>`;
      // day boundaries (local midnight) with date labels
      const first = new Date(t0); first.setHours(24, 0, 0, 0);
      const n = Math.round((t1 - first.getTime()) / 86400000) + 1;
      const every = n > 10 ? 2 : 1;
      for (let k = 0; k < n; k++) {
        const d = new Date(first); d.setDate(first.getDate() + k);
        const tx = x(d.getTime());
        if (tx > W - R) break;
        grid += `<line x1="${tx}" x2="${tx}" y1="${T}" y2="${H - B}" class="vgrid"/>`;
        if (k % every === 0) {
          const mid = Math.min(x(d.getTime() + 43200000), W - R - 14);
          grid += `<text x="${mid}" y="${H - 8}" class="xlab">${esc(d.toLocaleDateString(l, { day: "numeric", month: "short" }))}</text>`;
        }
      }
      this._chart = { s, idx, x, y, t0, stepMs, W, H, T, B, view, l };
      return `<div class="tc-chart">
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(tr(l, view))}: ${esc(tr(l, "median"))}, ${esc(tr(l, "band50"))}, ${esc(tr(l, "band90"))}">
          ${grid}
          <polygon points="${band("p05", "p95")}" style="fill:${color}" opacity="0.18"/>
          <polygon points="${band("p25", "p75")}" style="fill:${color}" opacity="0.35"/>
          <polyline points="${idx.map((i) => pt(i, "p50")).join(" ")}" class="tc-line" style="stroke:${color}"/>
          <g class="hover"></g>
          <text x="${L + 4}" y="${T + 12}" class="unit">${UNITS[view]}</text>
        </svg>
        <div class="tc-tip tip" hidden></div>
      </div>
      <div class="tc-legend"><span><i class="line" style="border-color:${color}"></i>${esc(tr(l, "median"))}</span>
          <span><i style="background:color-mix(in srgb, ${color} 35%, transparent)"></i>${esc(tr(l, "band50"))}</span>
          <span><i style="background:color-mix(in srgb, ${color} 18%, transparent)"></i>${esc(tr(l, "band90"))}</span>
      </div>`;
    }

    _strip(days, l) {
      return `<div class="strip" style="--epc-strip-n:${days.length}">${days.map((d) => `
        <div class="sday">
          <div class="wd" title="${esc(this._fmtDay(d.date, { weekday: "long" }))}"><span class="long">${esc(this._fmtDay(d.date, { weekday: "long" }))}</span><span class="short" aria-hidden="true">${esc(this._fmtDay(d.date, { weekday: "short" }))}</span></div>
          <ha-icon icon="${ICON(d.weather_code)}"></ha-icon>
          <div class="tt"><b>${round(d.tmax)}°</b> <span>${round(d.tmin)}°</span></div>
          <div class="rc" title="${esc(tr(l, "rain_chance"))}">${num(d.rain_chance)}%</div>
        </div>`).join("")}</div>`;
    }

    _table(days, l, a) {
      const c = (v) => `<td class="${v >= 50 ? "hi" : v >= 20 ? "mid" : ""}">${num(v)}%</td>`;
      const rows = days.map((d) => `<tr>
        <th scope="row">${esc(this._fmtDay(d.date, { weekday: "long", day: "numeric", month: "short" }))}</th>
        <td><ha-icon icon="${ICON(d.weather_code)}"></ha-icon></td>
        <td title="10–90 %: ${num(d.tmax_p10)}–${num(d.tmax_p90)}°">${num(d.tmax)}°</td>
        <td>${num(d.tmin)}°</td>
        <td>${num(d.precip)} mm</td>${c(d.rain_chance)}${c(d.frost_chance)}${c(d.snow_chance)}${c(d.storm_chance)}${c(d.thunder_chance)}${c(d.slippery_chance)}
        <td>${num(d.sun)} ${esc(tr(l, "h"))}</td>
        ${a.dunkelflaute ? c(d.df_chance ?? 0) : ""}
      </tr>`).join("");
      const head = ["day", "", "max", "min", "rain", "rain_chance", "frost", "snow", "storm", "thunder", "slippery", "sun"]
        .map((k) => `<th scope="col">${k ? esc(tr(l, k)) : ""}</th>`).join("") + (a.dunkelflaute ? `<th scope="col">${esc(tr(l, "dunkelflaute"))}</th>` : "");
      return `<div class="table"><table><thead><tr>${head}</tr></thead><tbody>${rows}</tbody></table></div>`;
    }

    _dunkelflaute(days, l, a) {
      if (!a.dunkelflaute) return msg("", "mdi:information-outline", tr(l, "df_off"));
      const W = 600, H = 200, L = 40, R = 8, T = 10, B = 26;
      const bw = (W - L - R) / Math.max(days.length, 1);
      const y = (v) => T + (1 - v / 100) * (H - T - B);
      const thr = Number(a.dunkelflaute_threshold) || 50;
      let g = "";
      for (const v of [0, 25, 50, 75, 100]) g += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="tc-grid"/><text x="${L - 4}" y="${y(v) + 4}" class="ylab">${v}%</text>`;
      days.forEach((d, i) => {
        const v = isNum(d.df_chance) ? Number(d.df_chance) : 0;
        const x0 = L + i * bw + bw * 0.15;
        g += `<rect x="${x0}" y="${y(v)}" width="${bw * 0.7}" height="${y(0) - y(v)}" rx="2" style="fill:${COLORS.dunkelflaute}" opacity="${v >= thr ? 1 : 0.45}"><title>${esc(this._fmtDay(d.date, { weekday: "long" }))}: ${v}%</title></rect>`;
        g += `<text x="${L + i * bw + bw / 2}" y="${H - 8}" class="xlab">${esc(this._fmtDay(d.date, { day: "numeric", month: "short" }))}</text>`;
      });
      g += `<line x1="${L}" x2="${W - R}" y1="${y(thr)}" y2="${y(thr)}" class="thr"/><text x="${W - R - 2}" y="${y(thr) - 4}" class="thrlab">${esc(tr(l, "threshold"))} ${thr}%</text>`;
      return `<div class="tc-chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(tr(l, "dunkelflaute"))}">${g}</svg></div>
        <div class="note">${esc(tr(l, "df_note"))}</div>`;
    }

    connectedCallback() {
      const strip = this.shadowRoot && this.shadowRoot.querySelector(".strip");
      if (strip && this._ro) this._ro.observe(strip);
    }

    disconnectedCallback() {
      if (this._ro) this._ro.disconnect();
    }

    // Day strip: full weekday name, else a smaller font, else the short name; never a cut-off name.
    _fitStrip(strip) {
      const cut = () => [...strip.querySelectorAll(".wd")].some((w) => w.scrollWidth > w.clientWidth + 0.5);
      strip.classList.remove("small", "short");
      if (!strip.clientWidth || !cut()) return;
      strip.classList.add("small");
      if (!cut()) return;
      strip.classList.remove("small");
      strip.classList.add("short");
    }

    _wire(st, l) {
      const root = this.shadowRoot;
      if (this._ro) this._ro.disconnect();
      const strip = root.querySelector(".strip");
      if (strip) {
        if (!this._ro && typeof ResizeObserver !== "undefined") this._ro = new ResizeObserver((es) => es.forEach((e) => this._fitStrip(e.target)));
        if (this._ro) this._ro.observe(strip);
        this._fitStrip(strip);
      }
      root.querySelectorAll(".tabs .tc-btn").forEach((b) =>
        b.addEventListener("click", () => {
          this._view = b.dataset.view;
          this._render();
        })
      );
      const svg = root.querySelector(".tc-chart svg");
      const c = this._chart;
      if (!svg || !c || this._view === "days" || this._view === "dunkelflaute") return;
      const tip = root.querySelector(".tip");
      const layer = svg.querySelector(".hover");
      const move = (ev) => {
        const r = svg.getBoundingClientRect();
        const px = ((ev.clientX - r.left) / r.width) * c.W;
        let best = c.idx[0], bd = Infinity;
        for (const i of c.idx) {
          const d = Math.abs(c.x(c.t0 + i * c.stepMs) - px);
          if (d < bd) { bd = d; best = i; }
        }
        const t = new Date(c.t0 + best * c.stepMs);
        const xx = c.x(t.getTime());
        layer.innerHTML = `<line x1="${xx}" x2="${xx}" y1="${c.T}" y2="${c.H - c.B}" class="tc-cursor"/><circle cx="${xx}" cy="${c.y(c.s.p50[best])}" r="4" style="fill:${COLORS[c.view]}" class="dot"/>`;
        const u = UNITS[c.view];
        tip.hidden = false;
        tip.textContent = `${t.toLocaleString(l, { weekday: "long", hour: "2-digit", minute: "2-digit" })}: ${c.s.p50[best]} ${u} (${c.s.p05[best]}–${c.s.p95[best]})`;
      };
      svg.addEventListener("pointermove", move);
      svg.addEventListener("pointerleave", () => { layer.innerHTML = ""; tip.hidden = true; });
    }
  }

  EnsemblePlumeCard.styles = `
    :host { display: block; --tc-accent: var(--ensemble-plume-accent-color, light-dark(#7A5C80, #C2A7C7)); }
    /* tc-style 1: shared card style, see STYLE.md (keep identical in every card) */
    ha-card { box-sizing: border-box; height: 100%; overflow: hidden; padding: var(--ha-space-4, 16px); display: flex; flex-direction: column; gap: var(--ha-space-3, 12px); }
    .tc-head { display: flex; align-items: center; gap: var(--ha-space-3, 12px); min-width: 0; flex-wrap: wrap; }
    .tc-icon { flex: none; width: 36px; height: 36px; border-radius: var(--ha-border-radius-pill, 9999px); display: inline-flex; align-items: center; justify-content: center; color: var(--tc-accent); background: color-mix(in srgb, var(--tc-accent) 20%, transparent); --mdc-icon-size: 24px; }
    .tc-titles { flex: 1 1 160px; min-width: 0; display: flex; flex-direction: column; }
    .tc-title { font-size: var(--ha-font-size-l, 16px); font-weight: var(--ha-font-weight-medium, 500); line-height: var(--ha-line-height-condensed, 1.2); color: var(--primary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .tc-sub { font-size: var(--ha-font-size-s, 12px); line-height: var(--ha-line-height-condensed, 1.2); color: var(--secondary-text-color); margin-top: 2px; overflow-wrap: anywhere; }
    .tc-aside { display: flex; align-items: center; gap: var(--ha-space-2, 8px); flex-wrap: wrap; margin-left: auto; }
    .tc-msg { display: flex; align-items: center; gap: var(--ha-space-2, 8px); padding: var(--ha-space-2, 8px) 0; font-size: var(--ha-font-size-m, 14px); line-height: var(--ha-line-height-normal, 1.6); color: var(--secondary-text-color); }
    .tc-msg > ha-icon { flex: none; --mdc-icon-size: 24px; color: var(--secondary-text-color); }
    .tc-msg.warning > ha-icon { color: var(--warning-color, #ffa600); }
    .tc-msg.error > ha-icon { color: var(--error-color, #db4437); }
    .tc-msg > ha-spinner { flex: none; --ha-spinner-indicator-color: var(--tc-accent); }
    .tc-btns { display: flex; flex-wrap: wrap; gap: 6px; }
    .tc-btn { display: inline-flex; align-items: center; justify-content: center; gap: 4px; height: 32px; min-width: 32px; box-sizing: border-box; padding: 0 12px; border-radius: var(--ha-border-radius-pill, 9999px); border: 1px solid var(--divider-color); background: none; color: var(--primary-text-color); font: inherit; font-size: var(--ha-font-size-s, 12px); cursor: pointer; }
    .tc-btn[aria-pressed="true"], .tc-btn[aria-selected="true"] { background: color-mix(in srgb, var(--tc-accent) 20%, transparent); border-color: color-mix(in srgb, var(--tc-accent) 60%, transparent); }
    .tc-btn > ha-icon { --mdc-icon-size: 18px; pointer-events: none; }
    :is(button, a, input, [tabindex]):focus-visible { outline: 2px solid var(--tc-accent); outline-offset: 2px; }
    .tc-chart { position: relative; }
    .tc-chart svg { display: block; width: 100%; height: auto; overflow: visible; }
    .tc-chart svg text { font-family: inherit; font-size: 11px; fill: var(--secondary-text-color); }
    .tc-grid { stroke: var(--divider-color); stroke-width: 1; }
    .tc-mark { stroke: var(--secondary-text-color); stroke-width: 1; stroke-dasharray: 4 3; }
    .tc-line { fill: none; stroke: var(--tc-accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
    .tc-line.forecast { stroke-dasharray: 6 4; }
    .tc-cursor { stroke: var(--secondary-text-color); stroke-width: 1; }
    .tc-tip { font-size: var(--ha-font-size-s, 12px); padding: 4px 8px; border-radius: var(--ha-border-radius-md, 8px); background: var(--card-background-color, #fff); color: var(--primary-text-color); border: 1px solid var(--divider-color); white-space: nowrap; pointer-events: none; }
    .tc-legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
    .tc-legend i { display: inline-block; width: 16px; height: 8px; border-radius: 2px; margin-right: 6px; vertical-align: middle; background: var(--tc-accent); }
    .tc-legend i.line { height: 0; border-radius: 0; background: none; border-top: 2px solid var(--tc-accent); }
    .tc-legend i.dash { border-top-style: dashed; }
    .tc-foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px var(--ha-space-2, 8px); font-size: var(--ha-font-size-xs, 10px); line-height: 1.4; color: var(--secondary-text-color); }
    .tc-foot a, .tc-foot button { color: inherit; font: inherit; text-decoration: underline; text-decoration-color: color-mix(in srgb, currentColor 50%, transparent); background: none; border: 0; padding: 0; cursor: pointer; }
    /* tc-style 1 end */
    .vgrid { stroke: var(--divider-color); stroke-width: 1; stroke-dasharray: 2 4; }
    .thr { stroke: var(--error-color, #db4437); stroke-width: 1.2; stroke-dasharray: 5 3; }
    .tc-chart svg text.thrlab { fill: var(--error-color, #db4437); text-anchor: end; }
    .ylab { text-anchor: end; }
    .xlab { text-anchor: middle; }
    .tc-chart svg { touch-action: pan-y; }
    .dot { stroke: var(--card-background-color, #fff); stroke-width: 2; }
    .tip { position: absolute; top: 0; right: 0; }
    .tc-legend { margin-top: calc(-1 * var(--ha-space-2, 8px)); }
    .strip { display: grid; grid-template-columns: repeat(var(--epc-strip-n, 7), minmax(0, 1fr)); gap: 2px; text-align: center; }
    .sday { font-size: var(--ha-font-size-s, 12px); }
    .sday .wd { color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    /* full weekday names when they fit; else a smaller font, and on a narrow card (phone) the short form ("wo", "Do.",
       "mer.") instead of a cut-off name. _fitStrip() picks the step by measuring, so it works for every language. */
    .sday .wd .short { display: none; }
    .strip.small .sday .wd { font-size: var(--ha-font-size-xs, 10px); }
    .strip.short .sday .wd .long { display: none; }
    .strip.short .sday .wd .short { display: inline; }
    .sday ha-icon { --mdc-icon-size: 22px; color: var(--state-icon-color, var(--primary-text-color)); }
    .sday .tt { font-variant-numeric: tabular-nums; }
    .sday .tt span { color: var(--secondary-text-color); }
    .sday .rc { color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
    .table { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: var(--ha-font-size-s, 12px); font-variant-numeric: tabular-nums; }
    th, td { padding: 3px 4px; text-align: right; white-space: nowrap; border-bottom: 1px solid var(--divider-color); }
    th[scope="row"] { text-align: left; font-weight: var(--ha-font-weight-medium, 500); }
    thead th { color: var(--secondary-text-color); font-weight: var(--ha-font-weight-medium, 500); }
    td ha-icon { --mdc-icon-size: 18px; }
    /* mixed with the text colour, so the numbers keep at least 4.5:1 contrast on the card in light and dark mode */
    td.mid { color: color-mix(in srgb, var(--warning-color, #ffa600) 50%, var(--primary-text-color)); }
    td.hi { color: color-mix(in srgb, var(--error-color, #db4437) 70%, var(--primary-text-color)); font-weight: var(--ha-font-weight-medium, 500); }
    .note { font-size: var(--ha-font-size-s, 12px); color: var(--secondary-text-color); }
  `;

  customElements.define(TAG, EnsemblePlumeCard);
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === TAG)) {
    const l = ((navigator.language || "en").split("-")[0]);
    window.customCards.push({
      type: TAG,
      name: tr(I18N[l] ? l : "en", "name"),
      description: tr(I18N[l] ? l : "en", "description"),
      preview: true,
      documentationURL: "https://github.com/the-cyberspace/ha-ensemble-plume#the-card",
    });
  }
  console.info(`%c ENSEMBLE-PLUME-CARD %c ${EPC_VERSION} `, "color:#fff;background:#7A5C80;font-weight:700", "color:#7A5C80;background:#fff");
})();
