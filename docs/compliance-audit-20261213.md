# Compliance-audit ha-ensemble-plume — 13 december 2026

Licenties, gebruiksvoorwaarden, dataverbruik, code/IP, privacy, Home Assistant-richtlijnen en Marketplace-eisen.
Gecontroleerd tegen versie 0.1.0. Alle bronnen zijn geraadpleegd op **13-12-2026**. Dit is geen juridisch advies,
maar een controle tegen de primaire bronnen.

Legenda: **OK** = voldoet · **ONZEKER** = niet schriftelijk bevestigd · **OPEN** = kan pas als de repo openbaar is ·
**NIET OK** = mag zo niet.

## 0. Samenvatting

| # | Onderwerp | Oordeel |
|---|---|---|
| 1 | Datalicenties en naamsvermelding | OK — Open-Meteo CC BY 4.0 (link naast de data in de kaart) en ECMWF-verklaring (bron, licentie, disclaimer, "gewijzigd") |
| 2 | Gebruiksvoorwaarden Open-Meteo | OK voor niet-commercieel thuisgebruik; commercieel alleen met API-sleutel of eigen server (beide als optie) · ONZEKER: exacte "call-weging" van een ensembleverzoek is niet gepubliceerd |
| 3 | ECMWF-voorwaarden | OK voor naamsvermelding · ONZEKER: ECMWF noemt een "service agreement" voor diensten; de dienst is hier Open-Meteo, niet deze integratie |
| 4 | Dataverbruik en belasting | OK — 1 verzoek per 3 uur per locatie, 70–106 kB; de kaart haalt niets op |
| 5 | Code-licentie en IP | OK — MIT, geen code van derden, eigen SVG |
| 6 | Privacy (AVG) | OK — alleen afgeronde coördinaten (0,1°) naar Open-Meteo; geen persoonsgegevens van de maker in repo, historie of afbeeldingen |
| 7 | HA-richtlijnen (integratie + kaart) | OK — Bronze/Silver/Gold-regels ingevuld in `quality_scale.yaml`, hassfest 0 fouten, 42 tests 100 % dekking, sandbox-test 0 consolefouten |
| 8 | Marketplace | OK lokaal · OPEN: hacs/action draait pas als de repo openbaar is; catalogus-PR pas na groene run + nieuwe release |

## 1. Datalicenties

De integratie gebruikt één endpoint: `https://ensemble-api.open-meteo.com/v1/ensemble` (of de klantserver
`customer-ensemble-api.open-meteo.com` met API-sleutel, of een eigen server). De kaart doet **geen** netwerkverzoeken
(`scripts/check_release.py` faalt op `fetch(`/`XMLHttpRequest` in de kaart; in de sandbox gemeten: 0 externe
verzoeken van de kaart).

| Bron | Licentie (primaire bron) | Eis | Invulling |
|---|---|---|---|
| Open-Meteo Ensemble API | <https://open-meteo.com/en/licence>: "API data are offered under Attribution 4.0 International (CC BY 4.0)"; "You must include a link next to any location Open-Meteo data are displayed"; CC BY: credit, licentielink, "indicate if changes were made" | link naast de data, licentie, bewerkingen | Kaart: "Weather data by Open-Meteo.com" (link `https://open-meteo.com/`) + "CC BY 4.0" (link) + "statistics computed by Ensemble plume" onder elke weergave. Entiteiten: `attribution`. Bewerkingen in THIRD_PARTY_NOTICES. **OK** |
| ECMWF IFS ensemble (open data) | <https://www.ecmwf.int/en/forecasts/datasets/open-data>: "governed by the Creative Commons CC-BY-4.0 licence and the ECMWF Terms of Use"; ENS (`stream=enfo`, control + perturbed) valt eronder. <https://apps.ecmwf.int/datasets/licences/general/>: voor diensten "This service is based on data and products of the European Centre for Medium-Range Weather Forecasts (ECMWF)", bron `www.ecmwf.int`, licentieverklaring, disclaimer, aanduiding van wijzigingen | volledige verklaring + disclaimer + "gewijzigd" | Kaart: link "based on data and products of ECMWF" naar de open-data-pagina. README en THIRD_PARTY_NOTICES: volledige ECMWF-verklaring, disclaimer letterlijk, "The data was modified". **OK** |

Verschil met de KNMI-pluim: die bestaat uit ECMWF-producten onder KNMI's eigen voorwaarden en mag niet opnieuw
gepubliceerd worden. Deze integratie toont alleen eigen statistiek op CC BY-data, met bronvermelding.

## 2. Gebruiksvoorwaarden Open-Meteo

Bron: <https://open-meteo.com/en/terms> (13-12-2026).

- "You may only use the free API services for non-commercial purposes." Als niet-commercieel genoemd: "Personal home
  automation purposes" en "Private or non-profit websites or apps that do not have subscriptions or advertising".
  De integratie is gratis, zonder reclame of abonnement. **OK**
- Limieten: "Less than 10'000 API calls per day, 5'000 per hour and 600 per minute" en 300.000 per maand;
  "Rate limits are applied by IP addresses and application". Elke installatie heeft een eigen IP.
- Zware verzoeken tellen als meerdere calls (ensemble-docs: een voorbeeldverzoek is "equivalent to 4.0 calls"). De
  exacte formule is niet gepubliceerd (**ONZEKER**). Zelfs bij een (ruim geschat) gewicht van 50 per verzoek is
  dat 8 × 50 = 400 calls per dag per locatie, ver onder 10.000.
- Commercieel gebruik: API-sleutel (`apikey`, server met prefix `customer-`) of een eigen Open-Meteo-server. Beide
  zijn opties in de integratie; de README en de config flow noemen de voorwaarde met link. **OK**
- "We reserve the right to block applications and IP addresses that misuse our service": de integratie stuurt een
  eigen `User-Agent` (`HomeAssistant-ensemble-plume (+repo-URL)`), zodat Open-Meteo haar kan herkennen. Bij HTTP
  429 komt er een reparatiemelding en wordt pas bij het volgende interval opnieuw geprobeerd (geen retry-storm).
  **OK**
- Een echte API-sleutel is niet getest (geen abonnement). Foutafhandeling (401/403 of 400 met "key" in de reden →
  herauthenticatie) is alleen met nagebootste antwoorden getest. **ONZEKER**, vermeld in README "Known limitations".

## 3. ECMWF

- Licentie en naamsvermelding: zie §1. **OK**
- De ECMWF-licentiepagina noemt een "service agreement" voor diensten die op ECMWF-data bouwen. Hier levert
  Open-Meteo de dienst (en heeft die relatie); de integratie haalt bij Open-Meteo op en toont het resultaat alleen
  aan de eigen gebruiker in diens eigen Home Assistant. Geen herverspreiding door de maker. **ONZEKER** (niet
  schriftelijk bevestigd); optioneel kan Open-Meteo of ECMWF hierover gemaild worden.

## 4. Dataverbruik en belasting

Gemeten op 13-12-2026 met de demolocatie Utrecht (52,1 / 5,1), curl met gzip:

| Verzoek | Variabelen | Dagen | Gecomprimeerd |
|---|---|---|---|
| Standaard | 8 (temperatuur, neerslag, windstoten, sneeuwval, zonuren, CAPE, bodemtemperatuur, weercode) | 15 | 71.699 B |
| Met duisterluwte | 10 (+ wind 100 m, straling) | 15 | 105.753 B |
| Test in de config flow | 1 | 1 | < 2 kB |

- Interval vast op 3 uur (ECMWF draait elke 6 uur): 8 verzoeken per dag = 0,57–0,85 MB per dag per locatie.
- 1.000 installaties = 8.000 verzoeken per dag in totaal, verspreid over 1.000 IP's.
- Opnieuw opstarten van HA = 1 extra verzoek. Middernacht schuift "morgen" door zonder nieuw verzoek
  (`async_track_time_change`, getest).
- Grote attributen (`days` ~6 kB, `series` ~7 kB) staan in `_unrecorded_attributes`; ze gaan niet de database in.
  In de sandbox: state-object van de pluimsensor 10,5 kB.
- De kaart doet 0 verzoeken (sandbox: 0 externe verzoeken in alle weergaven; de enige externe verzoeken tijdens het
  testen waren HA's eigen voorbeeldplaatjes in de kaartkiezer van `demo.home-assistant.io`).

## 5. Code-licentie en IP

- MIT (`LICENSE`), commercieel gebruik niet beperkt, zoals de Marketplace eist. **OK**
- Geen bibliotheken van derden: de integratie gebruikt alleen Home Assistant (aiohttp via
  `async_get_clientsession`); de kaart is eigen JavaScript met eigen SVG (geen plotly, geen Lit-bundel).
- Herbruikte kennis: de berekeningen (percentielen, kansdrempels, duisterluwte-regel) zijn opnieuw geschreven op basis
  van het eigen pluimscript van de maker; geen code van anderen. De helder-hemelbenadering volgt de openbare FAO-56
  formules (Allen et al., 1998, vgl. 21–25), vermeld in THIRD_PARTY_NOTICES.
- Merknamen: Open-Meteo, ECMWF en Home Assistant alleen voor bronvermelding; "No endorsement" in README en notices.
- Brand-afbeeldingen zijn zelf gemaakt (`scripts/make_brand.py`, Pillow, DejaVu Sans Bold — vrije letter, het
  lettertype zit niet in de repo, alleen de gerenderde tekst).

## 6. Privacy (AVG)

- Naar Open-Meteo gaan: coördinaten (standaard afgerond op 0,1°, ~10 km; uit te zetten), variabelen, aantal dagen,
  tijdzone, optioneel de API-sleutel; plus het IP-adres van de installatie (onvermijdelijk). Geen account, geen
  telemetrie. README beschrijft dit.
- Diagnostiek: breedte/lengte, API-sleutel, eigen server-URL en prijs-entiteit worden geredigeerd (getest).
- De pluimsensor bevat geen locatie-attribuut (bewust verwijderd).
- Repo: alleen de demolocatie Utrecht (centrum, openbaar). Gecontroleerd met grep op persoonlijke termen van de
  maker (naam, domein, woonplaats, station, IP-reeks, eigen paden): 0 treffers. De schermafbeeldingen zijn
  uitsnedes van alleen de kaart (sandbox-HA, demolocatie); geen HA-zijbalk, geen ontdekte apparaten.
- Het documentatie-IP in voorbeelden is `192.0.2.10` (TEST-NET-1, RFC 5737).

## 7. Home Assistant-richtlijnen

Bronnen: <https://contributors.home-assistant.io/core/quality-scale/rules/>,
<https://contributors.home-assistant.io/core/entities/state-attributes/>, custom-card- en card-editor-documentatie.

### 7.1 Integratie (Integration Quality Scale)

| Niveau | Regels | Status |
|---|---|---|
| Bronze (20) | config-flow + test-coverage, test-before-configure/setup, unique-config-entry (afgeronde locatie), entity-unique-id, has-entity-name, runtime-data, appropriate-polling (3 h), brands (`brand/` met icon/logo, licht+donker, 1x+2x), common-modules, docs-* (README), action-setup/docs-actions (geen acties: exempt) | OK |
| Silver (10) | config-entry-unloading, entity-unavailable, log-when-unavailable (coordinator), parallel-updates (0), reauthentication-flow (bij geweigerde API-sleutel), test-coverage (100 %), integration-owner, docs-installation/configuration-parameters | OK |
| Gold (21) | devices (service-apparaat), diagnostics, entity-category (diagnostisch), entity-device-class, entity-disabled-by-default (4 minder gebruikte kansen), entity-translations, exception-translations, icon-translations (`icons.json`, alle 24 mdi-iconen bestaan in HA's iconList.json), reconfiguration-flow, repair-issues (HTTP 429), docs-data-update/examples/known-limitations/troubleshooting/use-cases; discovery/dynamic/stale devices: exempt | OK |
| Platinum (3) | async-dependency, inject-websession, strict-typing (mypy strict 0 fouten) | OK |

- Geen YAML-configuratie (`config_entry_only_config_schema`, ADR-0010). **OK**
- hassfest (Docker-image `ghcr.io/home-assistant/hassfest`, lokaal): 0 fouten, 0 waarschuwingen (na het rechtzetten
  van de logo-hoogte 128/256 px). **OK**
- Tests: pytest + `pytest-homeassistant` 2026.12.2 (de opvolger van pytest-homeassistant-custom-component),
  42 tests, 100 % dekking; ruff en mypy strict schoon.
- Vertalingen: en, nl, de (config/options/reauth/reconfigure, entiteiten, enum-staten, exceptions, issues).

### 7.2 Kaart

- `setConfig` gooit een fout bij ongeldige `entity`/`view`/`days`; `hass`-setter rendert alleen opnieuw als het
  state-object, de taal of het thema verandert; `getCardSize`, `getGridOptions` (hoogte volgt de inhoud),
  `getStubConfig` (zoekt de pluimsensor zelf), `getConfigForm` met vertaalde labels; `window.customCards` met
  `preview: true`; `ha-card` en theme-variabelen; taal via `hass.locale` (en/nl/de) of optie `language`. **OK**
- Toegankelijkheid: SVG met `role="img"` en `aria-label`, tabs met `role="tab"`/`aria-selected`, focus-zichtbaar. **OK**
- Volle weekdagnamen in strook, tabel en tooltip.

## 8. Marketplace

Bronnen: <https://www.hacs.xyz/docs/publish/include/>, …/integration/, …/start/.

| Eis | Status |
|---|---|
| Eén integratie per repo in `custom_components/ensemble_plume/` | OK |
| `manifest.json`: domain, documentation, issue_tracker, codeowners, name, version | OK |
| `hacs.json` met `name` (+ `homeassistant` 2026.12.0); alleen gedocumenteerde sleutels | OK (`render_readme` weggehaald: staat niet in de lijst) |
| Brand-map met minstens `icon.png` | OK |
| Geen domeinconflict met core (`ensemble_plume` bestaat niet in core) | OK |
| MIT-licentie | OK |
| hassfest groen | OK (lokaal; CI-job aanwezig) |
| hacs/action groen | **OPEN** — kan alleen op een openbare repo; job slaat over zolang de repo privé is |
| Beschrijving, topics, issues aan | Gezet bij het aanmaken van de repo |
| Echte GitHub-release na groene acties | v0.1.0 binnen de privérepo; voor de catalogus is na openbaar maken + groene hacs/action een nieuwe release nodig |
| Kaart meegeleverd door de integratie (geen aparte plugin-categorie) | OK — `add_extra_js_url` + statisch pad `/ensemble_plume/ensemble-plume-card.js?v=<hash>` |

## 9. Sandbox-test (lege HA 2026.12.2, LXC 107, container `plume-ha`)

- Installatie als custom component, onboarding, locatie Utrecht.
- Config flow via de echte UI-dialoog (en/nl): formulier met beschrijving + voorwaardenlink, standaard afronding aan;
  aanmaken → entry `loaded`, 13 entiteiten (4 standaard uit), opties → duisterluwte aan → 5 extra entiteiten.
- Kaart: in "Kaart toevoegen" gevonden (en: "Ensemble plume", nl: "Ensemblepluim"), stub kiest de pluimsensor,
  editor + preview werken, opslaan OK.
- Alle vijf weergaven in en/nl/de, licht/donker, desktop/mobiel: **0 consolefouten**, 0 externe verzoeken, tooltip
  en tabknoppen werken.
- README-voorbeeldautomations: `check_config` schoon.
- De sandbox ging alleen online tijdens de tests (`sandbox-online` onder `flock`), daarna weer uit.

## 10. Checklist voor openbaar maken

1. Akkoord van de eigenaar van de repo.
2. Repo openbaar → Validate-workflow: hacs/action moet groen zijn.
3. Marketplace-installatie testen via een GitHub-gekoppelde Marketplace (sandbox), zoals bij sun-shadow-card.
4. Nieuwe release (v0.1.1) na groene run; daarna pas eventueel een catalogus-PR (hacs/default), alleen met akkoord van de eigenaar.
5. Optioneel: Open-Meteo (en/of ECMWF) mailen over call-weging en "service agreement" (concept, niet verstuurd).
