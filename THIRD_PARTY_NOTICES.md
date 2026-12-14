# Third-party notices

The MIT licence in [LICENSE](LICENSE) covers the code in this repository. The integration bundles **no third-party
libraries** (it only uses Home Assistant itself). The dashboard card has its own repository and notices:
[the-cyberspace/ensemble-plume-card](https://github.com/the-cyberspace/ensemble-plume-card/blob/main/THIRD_PARTY_NOTICES.md). At runtime the integration downloads
weather data from the service below. That data is not part of this repository and keeps its own licence.

## Data

| Data | Provider | Licence | Credit |
|---|---|---|---|
| ECMWF IFS 0.25° ensemble (control run + 50 members), hourly, via the Ensemble API | [Open-Meteo](https://open-meteo.com/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([Open-Meteo licence](https://open-meteo.com/en/licence)) | "Weather data by Open-Meteo.com", linked to <https://open-meteo.com/>, in the `attribution` attribute of every entity and below the [card](https://github.com/the-cyberspace/ensemble-plume-card) |
| Source model: ECMWF IFS ensemble forecasts (open data, `stream=enfo`) | [European Centre for Medium-Range Weather Forecasts (ECMWF)](https://www.ecmwf.int/en/forecasts/datasets/open-data) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and the ECMWF terms of use | "based on data and products of ECMWF", linked to the ECMWF open data page, in the attribution text and the card credit |

**ECMWF statement** (as asked by the [ECMWF licence page](https://apps.ecmwf.int/datasets/licences/general/)):
This service is based on data and products of the European Centre for Medium-Range Weather Forecasts (ECMWF).
Source: [www.ecmwf.int](https://www.ecmwf.int/). This ECMWF data is published under a Creative Commons Attribution
4.0 International (CC BY 4.0) licence. ECMWF does not accept any liability whatsoever for any error or omission in
the data, their availability, or for any loss or damage arising from their use. The data was modified: see below.

**Changes to the data.** The integration does not redistribute the data unchanged. For each forecast day it
computes, over all members: percentiles (10/50/90 % and 5/25/50/75/95 % for the fan charts), daily sums and extremes,
and the share of members that meet a threshold (rain, frost, snow, storm gusts, CAPE, slippery roads, Dunkelflaute).
The Dunkelflaute rule compares the members' irradiance with an approximate clear-sky value computed by the
integration. Only these derived statistics are shown; they are kept in Home Assistant and not published anywhere.

The data is provided "as is" by its licensors, without warranties; see the licences linked above. Forecasts can be
wrong; do not use them for safety-critical decisions.

**Use of the free API.** The free Open-Meteo API is for non-commercial use only and has limits per IP address
(<https://open-meteo.com/en/terms>). Commercial users need an Open-Meteo subscription (API key) or their own
Open-Meteo server; both can be set in the integration options.

**No endorsement.** This integration is an independent project. It is not made, endorsed or supported by
Open-Meteo, ECMWF or the Home Assistant project. Their names are used only to credit the data and to describe
compatibility.

## Live demo

The live demo of the card moved with the card (0.2.0) to <https://the-cyberspace.github.io/ensemble-plume-card/>.
Its notices are in the card repository. The old demo address of this repository only forwards there.

## Code

The clear-sky approximation uses the standard FAO-56 formulas for extraterrestrial radiation (Allen et al., 1998,
*Crop evapotranspiration*, FAO Irrigation and Drainage Paper 56, equations 21–25). These are public formulas; no
code was copied.
