# Ensemble plume

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/ensemble_plume/brand/dark_icon.png">
  <img src="custom_components/ensemble_plume/brand/icon.png" alt="Ensemble plume icon: a fan of forecast lines that spread out from one point" width="96">
</picture>

<!-- Marketplace badge: change it to [![Marketplace: available](https://img.shields.io/badge/Marketplace-available-41BDF5)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=ha-ensemble-plume&category=integration) once hacs/default pull request 16339 is merged. -->
[![Marketplace: pending approval](https://img.shields.io/badge/Marketplace-pending%20approval-orange)](https://github.com/hacs/default/pull/16339)
[![Latest release](https://img.shields.io/github/v/release/the-cyberspace/ha-ensemble-plume?label=release)](https://github.com/the-cyberspace/ha-ensemble-plume/releases/latest)
[![Minimum Home Assistant version (from hacs.json)](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fthe-cyberspace%2Fha-ensemble-plume%2Fmain%2Fhacs.json&query=%24.homeassistant&label=Home%20Assistant&prefix=%E2%89%A5%20&color=41BDF5&logo=homeassistant&logoColor=white)](https://github.com/the-cyberspace/ha-ensemble-plume/blob/main/hacs.json)
[![Validate workflow status](https://img.shields.io/github/actions/workflow/status/the-cyberspace/ha-ensemble-plume/validate.yml?branch=main&label=validate)](https://github.com/the-cyberspace/ha-ensemble-plume/actions/workflows/validate.yml)
[![Licence](https://img.shields.io/github/license/the-cyberspace/ha-ensemble-plume?label=licence)](https://github.com/the-cyberspace/ha-ensemble-plume/blob/main/LICENSE)
[![Live demo of the card on GitHub Pages](https://img.shields.io/badge/live%20demo-GitHub%20Pages-2ea44f?logo=github)](https://the-cyberspace.github.io/ensemble-plume-card/)

[![GitHub stars](https://img.shields.io/github/stars/the-cyberspace/ha-ensemble-plume?style=flat&label=stars)](https://github.com/the-cyberspace/ha-ensemble-plume/stargazers)
[![Downloads of all releases](https://img.shields.io/github/downloads/the-cyberspace/ha-ensemble-plume/total?label=downloads)](https://github.com/the-cyberspace/ha-ensemble-plume/releases)
[![Last commit](https://img.shields.io/github/last-commit/the-cyberspace/ha-ensemble-plume?label=last%20commit)](https://github.com/the-cyberspace/ha-ensemble-plume/commits/main)
[![Open issues](https://img.shields.io/github/issues/the-cyberspace/ha-ensemble-plume?label=open%20issues)](https://github.com/the-cyberspace/ha-ensemble-plume/issues)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/temperature-and-gusts-dark.png">
  <img alt="The Ensemble plume card for a public demo location (Utrecht city centre): temperature and wind gusts as a median line with the 50 % and 90 % bands for 10 days, with a day strip" src="docs/images/temperature-and-gusts-light.png">
</picture>

*Example dashboard: the Ensemble plume card for a public demo location (Utrecht city centre), temperature and
wind gusts as a median line with the 50 % and 90 % bands for 10 days. Weather data by [Open-Meteo.com](https://open-meteo.com/), CC BY 4.0.*

**See it in action.** Screenshots from a clean Home Assistant 2026.12 test instance, with public demo locations
only. Setup: a name and the location on a map, with the option to round the coordinates.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/setup-location-dark.png">
  <img alt="Setup dialog: a name, the location on a map and the option to round the coordinates" src="docs/images/setup-location-light.png" width="230">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/integration-page-dark.png">
  <img alt="The Ensemble plume integration page in Home Assistant with its icon and one entry for the demo location Utrecht" src="docs/images/integration-page-light.png" width="560">
</picture>

> **Try it live in your browser (no install required):** the [live demo](https://the-cyberspace.github.io/ensemble-plume-card/)
> runs the real card with synthetic sample data (not a forecast), in light and dark mode, with a simple card editor.

A Home Assistant integration that turns the **ECMWF IFS ensemble (51 members, 15 days)** into a weather plume:

- **Fan charts** for temperature, precipitation and wind gusts: the median plus the band in which 50 % and 90 % of
  the members fall. A narrow fan means a confident forecast; a wide fan means anything can happen.
- **Daily chances** as the share of members: rain (≥ 1 mm), frost, snow, storm gusts, thunderstorm risk and
  slippery roads, with sunshine hours and the 10–90 % range of the maximum temperature.
- **"Confident until"**: the last day before the members spread more than 3 °C on the maximum temperature.
- **Dunkelflaute option** (heuristic): the chance of a dark, windless day, when wind and solar power are low and
  electricity tends to be expensive. Optional link to your own electricity price entity.
- **A dashboard card** with its own SVG charts, a day strip, a table and a visual editor. It comes with the
  integration: no separate download and no dashboard resource to add (see [The card](#the-card)).

The data comes from the free [Open-Meteo Ensemble API](https://open-meteo.com/en/docs/ensemble-api). The
integration fetches it every 3 hours; the card only draws what the integration provides and makes no network
requests.

## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=ha-ensemble-plume&category=integration)
[![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ensemble_plume)

### Home Assistant Marketplace

1. Open **Settings → Marketplace**, search for **Ensemble plume** and install it.
   Until it is listed in the Marketplace catalog, add it from its link: select **Add from link** (top
   right), paste `https://github.com/the-cyberspace/ha-ensemble-plume` and select **Add**. The type is detected automatically. Adding from a
   link asks you to connect a GitHub account to the Marketplace first (you enter a one-time code on GitHub).
   The first time you open the Marketplace, it asks you to confirm that you understand the risks of community content.
2. Restart Home Assistant.

### Manual

1. Download the latest [release](https://github.com/the-cyberspace/ha-ensemble-plume/releases).
2. Copy `custom_components/ensemble_plume` into the `custom_components` folder of your Home Assistant configuration.
3. Restart Home Assistant.

The dashboard card is part of the integration. After the restart and the setup of the first location, reload the
browser once; the card then appears in **Add card** as **Ensemble plume**.

**Updating from 0.2.x:** those versions asked you to install the card separately. Since 0.3.0 the integration brings
the card again and the repair message about it disappears. You can remove the separate **Ensemble plume card** in the
Marketplace; your dashboards keep working unchanged. While both are installed, the card that loads first is used and
the other one is ignored.

## What you can do with it

- **See how sure the forecast is.** The fan shows at a glance whether next weekend is settled or still open.
- **Act on chances, not on one number.** Cover the plants when at least 60 % of the members bring frost, or charge a
  home battery the day before a likely Dunkelflaute.
- **Plan outdoor work.** The day strip and the table show rain chance, gusts and sunshine for 15 days.

Minimal example: the [card](#the-card) and an automation that uses a sensor.

```yaml
type: custom:ensemble-plume-card
entity: sensor.ensemble_plume_plume_updated
```

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.ensemble_plume_chance_of_frost_tomorrow
    above: 60
actions:
  - action: notify.notify
    data:
      message: "Frost likely tomorrow: cover the plants."
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/days-table-dark.png">
  <img alt="Table view for 15 days: daily maximum and minimum, precipitation, the chances of rain, frost, snow, storm, thunder and slippery roads, and sunshine hours" src="docs/images/days-table-light.png">
</picture>

The card images on this page show a real forecast for a public location (Utrecht city centre, 52.1° N 5.1° E) from
13 December 2026. Weather data by [Open-Meteo.com](https://open-meteo.com/), CC BY 4.0.

> **Free API = non-commercial use only.** Open-Meteo's free API may be used for non-commercial purposes such as
> personal home automation ([terms](https://open-meteo.com/en/terms)). For commercial use, get an Open-Meteo API
> subscription and enter the key in the options, or run your own Open-Meteo server.

## What you get

All entities belong to one service device per location.

| Entity | Unit | Notes |
|---|---|---|
| Plume updated | timestamp | Diagnostic. Time of the last fetch. Its attributes `days` and `series` hold the tables for the card; they are **not recorded** in the history. |
| Maximum / minimum temperature tomorrow | °C | Median of the members; attributes `p10`, `p90`. |
| Precipitation tomorrow | mm | Median daily sum; attribute `p90`. |
| Sunshine tomorrow | h | Median; attributes `p10`, `p90`. |
| Chance of rain / frost tomorrow | % | Share of members with ≥ 1 mm / a minimum below 0 °C. |
| Chance of snow / storm gusts / slippery roads, thunderstorm risk tomorrow | % | Disabled by default. Snow ≥ 0.5 cm; gusts ≥ 75 km/h; precipitation while air or soil is at or below 0 °C; CAPE ≥ 500 J/kg. |
| Confident until | date | Last day before the 10–90 % spread of the maximum temperature reaches 3 °C. Unknown when even today is uncertain. |
| First frost day | date | First day on which at least half of the members have frost. Unknown when there is none. |

With the Dunkelflaute option:

| Entity | Unit | Notes |
|---|---|---|
| Dunkelflaute chance today / tomorrow / next 3 days | % | "Next 3 days" is the highest of today and the next two days. |
| Dunkelflaute advice | enum | `normal`, `prepare` (a Dunkelflaute day follows within 2 days: charge a home battery or run flexible loads now) or `save` (today: shift usage). |
| Dunkelflaute today | on/off | Today's chance at or above the threshold (and, with a price entity, the price at or above the price threshold). |

**The Dunkelflaute rule is a heuristic, not an official definition.** Per member, a day counts when the daily mean
wind at 100 m stays below 18 km/h (5 m/s, where wind turbines deliver little) and the solar irradiance stays below
35 % of a clear day at that latitude and date. The clear-day value is an approximation (extraterrestrial irradiance
× 0.72). The thresholds were tuned on a few winter days in the Netherlands; they say nothing about the actual power
mix or prices in your country.

## The card

The integration serves the card from its own path (`/ensemble_plume/ensemble-plume-card.js`) and adds it as a
dashboard resource when a location is set up. With the last location removed, the resource goes too. The card
appears in **Add card** as **Ensemble plume**. Pick the **Plume updated** sensor; the rest is optional.

```yaml
type: custom:ensemble-plume-card
entity: sensor.ensemble_plume_plume_updated
view: temperature        # temperature, precipitation, gusts, days, dunkelflaute
days: 10                 # 1-15
show_tabs: true          # buttons to switch views
show_strip: true         # weather icon, max/min and rain chance per day
title: Plume             # empty string: no title
language: nl             # en, nl, de, fr; default: your Home Assistant language
```

| Option | Default | Description |
|---|---|---|
| `entity` | the first plume sensor found | The **Plume updated** sensor of the integration (attributes `days` and `series`, see [What you get](#what-you-get)). |
| `view` | `temperature` | `temperature`, `precipitation`, `gusts`, `days` or `dunkelflaute`. |
| `days` | `10` | Number of days to show, 1–15 (the integration fetches up to 15). |
| `show_tabs` | `true` | Buttons to switch between the views. The Dunkelflaute button only appears when that option of the integration is on. |
| `show_strip` | `true` | Day strip under the charts. |
| `title` | the card name in your language | Card title. Use `""` to hide the header row. |
| `icon` | `mdi:chart-bell-curve` | Icon in the header. |
| `language` | Home Assistant language | `en`, `nl`, `de` or `fr`. |

The card uses only theme variables, so it follows your theme in light and dark mode, with one muted accent colour.
Change the accent in your theme with `ensemble-plume-accent-color: "#2E7D32"`. The credit line under every view
("Weather data by Open-Meteo.com", licence link) is required by the data licence; keep it visible, also in
screenshots. The card makes no network requests of its own.

**Dashboards in YAML mode:** Home Assistant only lets integrations add resources in the default (storage) mode. In
YAML mode, add the resource yourself:

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /ensemble_plume/ensemble-plume-card.js
      type: module
```

## Examples

Notify the evening before a likely frost night:

```yaml
triggers:
  - trigger: time
    at: "20:00:00"
conditions:
  - condition: numeric_state
    entity_id: sensor.ensemble_plume_chance_of_frost_tomorrow
    above: 60
actions:
  - action: notify.notify
    data:
      message: >-
        Frost likely tonight ({{ states('sensor.ensemble_plume_chance_of_frost_tomorrow') }} % of the members).
```

Charge a home battery before a Dunkelflaute day:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.ensemble_plume_dunkelflaute_advice
    to: prepare
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.battery_grid_charging
```

## Setup

**Settings → Devices & services → Add integration → Ensemble plume.**

No API key and no account are needed: the free Open-Meteo API is for non-commercial use. Only with a paid
Open-Meteo subscription (commercial use) do you enter its API key in the options.

| Field | Meaning |
|---|---|
| Name | Name of the service device. Entity IDs start with it, for example `sensor.ensemble_plume_chance_of_frost_tomorrow` with the default name. |
| Location | The forecast point. The default is the location of your Home Assistant; it does not have to be your home. |
| Round coordinates to 0.1° | On by default. The model grid is 25 km, so rounding to about 10 km loses nothing and sends a less precise location. |

The setup makes one small test request. Each location can be added once. To move a location later, use
**Reconfigure** on the integration entry.

### Options

| Option | Default | Meaning |
|---|---|---|
| Forecast days | 15 | 1–15 days. Fewer days means a smaller download. |
| Dunkelflaute forecast | off | Adds wind at 100 m and solar irradiance to the request and creates the Dunkelflaute entities. |
| Dunkelflaute threshold | 50 % | Share of members from which a day counts as Dunkelflaute for the binary sensor and the advice. |
| Electricity price entity | – | Optional. The Dunkelflaute binary sensor is then only on while this price is at or above the price threshold. |
| Price threshold | – | In the unit of the price entity. |
| API key | – | Only for commercial use with an Open-Meteo subscription. The customer server is used then. |
| Server URL | – | For a self-hosted Open-Meteo server, for example `http://192.0.2.10:8080`. Empty: the public server. |

## Privacy and data use

- One request every 3 hours (ECMWF runs every 6 hours). With the default 8 variables and 15 days, one answer is
  about 70 kB compressed (about 105 kB with the Dunkelflaute option): 0.6–0.9 MB per day per location. Open-Meteo
  counts such a heavy request as several API calls; even so, one location stays far below the free limits
  (10,000 calls per day per IP address).
- Only the (rounded) coordinates, the variable names, the forecast length and your time zone are sent, plus the API
  key if you set one. The integration sends a `User-Agent` that names the integration; no account, no telemetry.
- The large tables are kept out of the recorder (`_unrecorded_attributes`).
- When Open-Meteo answers HTTP 429 ("too many requests"), a repair issue appears and the integration tries again at
  the next interval.

## Data sources and attribution

- Weather data: [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
  based on the [ECMWF](https://www.ecmwf.int/en/forecasts/datasets/open-data) IFS ensemble (open data,
  CC BY 4.0). The integration derives statistics (percentiles, chances) from the members; see
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- This service is based on data and products of the European Centre for Medium-Range Weather Forecasts (ECMWF).
  ECMWF does not accept any liability whatsoever for any error or omission in the data, their availability, or for
  any loss or damage arising from their use.
- Code: [MIT](LICENSE).

This is an independent project. It is not made, endorsed or supported by Open-Meteo, ECMWF or the Home Assistant
project.

## Known limitations

- 51 members give chances in steps of about 2 %. The ensemble has a 25 km grid: local effects (coast, hills, cities,
  showers) are smoothed. Chances are model chances, not calibrated probabilities.
- ECMWF data is 3-hourly up to 6 days and 6-hourly after that; Open-Meteo interpolates it to hours.
- Fog and visibility are not in the ensemble. "Slippery roads" and "thunderstorm risk" are rules of thumb.
- Days run in the time zone of Home Assistant.
- An optional API key has not been tested against a real subscription by the author; refused keys start a
  re-authentication.

## Troubleshooting

- **Setup says it cannot reach the API**: check the internet connection of Home Assistant and whether
  `ensemble-api.open-meteo.com` is blocked by a firewall or DNS filter.
- **Entities are unavailable**: the last fetch failed; see the log. Enable debug logging with
  `custom_components.ensemble_plume` in the logger settings.
- **Repair "Open-Meteo rate limit reached"**: other software behind the same IP address also uses Open-Meteo, or
  many locations are configured. It disappears after the next successful update.
- **The card says the entity is not found**: pick the **Plume updated** sensor (diagnostic) in the card editor.
- **"Custom element doesn't exist: ensemble-plume-card"**: reload the browser (on the app: pull down or clear the
  frontend cache). In YAML mode of the dashboards, add the resource yourself, see [The card](#the-card).

## Removal

1. **Settings → Devices & services → Ensemble plume → ⋮ → Delete** for each location.
2. Remove the integration in the Marketplace (or delete `custom_components/ensemble_plume`) and restart Home
   Assistant.
3. Remove any cards of type `custom:ensemble-plume-card` from your dashboards. The dashboard resource of the card is
   removed with the last location; in YAML mode remove it from your configuration yourself.

## Languages

The integration (setup, options, entity names, errors and repairs) is available in English, Dutch (Nederlands),
German (Deutsch) and French (Français). Home Assistant picks the language of your user profile; other languages fall
back to English. The card and its editor have the same four languages; set `language` on the card to choose one
yourself.

### Contributing a translation

1. Copy `custom_components/ensemble_plume/translations/en.json` to `<language code>.json` and translate the values,
   not the keys. Keep placeholders such as `{error}` and `{terms_url}` unchanged.
2. Follow the wording of Home Assistant itself in your language (see the Home Assistant
   [translation guide](https://contributors.home-assistant.io/core/integrations/translations/)).
3. Run `pytest tests/test_translations.py`: it fails on missing or extra keys and on changed placeholders. Then open a
   pull request.

### Nederlands

Ensemble plume (Ensemblepluim) zet het ECMWF-ensemble (51 leden, 15 dagen) van Open-Meteo om in een weerpluim:
dagkansen op regen, vorst, sneeuw, stormstoten, onweer en gladheid, een "zeker tot"-datum en een optionele
duisterluwte-verwachting (Dunkelflaute: weinig wind en zon). De dashboardkaart met waaiergrafieken voor temperatuur,
neerslag en windstoten hoort bij de integratie: die wordt automatisch als dashboardbron toegevoegd, je hoeft niets
apart te installeren. Installeer via **Instellingen → Marketplace** (of handmatig, zie
[Installation](#installation)) en voeg de integratie toe via **Instellingen → Apparaten & diensten**. De integratie
en de kaart zijn volledig in het Nederlands beschikbaar. De gratis API van Open-Meteo is alleen voor niet-commercieel
gebruik.

## Support this project

⭐ If this project is useful to you, please give it a star on GitHub. It helps other Home Assistant users find it,
and it keeps me motivated to keep improving it. Bug reports, ideas and pull requests are just as
welcome: open an issue or a discussion.

## Contributing

Bug reports, ideas, translations and pull requests are welcome. Please read the short
[contributing guide](https://github.com/the-cyberspace/.github/blob/main/CONTRIBUTING.md) first.

New ideas and extensions are always welcome. Open a
[feature request](https://github.com/the-cyberspace/ha-ensemble-plume/issues/new?template=feature_request.yml) and describe what you would like to see.

This project builds on other open source projects and open data. You can find them in
[Why open source](https://the-cyberspace.github.io/open-koppelingen/en/open-source/).

## Licence

MIT, see [LICENSE](LICENSE). Data licences: see [Data sources and attribution](#data-sources-and-attribution).
