# Changelog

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
