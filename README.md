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

> **Try it live in your browser (no install required):** the [live demo](https://the-cyberspace.github.io/ensemble-plume-card/)
> of the [Ensemble plume card](https://github.com/the-cyberspace/ensemble-plume-card) runs the real card with synthetic
> sample data (not a forecast), in light and dark mode, with a simple card editor.

A Home Assistant integration that turns the **ECMWF IFS ensemble (51 members, 15 days)** into a weather plume:

- **Fan charts** for temperature, precipitation and wind gusts: the median plus the band in which 50 % and 90 % of
  the members fall. A narrow fan means a confident forecast; a wide fan means anything can happen.
- **Daily chances** as the share of members: rain (≥ 1 mm), frost, snow, storm gusts, thunderstorm risk and
  slippery roads, with sunshine hours and the 10–90 % range of the maximum temperature.
- **"Confident until"**: the last day before the members spread more than 3 °C on the maximum temperature.
- **Dunkelflaute option** (heuristic): the chance of a dark, windless day, when wind and solar power are low and
  electricity tends to be expensive. Optional link to your own electricity price entity.
- **A dashboard card** with its own SVG charts, a day strip, a table and a visual editor:
  the [Ensemble plume card](https://github.com/the-cyberspace/ensemble-plume-card), a separate Dashboard repository
  in the Marketplace.

The data comes from the free [Open-Meteo Ensemble API](https://open-meteo.com/en/docs/ensemble-api). The
integration fetches it every 3 hours; the card only draws what the integration provides and makes no network
requests.

## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=ha-ensemble-plume&category=integration)
[![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ensemble_plume)

### Home Assistant Marketplace

1. Open **Settings → Marketplace**, search for **Ensemble plume** and install it. Until the integration is listed in
   the Marketplace catalog, add `https://github.com/the-cyberspace/ha-ensemble-plume` as a custom repository of
   type **Integration**.
2. Restart Home Assistant.

### Manual

1. Download the latest [release](https://github.com/the-cyberspace/ha-ensemble-plume/releases).
2. Copy `custom_components/ensemble_plume` into the `custom_components` folder of your Home Assistant configuration.
3. Restart Home Assistant.

### The card

The dashboard card has its own repository: **[the-cyberspace/ensemble-plume-card](https://github.com/the-cyberspace/ensemble-plume-card)**,
with the installation steps, all options and a [live demo](https://the-cyberspace.github.io/ensemble-plume-card/).
It reads the **Plume updated** sensor of this integration (its attributes `days` and `series`, see
[Entities](#entities)).

[![Open your Home Assistant instance and open the Ensemble plume card in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=ensemble-plume-card&category=plugin)

```yaml
type: custom:ensemble-plume-card
entity: sensor.ensemble_plume_plume_updated
view: temperature        # temperature, precipitation, gusts, days, dunkelflaute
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

## Data updates and data use

- One request every 3 hours (ECMWF runs every 6 hours). With the default 8 variables and 15 days, one answer is
  about 70 kB compressed (about 105 kB with the Dunkelflaute option): 0.6–0.9 MB per day per location. Open-Meteo
  counts such a heavy request as several API calls; even so, one location stays far below the free limits
  (10,000 calls per day per IP address).
- Only the (rounded) coordinates, the variable names, the forecast length and your time zone are sent, plus the API
  key if you set one. The integration sends a `User-Agent` that names the integration; no account, no telemetry.
- The large tables are kept out of the recorder (`_unrecorded_attributes`).
- When Open-Meteo answers HTTP 429 ("too many requests"), a repair issue appears and the integration tries again at
  the next interval.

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

## Removal

1. **Settings → Devices & services → Ensemble plume → ⋮ → Delete** for each location.
2. Remove the integration in the Marketplace (or delete `custom_components/ensemble_plume`) and restart Home
   Assistant.
3. Remove any cards of type `custom:ensemble-plume-card` from your dashboards, and the
   [card](https://github.com/the-cyberspace/ensemble-plume-card) itself if you installed it.

## Languages

The integration (setup, options, entity names, errors and repairs) is available in English, Dutch (Nederlands),
German (Deutsch) and French (Français). Home Assistant picks the language of your user profile; other languages fall
back to English. The [card](https://github.com/the-cyberspace/ensemble-plume-card#languages) has the same four
languages.

### Contributing a translation

1. Copy `custom_components/ensemble_plume/translations/en.json` to `<language code>.json` and translate the values,
   not the keys. Keep placeholders such as `{error}` and `{terms_url}` unchanged.
2. Follow the wording of Home Assistant itself in your language (see the Home Assistant
   [translation guide](https://contributors.home-assistant.io/core/integrations/translations/)).
3. Run `pytest tests/test_translations.py`: it fails on missing or extra keys and on changed placeholders. Then open a
   pull request.

## Nederlands

Ensemble plume (Ensemblepluim) zet het ECMWF-ensemble (51 leden, 15 dagen) van Open-Meteo om in een weerpluim:
dagkansen op regen, vorst, sneeuw, stormstoten, onweer en gladheid, een "zeker tot"-datum en een optionele
duisterluwte-verwachting (Dunkelflaute: weinig wind en zon). De waaiergrafieken voor temperatuur, neerslag en
windstoten staan op een aparte dashboardkaart, de
[Ensemble plume card](https://github.com/the-cyberspace/ensemble-plume-card) (categorie Dashboard in de Marketplace).
Installeer via **Instellingen → Marketplace** (of handmatig, zie
[Installation](#installation)) en voeg de integratie toe via **Instellingen → Apparaten & diensten**. De integratie
en de kaart zijn volledig in het Nederlands beschikbaar. De gratis API van Open-Meteo is alleen voor niet-commercieel
gebruik.

## Support this project

⭐ If this project is useful to you, please give it a star on GitHub. It helps other Home Assistant users find it,
and it keeps me motivated to keep improving it. Bug reports, ideas and pull requests are just as
welcome: open an issue or a discussion.

## Data and licences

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
