# Changelog

## 0.3.1 (2026-12-28)

**Security fix for the dashboard card.** Updating is recommended if you use the card with a sensor from another source.

- The card no longer puts attribute values of the sensor into the page as they are. Chances, temperatures,
  precipitation and sunshine are converted to numbers first (day strip, table and Dunkelflaute view); a missing or
  invalid value shows as "–". Before, markup in the attributes of a third-party sensor could run script in the
  dashboard.
- The source link only accepts `http(s)` addresses, otherwise it falls back to Open-Meteo.

## 0.3.0 (2026-12-21)

**The dashboard card is part of the integration again.** One install gives you the integration and the card.

- The integration ships the card (`custom_components/ensemble_plume/www/ensemble-plume-card.js`), serves it from its
  own path `/ensemble_plume/ensemble-plume-card.js` and adds it as a dashboard resource when an entry is set up. The
  resource is found again by its path: reloads, more locations and updates never add a second one, an update only
  changes the `?v=` query. It is removed with the last entry (unload, disable or delete). In YAML mode of the
  dashboards, add the resource yourself (see the README).
- The card is the latest version of the separate card (0.3.1 plus the contrast fix of the table cells: the 20–49 %
  and 50 %+ cells are mixed with the text colour for at least 4.5:1 contrast). It carries the version of the
  integration.
- If you installed the separate Ensemble plume card (0.2.x), you can remove it in the Marketplace. Until then
  nothing breaks: the card only defines itself once (`customElements.get`), whichever copy loads first.
- Removed: the repair "Install the Ensemble plume card separately" (an existing one is deleted at startup) and the
  migration step that created it. Entries keep their version; data and options do not change.
- `after_dependencies` on `http` and `lovelace`, so the card is served and registered after both are set up.
- Tests for the static path, the resource (one per install, updated, removed with the last entry, YAML mode, no
  dashboards) and the card translations. `scripts/check_release.py` checks the card version, credits and guard again.

## 0.2.2 (2026-12-18)

- Documentation only (the integration itself only gets the new version number): the README follows the same layout
  as the other projects of the-cyberspace (two rows of badges, one example dashboard, a short "See it in action"
  gallery). This release makes the new README visible in the Marketplace.

## 0.2.1 (2026-12-14)

- The service device now shows the integration version as its software version (*Firmware* / *Software* on the
  device page), read from the manifest when the entry is set up. Manufacturer (Open-Meteo) and model (ECMWF IFS
  ensemble, 51 members) are unchanged.
- Test for the software version and the model of the device.

## 0.2.0 (2026-12-14)

**The card moved to [the-cyberspace/ensemble-plume-card](https://github.com/the-cyberspace/ensemble-plume-card).**

- The integration no longer bundles, serves or loads the dashboard card. A Marketplace repository has one category,
  so the card is now its own **Dashboard** repository. Install it from the Marketplace (or manually) if you use cards
  of type `custom:ensemble-plume-card`; your dashboards keep working unchanged.
- Existing installations get a repair message once after the update ("Install the Ensemble plume card
  separately"), with a link to the card. Config entries move from version 1.1 to 1.2 for this; data and options do
  not change. New installations get no message.
- Removed: `frontend.py`, the static path `/ensemble_plume/ensemble-plume-card.js` and the extra JavaScript URL
  (nothing was stored, so there is nothing left to clean up), and `after_dependencies` on `frontend` and `http`.
- The live demo of the card moved to <https://the-cyberspace.github.io/ensemble-plume-card/>; the old demo address
  forwards there.
- README: status and statistics badges, the main screenshot and a link to the live demo at the top.
- Entities, attributes and the "Plume updated" sensor that the card reads are unchanged.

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
