# Compliance audit ha-ensemble-plume — 13 December 2026

> **Note (0.2.0, 14 December 2026):** the card moved to its own repository,
> [the-cyberspace/ensemble-plume-card](https://github.com/the-cyberspace/ensemble-plume-card). The card parts of this
> audit (attribution under every view, no network requests) now apply to that repository and are checked there by
> `scripts/build.py`.
>
> **Note (0.3.0, 20 December 2026):** the card is bundled with the integration again
> (`custom_components/ensemble_plume/www/`). The card parts of this audit apply to this repository again and are
> checked by `scripts/check_release.py` (data credits, no network requests) and `tests/test_translations.py`.

Licences, terms of use, data usage, code/IP, privacy, Home Assistant guidelines and Marketplace requirements.
Checked against version 0.1.0. All sources were consulted on **13 December 2026**. This is not legal advice, but a
check against the primary sources.

Legend: **OK** = compliant · **UNCERTAIN** = not confirmed in writing · **OPEN** = only possible once the repo is
public · **NOT OK** = not allowed as is.

## 0. Summary

| # | Topic | Verdict |
|---|---|---|
| 1 | Data licences and attribution | OK — Open-Meteo CC BY 4.0 (link next to the data in the card) and ECMWF statement (source, licence, disclaimer, "modified") |
| 2 | Open-Meteo terms of use | OK for non-commercial home use; commercial only with an API key or own server (both available as options) · UNCERTAIN: the exact "call weighting" of an ensemble request is not published |
| 3 | ECMWF terms | OK for attribution · UNCERTAIN: ECMWF mentions a "service agreement" for services; the service here is Open-Meteo, not this integration |
| 4 | Data usage and load | OK — 1 request per 3 hours per location, 70–106 kB; the card fetches nothing |
| 5 | Code licence and IP | OK — MIT, no third-party code, own SVG |
| 6 | Privacy (GDPR) | OK — only rounded coordinates (0.1°) to Open-Meteo; no personal data of the maker in repo, history or images |
| 7 | HA guidelines (integration + card) | OK — Bronze/Silver/Gold rules filled in in `quality_scale.yaml`, hassfest 0 errors, 42 tests 100 % coverage, sandbox test 0 console errors |
| 8 | Marketplace | OK locally · OPEN: hacs/action only runs once the repo is public; catalogue PR only after a green run + new release |

## 1. Data licences

The integration uses one endpoint: `https://ensemble-api.open-meteo.com/v1/ensemble` (or the customer server
`customer-ensemble-api.open-meteo.com` with an API key, or an own server). The card makes **no** network requests
(`scripts/check_release.py` fails on `fetch(`/`XMLHttpRequest` in the card; measured in the sandbox: 0 external
requests from the card).

| Source | Licence (primary source) | Requirement | Implementation |
|---|---|---|---|
| Open-Meteo Ensemble API | <https://open-meteo.com/en/licence>: "API data are offered under Attribution 4.0 International (CC BY 4.0)"; "You must include a link next to any location Open-Meteo data are displayed"; CC BY: credit, licence link, "indicate if changes were made" | link next to the data, licence, modifications | Card: "Weather data by Open-Meteo.com" (link `https://open-meteo.com/`) + "CC BY 4.0" (link) + "statistics computed by Ensemble plume" under every view. Entities: `attribution`. Modifications in THIRD_PARTY_NOTICES. **OK** |
| ECMWF IFS ensemble (open data) | <https://www.ecmwf.int/en/forecasts/datasets/open-data>: "governed by the Creative Commons CC-BY-4.0 licence and the ECMWF Terms of Use"; ENS (`stream=enfo`, control + perturbed) is covered. <https://apps.ecmwf.int/datasets/licences/general/>: for services "This service is based on data and products of the European Centre for Medium-Range Weather Forecasts (ECMWF)", source `www.ecmwf.int`, licence statement, disclaimer, indication of changes | full statement + disclaimer + "modified" | Card: link "based on data and products of ECMWF" to the open data page. README and THIRD_PARTY_NOTICES: full ECMWF statement, disclaimer verbatim, "The data was modified". **OK** |

Difference from the KNMI plume: that consists of ECMWF products under KNMI's own terms and may not be republished.
This integration only shows its own statistics on CC BY data, with attribution.

## 2. Open-Meteo terms of use

Source: <https://open-meteo.com/en/terms> (13 December 2026).

- "You may only use the free API services for non-commercial purposes." Listed as non-commercial: "Personal home
  automation purposes" and "Private or non-profit websites or apps that do not have subscriptions or advertising".
  The integration is free, without advertising or subscription. **OK**
- Limits: "Less than 10'000 API calls per day, 5'000 per hour and 600 per minute" and 300,000 per month;
  "Rate limits are applied by IP addresses and application". Each installation has its own IP.
- Heavy requests count as several calls (ensemble docs: an example request is "equivalent to 4.0 calls"). The
  exact formula is not published (**UNCERTAIN**). Even with a (generously estimated) weight of 50 per request, that
  is 8 × 50 = 400 calls per day per location, far below 10,000.
- Commercial use: API key (`apikey`, server with prefix `customer-`) or an own Open-Meteo server. Both are options
  in the integration; the README and the config flow mention the condition with a link. **OK**
- "We reserve the right to block applications and IP addresses that misuse our service": the integration sends its
  own `User-Agent` (`HomeAssistant-ensemble-plume (+repo-URL)`), so Open-Meteo can recognise it. On HTTP 429 a
  repair issue is raised and the next attempt only happens at the next interval (no retry storm). **OK**
- A real API key has not been tested (no subscription). Error handling (401/403 or 400 with "key" in the reason →
  reauthentication) has only been tested with mocked responses. **UNCERTAIN**, mentioned in README "Known
  limitations".

## 3. ECMWF

- Licence and attribution: see §1. **OK**
- The ECMWF licence page mentions a "service agreement" for services built on ECMWF data. Here Open-Meteo provides
  the service (and has that relationship); the integration fetches from Open-Meteo and only shows the result to its
  own user in their own Home Assistant. No redistribution by the maker. **UNCERTAIN** (not confirmed in writing);
  optionally Open-Meteo or ECMWF can be emailed about this.

## 4. Data usage and load

Measured on 13 December 2026 with the demo location Utrecht (52.1 / 5.1), curl with gzip:

| Request | Variables | Days | Compressed |
|---|---|---|---|
| Default | 8 (temperature, precipitation, wind gusts, snowfall, sunshine duration, CAPE, soil temperature, weather code) | 15 | 71,699 B |
| With Dunkelflaute | 10 (+ wind 100 m, radiation) | 15 | 105,753 B |
| Test in the config flow | 1 | 1 | < 2 kB |

- Interval fixed at 3 hours (ECMWF runs every 6 hours): 8 requests per day = 0.57–0.85 MB per day per location.
- 1,000 installations = 8,000 requests per day in total, spread over 1,000 IPs.
- Restarting HA = 1 extra request. At midnight "tomorrow" moves on without a new request
  (`async_track_time_change`, tested).
- Large attributes (`days` ~6 kB, `series` ~7 kB) are in `_unrecorded_attributes`; they do not go into the database.
  In the sandbox: state object of the plume sensor 10.5 kB.
- The card makes 0 requests (sandbox: 0 external requests in all views; the only external requests during testing
  were HA's own preview images in the card picker from `demo.home-assistant.io`).

## 5. Code licence and IP

- MIT (`LICENSE`), commercial use not restricted, as the Marketplace requires. **OK**
- No third-party libraries: the integration only uses Home Assistant (aiohttp via `async_get_clientsession`); the
  card is own JavaScript with own SVG (no plotly, no Lit bundle).
- Reused knowledge: the calculations (percentiles, probability thresholds, Dunkelflaute rule) were rewritten from
  the maker's own plume script; no code from others. The clear-sky approximation follows the public FAO-56
  formulas (Allen et al., 1998, eq. 21–25), mentioned in THIRD_PARTY_NOTICES.
- Trademarks: Open-Meteo, ECMWF and Home Assistant only for attribution; "No endorsement" in README and notices.
- Brand images are self-made: SVG sources in `assets/`, rendered with `scripts/render_icons.py` (resvg). No text,
  no fonts and no third-party logos.

## 6. Privacy (GDPR)

- Sent to Open-Meteo: coordinates (rounded to 0.1° by default, ~10 km; can be turned off), variables, number of
  days, time zone, optionally the API key; plus the IP address of the installation (unavoidable). No account, no
  telemetry. The README describes this.
- Diagnostics: latitude/longitude, API key, own server URL and price entity are redacted (tested).
- The plume sensor has no location attribute (removed on purpose).
- Repo: only the demo location Utrecht (city centre, public). Checked with grep for personal terms of the maker
  (name, domain, town, station, IP range, own paths): 0 hits. The screenshots are crops of only the card (sandbox
  HA, demo location); no HA sidebar, no discovered devices.
- The documentation IP in examples is `192.0.2.10` (TEST-NET-1, RFC 5737).

## 7. Home Assistant guidelines

Sources: <https://contributors.home-assistant.io/core/quality-scale/rules/>,
<https://contributors.home-assistant.io/core/entities/state-attributes/>, custom card and card editor documentation.

### 7.1 Integration (Integration Quality Scale)

| Level | Rules | Status |
|---|---|---|
| Bronze (20) | config-flow + test-coverage, test-before-configure/setup, unique-config-entry (rounded location), entity-unique-id, has-entity-name, runtime-data, appropriate-polling (3 h), brands (`brand/` with icon, light+dark, 1x+2x; the logo falls back to the icon), common-modules, docs-* (README), action-setup/docs-actions (no actions: exempt) | OK |
| Silver (10) | config-entry-unloading, entity-unavailable, log-when-unavailable (coordinator), parallel-updates (0), reauthentication-flow (when the API key is rejected), test-coverage (100 %), integration-owner, docs-installation/configuration-parameters | OK |
| Gold (21) | devices (service device), diagnostics, entity-category (diagnostic), entity-device-class, entity-disabled-by-default (4 less used probabilities), entity-translations, exception-translations, icon-translations (`icons.json`, all 24 mdi icons exist in HA's iconList.json), reconfiguration-flow, repair-issues (HTTP 429), docs-data-update/examples/known-limitations/troubleshooting/use-cases; discovery/dynamic/stale devices: exempt | OK |
| Platinum (3) | async-dependency, inject-websession, strict-typing (mypy strict 0 errors) | OK |

- No YAML configuration (`config_entry_only_config_schema`, ADR-0010). **OK**
- hassfest (Docker image `ghcr.io/home-assistant/hassfest`, locally): 0 errors, 0 warnings (after correcting the
  logo height to 128/256 px). **OK**
- Tests: pytest + `pytest-homeassistant` 2026.12.2 (the successor of pytest-homeassistant-custom-component),
  42 tests, 100 % coverage; ruff and mypy strict clean.
- Translations: en, nl, de (config/options/reauth/reconfigure, entities, enum states, exceptions, issues).

### 7.2 Card

- `setConfig` throws an error on an invalid `entity`/`view`/`days`; the `hass` setter only re-renders when the
  state object, the language or the theme changes; `getCardSize`, `getGridOptions` (height follows the content),
  `getStubConfig` (finds the plume sensor itself), `getConfigForm` with translated labels; `window.customCards` with
  `preview: true`; `ha-card` and theme variables; language via `hass.locale` (en/nl/de) or the `language` option.
  **OK**
- Accessibility: SVG with `role="img"` and `aria-label`, tabs with `role="tab"`/`aria-selected`, visible focus.
  **OK**
- Full weekday names in the strip, table and tooltip.

## 8. Marketplace

Sources: <https://www.hacs.xyz/docs/publish/include/>, …/integration/, …/start/.

| Requirement | Status |
|---|---|
| One integration per repo in `custom_components/ensemble_plume/` | OK |
| `manifest.json`: domain, documentation, issue_tracker, codeowners, name, version | OK |
| `hacs.json` with `name` (+ `homeassistant` 2026.12.0); only documented keys | OK (`render_readme` removed: it is not in the list) |
| Brand folder with at least `icon.png` | OK |
| No domain conflict with core (`ensemble_plume` does not exist in core) | OK |
| MIT licence | OK |
| hassfest green | OK (locally; CI job present) |
| hacs/action green | **OPEN** — only possible on a public repo; the job is skipped while the repo is private |
| Description, topics, issues enabled | Set when the repo was created |
| Real GitHub release after green actions | v0.1.0 inside the private repo; for the catalogue a new release is needed after going public + a green hacs/action |
| Card shipped by the integration (no separate plugin category) | OK — `add_extra_js_url` + static path `/ensemble_plume/ensemble-plume-card.js?v=<hash>` |

## 9. Sandbox test (empty HA 2026.12.2, LXC 107, container `plume-ha`)

- Installed as a custom component, onboarding, location Utrecht.
- Config flow via the real UI dialog (en/nl): form with description + terms link, rounding on by default;
  creating → entry `loaded`, 13 entities (4 off by default), options → Dunkelflaute on → 5 extra entities.
- Card: found in "Add card" (en: "Ensemble plume", nl: "Ensemblepluim"), the stub picks the plume sensor,
  editor + preview work, saving OK.
- All five views in en/nl/de, light/dark, desktop/mobile: **0 console errors**, 0 external requests, tooltip
  and tab buttons work.
- README example automations: `check_config` clean.
- The sandbox was only online during the tests (`sandbox-online` under `flock`), then offline again.

## 10. Checklist for going public

1. Approval from the repo owner.
2. Repo public → Validate workflow: hacs/action must be green.
3. Test the Marketplace installation via a GitHub-linked Marketplace (sandbox), as with sun-shadow-card.
4. New release (v0.1.1) after a green run; only then possibly a catalogue PR (hacs/default), only with the owner's approval.
5. Optional: email Open-Meteo (and/or ECMWF) about call weighting and the "service agreement" (draft, not sent).
