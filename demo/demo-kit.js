// Demo kit: runs a Home Assistant dashboard card on a plain web page, with sample data.
//
// - fetch shim: answers requests to other sites from recorded files (data/manifest.json) and blocks everything else,
//   so the demo never calls an external API;
// - minimal <ha-card> and <ha-icon> elements (icons come from mdi.js, generated at build time from @mdi/js);
// - Home Assistant default light and dark theme colours;
// - a simple editor generated from the card's own getConfigForm() schema, with the YAML of the current card.
//
// The same file is used by the demos of the-cyberspace cards. No dependencies.
(() => {
  "use strict";
  const kit = (window.demoKit = {});

  // ---------- fetch shim ----------
  const realFetch = window.fetch.bind(window);
  let manifest = null;
  kit.blocked = [];
  kit.installFetchShim = (manifestUrl) => {
    const ready = manifestUrl
      ? realFetch(manifestUrl).then((r) => (r.ok ? r.json() : {})).then((m) => { manifest = m; })
      : Promise.resolve().then(() => { manifest = {}; });
    window.fetch = async (input, init) => {
      const url = new URL(typeof input === "string" ? input : input.url, location.href);
      if (url.origin === location.origin) return realFetch(input, init);
      await ready;
      const hit = manifest[url.href];
      if (!hit) {
        kit.blocked.push(url.href);
        console.info("[demo] not available in the demo (sample data only):", url.href);
        return new Response("Not available in the demo: it only has sample data.", { status: 404, statusText: "Demo" });
      }
      const r = await realFetch(new URL(hit.file, new URL(manifestUrl, location.href)));   // files sit next to the manifest
      return new Response(await r.blob(), { status: 200, headers: { "Content-Type": hit.type } });
    };
  };

  // ---------- <ha-card> and <ha-icon> ----------
  const ICONS = window.demoIcons || {};
  if (!customElements.get("ha-card")) {
    customElements.define("ha-card", class extends HTMLElement {
      constructor() {
        super();
        this.attachShadow({ mode: "open" }).innerHTML = `<style>
          :host { display: block; position: relative; box-sizing: border-box; color: var(--primary-text-color);
            background: var(--ha-card-background, var(--card-background-color)); border-radius: var(--ha-card-border-radius, 12px);
            border: 1px solid var(--ha-card-border-color, var(--divider-color)); box-shadow: var(--ha-card-box-shadow, none); }
          ::slotted(.card-header) { display: block; margin: 0; padding: 12px 16px 16px; font-size: 24px; font-weight: 400;
            line-height: 48px; letter-spacing: -0.012em; color: var(--ha-card-header-color, var(--primary-text-color)); }
        </style><slot></slot>`;
      }
    });
  }
  if (!customElements.get("ha-icon")) {
    customElements.define("ha-icon", class extends HTMLElement {
      static get observedAttributes() { return ["icon"]; }
      set icon(v) { this.setAttribute("icon", v); }
      get icon() { return this.getAttribute("icon"); }
      connectedCallback() { this._draw(); }
      attributeChangedCallback() { this._draw(); }
      _draw() {
        const d = ICONS[String(this.getAttribute("icon") || "").replace(/^mdi:/, "")] || "";
        this.style.display = "inline-flex";
        this.style.verticalAlign = "middle";
        const s = "var(--mdc-icon-size, 24px)";
        this.innerHTML = d ? `<svg viewBox="0 0 24 24" style="width:${s};height:${s};fill:currentColor" aria-hidden="true"><path d="${d}"></path></svg>` : "";
      }
    });
  }

  // ---------- theme ----------
  const THEMES = {
    light: { "--primary-color": "#03a9f4", "--accent-color": "#ff9800", "--primary-text-color": "#212121", "--secondary-text-color": "#727272",
      "--disabled-text-color": "#bdbdbd", "--text-primary-color": "#ffffff", "--primary-background-color": "#fafafa",
      "--secondary-background-color": "#e5e5e5", "--card-background-color": "#ffffff", "--divider-color": "rgba(0, 0, 0, 0.12)",
      "--error-color": "#db4437", "--warning-color": "#ffa600", "--success-color": "#43a047", "--info-color": "#039be5",
      "--state-icon-color": "#44739e", "--rgb-primary-text-color": "33, 33, 33" },
    dark: { "--primary-color": "#03a9f4", "--accent-color": "#ff9800", "--primary-text-color": "#e1e1e1", "--secondary-text-color": "#9b9b9b",
      "--disabled-text-color": "#6f6f6f", "--text-primary-color": "#ffffff", "--primary-background-color": "#111111",
      "--secondary-background-color": "#282828", "--card-background-color": "#1c1c1c", "--divider-color": "rgba(225, 225, 225, 0.12)",
      "--error-color": "#db4437", "--warning-color": "#ffa600", "--success-color": "#43a047", "--info-color": "#039be5",
      "--state-icon-color": "#44739e", "--rgb-primary-text-color": "225, 225, 225" },
  };
  kit.applyTheme = (dark) => {
    const t = THEMES[dark ? "dark" : "light"];
    for (const [k, v] of Object.entries(t)) document.documentElement.style.setProperty(k, v);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.documentElement.style.colorScheme = dark ? "dark" : "light";
  };

  // ---------- tiny YAML writer (for showing the card configuration) ----------
  const yamlScalar = (v) => {
    if (typeof v === "number" || typeof v === "boolean") return String(v);
    if (v === null) return "null";
    const s = String(v);
    return /^[A-Za-z_][\w .:/-]*$/.test(s) && !/^(true|false|null|yes|no|on|off)$/i.test(s) && !/:\s|\s$/.test(s) ? s : JSON.stringify(s);
  };
  kit.toYaml = (o, ind = "") => Object.entries(o).filter(([, v]) => v !== undefined).map(([k, v]) => {
    if (v && typeof v === "object" && !Array.isArray(v)) return `${ind}${k}:\n${kit.toYaml(v, ind + "  ")}`;
    if (Array.isArray(v)) return `${ind}${k}:\n${v.map((x) => (x && typeof x === "object" ? `${ind}  - ${kit.toYaml(x, ind + "    ").trimStart()}` : `${ind}  - ${yamlScalar(x)}`)).join("\n")}`;
    return `${ind}${k}: ${yamlScalar(v)}`;
  }).join("\n");

  // ---------- simple editor from getConfigForm() ----------
  // opts: { hass, locked: {name: reason}, onChange(config) }
  kit.editor = (host, cardClass, config, opts) => {
    const form = cardClass.getConfigForm ? cardClass.getConfigForm(opts.hass) : null;
    host.innerHTML = "";
    if (!form) { host.textContent = "This card has no form editor."; return; }
    let cfg = JSON.parse(JSON.stringify(config));
    const label = (s) => (form.computeLabel && form.computeLabel(s, opts.hass)) || s.title || s.name;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    const prune = (o) => { for (const k of Object.keys(o)) if (o[k] && typeof o[k] === "object" && !Array.isArray(o[k])) { prune(o[k]); if (!Object.keys(o[k]).length) delete o[k]; } return o; };
    const changed = () => opts.onChange(prune(JSON.parse(JSON.stringify(cfg))));
    const entities = (sel) => {
      const f = Object.assign({}, sel, sel.filter || {});
      return Object.keys(opts.hass.states).filter((id) => {
        const a = opts.hass.states[id].attributes || {};
        if (f.domain && !(Array.isArray(f.domain) ? f.domain : [f.domain]).includes(id.split(".")[0])) return false;
        if (f.device_class && a.device_class !== f.device_class) return false;
        return true;
      });
    };
    const field = (s, target, path) => {
      const wrap = document.createElement("div");
      wrap.className = "dk-field";
      const id = "dk-" + path.concat(s.name).join("-");
      const lock = opts.locked && opts.locked[s.name];
      const sel = s.selector || {};
      const val = target[s.name];
      const set = (v) => {
        if (v === "" || v === undefined || (typeof v === "number" && Number.isNaN(v))) delete target[s.name]; else target[s.name] = v;
        changed();
      };
      let input;
      if (sel.boolean) {
        wrap.classList.add("dk-check");
        input = Object.assign(document.createElement("input"), { type: "checkbox", id, checked: val !== undefined ? !!val : s.default !== undefined ? !!s.default : true });
        input.addEventListener("change", () => set(input.checked));
        wrap.append(input, Object.assign(document.createElement("label"), { htmlFor: id, textContent: label(s) }));
      } else {
        wrap.append(Object.assign(document.createElement("label"), { htmlFor: id, textContent: label(s) + (s.required ? " *" : "") }));
        if (sel.select || sel.entity) {
          input = document.createElement("select");
          const options = sel.select ? sel.select.options.map((o) => (typeof o === "object" ? o : { value: o, label: o })) : entities(sel.entity).map((e) => ({ value: e, label: `${opts.hass.states[e].attributes.friendly_name || e} (${e})` }));
          input.innerHTML = ((s.required && val !== undefined) || options.some((o) => o.value === "") ? "" : `<option value="">–</option>`) + options.map((o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join("");
          input.value = val ?? "";
          input.addEventListener("change", () => set(input.value));
        } else if (sel.number) {
          const n = sel.number;
          input = Object.assign(document.createElement("input"), { type: n.mode === "slider" ? "range" : "number" });
          if (n.min !== undefined) input.min = n.min;
          if (n.max !== undefined) input.max = n.max;
          input.step = n.step || 1;
          input.value = val ?? s.default ?? "";
          const out = document.createElement("output");
          const show = () => { out.textContent = input.value === "" ? "" : `${input.value}${n.unit_of_measurement ? " " + n.unit_of_measurement : ""}`; };
          input.addEventListener("change", () => { show(); set(input.value === "" ? undefined : Number(input.value)); });
          input.addEventListener("input", show);
          if (n.mode === "slider") { show(); wrap.append(input, out); input.id = id; return finish(); }
        } else {
          input = Object.assign(document.createElement("input"), { type: "text", value: val ?? "" });
          input.addEventListener("change", () => set(input.value));
        }
        input.id = id;
        wrap.append(input);
      }
      return finish();
      function finish() {
        if (lock) {
          input.disabled = true;
          wrap.title = lock;
          wrap.append(Object.assign(document.createElement("small"), { textContent: lock }));
        }
        return wrap;
      }
    };
    const build = (schema, target, parent, path) => {
      for (const s of schema) {
        if (s.type === "grid") {
          const g = document.createElement("div");
          g.className = "dk-grid";
          build(s.schema, target, g, path);
          parent.append(g);
        } else if (s.type === "expandable") {
          const d = document.createElement("details");
          d.innerHTML = `<summary>${esc(label(s) || s.name)}</summary>`;
          let t = target;
          if (s.name && !s.flatten) t = target[s.name] = target[s.name] || {};
          build(s.schema, t, d, path.concat(s.name || []));
          parent.append(d);
        } else {
          parent.append(field(s, target, path));
        }
      }
    };
    build(form.schema, cfg, host, []);
  };
})();
