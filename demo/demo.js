// Live demo of the Ensemble plume card with sample data (see index.html). Uses demo-kit.js and data.js.
(() => {
  "use strict";
  const kit = window.demoKit;
  const q = new URLSearchParams(location.search);
  kit.installFetchShim(null);   // the card makes no requests; block any just in case

  let dark = q.get("theme") === "dark" || (q.get("theme") !== "light" && matchMedia("(prefers-color-scheme: dark)").matches);
  let lang = ["en", "nl", "de", "fr"].includes(q.get("lang")) ? q.get("lang") : "en";
  const states = window.demoStates;
  const makeHass = () => ({ config: { latitude: 52.09, longitude: 5.12, time_zone: "Europe/Amsterdam" }, states, language: lang,
    locale: { language: lang }, themes: { darkMode: dark }, user: { name: "Demo" } });
  let hass = makeHass();

  const E = "sensor.demo_plume_updated";
  const configs = [
    { type: "custom:ensemble-plume-card", entity: E, title: "Utrecht (sample data)", view: "temperature", days: 10 },
    { type: "custom:ensemble-plume-card", entity: E, title: "Utrecht (sample data)", view: "gusts", days: 10 },
    { type: "custom:ensemble-plume-card", entity: E, title: "Utrecht (sample data)", view: "days", days: 15, show_tabs: false },
  ];
  const cards = [];
  const applyTheme = () => {
    kit.applyTheme(dark);
    document.getElementById("dark").checked = dark;
    document.querySelector(".dk-logo").src = dark ? "icon-dark.png" : "icon-light.png";
  };
  const push = () => { hass = makeHass(); for (const c of cards) c.hass = hass; };

  const showEditor = (i) => {
    const { type, ...rest } = configs[i];
    kit.editor(document.getElementById("form"), customElements.get("ensemble-plume-card"), rest, {
      hass,
      onChange: (c) => {
        configs[i] = { type, ...c };
        try { cards[i].setConfig(configs[i]); cards[i].hass = hass; } catch (e) { console.warn(e); }
        document.getElementById("yaml").textContent = kit.toYaml(configs[i]);
        document.getElementById("pick").options[i].text = `${i + 1}. view: ${configs[i].view}`;
      },
    });
    document.getElementById("yaml").textContent = kit.toYaml(configs[i]);
  };

  const start = () => {
    applyTheme();
    document.getElementById("lang").value = lang;
    const grid = document.getElementById("cards"), pick = document.getElementById("pick");
    configs.forEach((cfg, i) => {
      const el = document.createElement("ensemble-plume-card");
      el.setConfig(cfg);
      el.hass = hass;
      grid.appendChild(el);
      cards.push(el);
      pick.add(new Option(`${i + 1}. view: ${cfg.view}`, String(i)));
    });
    pick.addEventListener("change", () => showEditor(Number(pick.value)));
    showEditor(0);
    document.getElementById("dark").addEventListener("change", (e) => { dark = e.target.checked; applyTheme(); push(); });
    document.getElementById("lang").addEventListener("change", (e) => { lang = e.target.value; push(); showEditor(Number(pick.value)); });
  };

  const s = document.createElement("script");
  s.src = "ensemble-plume-card.js";
  s.onload = start;
  document.head.appendChild(s);
})();
