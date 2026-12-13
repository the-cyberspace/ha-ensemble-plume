# Changelog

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
