# Changelog

## Unreleased

- Live demo of the card on GitHub Pages (`demo/`, `scripts/build_demo.py`, workflow `Live demo`): the real card with
  synthetic sample data that goes through the same statistics code as the integration, light and dark mode and a
  simple editor. The demo makes no requests to Open-Meteo. No changes to the integration or the card.
- README: status and statistics badges, the main screenshot and a link to the live demo at the top.

## 0.1.3 (2026-12-13)

- New icon in a light and a dark variant (`brand/icon.png`, `icon@2x.png`, `dark_icon.png`, `dark_icon@2x.png`),
  part of one calm icon family for all projects of the-cyberspace. SVG sources in `assets/`, rendered with
  `scripts/render_icons.py`.
- README: the icon at the top (light or dark, following the colour scheme of the reader), My Home Assistant badges
  to open the repository in the Marketplace and to start the setup, and a new screenshot of the integration page.
- The separate logo files are gone: the logo now falls back to the icon, as the brand guidelines allow for a
  square logo. `scripts/make_brand.py` is replaced by the SVG sources.
- No functional changes.

## 0.1.2 (2026-12-13)

- Manifest: `categories` set (`weather_alerts.forecasts`, `energy`), so the Marketplace and the integrations page can
  group the integration. No functional changes.

## 0.1.1 (2026-12-13)

- Translations: French added; German reviewed (now informal "du", as in Home Assistant, and "Ensemble-Vorhersage"
  instead of "Fahne"); English and Dutch polished. The integration and the card now ship in English, Dutch, German
  and French.
- Card: error messages for an invalid configuration are translated; French in the language picker.
- Tests: a translation check makes sure every language has the same keys and placeholders as English, for the
  integration and the card.
- README: supported languages, how to contribute a translation, and a short Dutch section.

## 0.1.0 (2026-12-13)

First version.

- Integration with config flow (location, rounding to 0.1° by default), options (forecast days, Dunkelflaute
  option, price entity, API key, own server), reconfigure and re-authentication flows.
- ECMWF IFS ensemble (51 members) via the Open-Meteo Ensemble API, every 3 hours, one request per location.
- Sensors for tomorrow (temperature, precipitation, sunshine, chances), "confident until", first frost day.
- Dunkelflaute option (heuristic): chances, advice and a binary sensor with an optional price entity.
- Diagnostics, repair issue on HTTP 429, translations en/nl/de, icons, brand images.
- Bundled card `custom:ensemble-plume-card` (SVG fan charts, day strip, table, Dunkelflaute view, visual editor),
  loaded automatically.
