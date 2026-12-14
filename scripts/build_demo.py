#!/usr/bin/env python3
"""Build the live demo site (GitHub Pages) of the bundled card from the sources in this repository.

Usage: python3 scripts/build_demo.py --mdi <path to @mdi/js/mdi.js> [--out _site]

The demo runs the real card (custom_components/ensemble_plume/frontend/ensemble-plume-card.js) with a fake ``hass``
object. Its sensor is filled with SAMPLE DATA: a synthetic 51-member ensemble (seeded random numbers, not a
forecast), starting today, that goes through the same statistics code as the integration (api.parse_ensemble and
calc.summarize). The demo makes no requests to Open-Meteo or any other service.
Serve the result locally with: python3 -m http.server -d _site
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import random
import re
import shutil
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "ensemble_plume"
CARD = COMP / "frontend" / "ensemble-plume-card.js"
DEMO = ROOT / "demo"
TZ = ZoneInfo("Europe/Amsterdam")
LAT, LON = 52.09, 5.12  # public demo location: Utrecht city centre (rounded)
MEMBERS, DAYS = 51, 15


def load_sources() -> tuple[types.ModuleType, types.ModuleType, types.ModuleType]:
    """Import api, calc and const without Home Assistant (they are kept free of it)."""
    if "aiohttp" not in sys.modules:
        try:
            import aiohttp  # noqa: F401
        except ImportError:  # only the HTTP client in api.py uses it; the demo does not
            sys.modules["aiohttp"] = types.ModuleType("aiohttp")
    pkg = types.ModuleType("plume_src")
    pkg.__path__ = [str(COMP)]
    sys.modules["plume_src"] = pkg
    return (
        importlib.import_module("plume_src.api"),
        importlib.import_module("plume_src.calc"),
        importlib.import_module("plume_src.const"),
    )


def sample_answer(variables: tuple[str, ...], start: datetime) -> dict:
    """A synthetic answer in the format of the Open-Meteo Ensemble API (unixtime, hourly, all members)."""
    rnd = random.Random(20261214)
    hours = 24 * DAYS
    times = [start + timedelta(hours=h) for h in range(hours)]

    # weather of the "control run": a mild spell, a cold snap around day 6-8, then milder
    def base_temp(h: int) -> float:
        d = h / 24
        trend = 6.0 - 7.0 * math.exp(-(((d - 7) / 2.2) ** 2)) + 0.15 * d
        local = times[h].astimezone(TZ).hour
        return trend + 2.8 * math.sin((local - 9) / 24 * 2 * math.pi)

    hourly: dict[str, list] = {"time": [int(t.timestamp()) for t in times]}
    members = []
    for k in range(MEMBERS):
        # each member drifts away from the control run; the spread grows with the lead time
        drift, t_off, wet, wind = 0.0, [], [], []
        for h in range(hours):
            drift += rnd.gauss(0, 0.11 + 0.02 * h / 24)
            drift *= 0.995
            t_off.append(drift)
        storm_day = 4.5 + rnd.gauss(0, 0.8 + 0.1 * k / MEMBERS)
        storm_strength = max(0.0, rnd.gauss(1.0, 0.5))
        phase = rnd.uniform(0, 2 * math.pi)
        for h in range(hours):
            d = h / 24
            front = math.exp(-(((d - 2.3) / 0.35) ** 2)) + storm_strength * math.exp(
                -(((d - storm_day) / 0.5) ** 2)
            )
            late = 0.6 * max(0.0, math.sin(d / 2.1 + phase)) * min(1.0, d / 8)
            wet.append(front + late)
            wind.append(
                18
                + 10 * math.sin(d / 1.7 + phase / 3)
                + 45 * storm_strength * math.exp(-(((d - storm_day) / 0.6) ** 2))
            )
        members.append((t_off, wet, wind))

    for var in variables:
        for k, (t_off, wet, wind) in enumerate(members):
            key = var if k == 0 else f"{var}_member{k:02d}"
            vals = []
            for h in range(hours):
                local = times[h].astimezone(TZ).hour
                day = 8 <= local < 16
                temp = base_temp(h) + t_off[h]
                rain = (
                    max(0.0, wet[h] * 1.6 - 0.35 + rnd.gauss(0, 0.25))
                    if wet[h] > 0.2
                    else 0.0
                )
                if var == "temperature_2m":
                    v = temp
                elif var == "precipitation":
                    v = rain
                elif var == "snowfall":
                    v = rain * 0.7 if temp < 0.5 else 0.0
                elif var == "wind_gusts_10m":
                    v = max(5.0, wind[h] * 1.4 + rnd.gauss(0, 4))
                elif var == "wind_speed_100m":
                    v = max(2.0, wind[h] * 1.1 + rnd.gauss(0, 3))
                elif var == "sunshine_duration":
                    v = (
                        3600.0 * max(0.0, min(1.0, 0.7 - wet[h] + rnd.gauss(0, 0.25)))
                        if day
                        else 0.0
                    )
                elif var == "shortwave_radiation":
                    v = (
                        max(
                            0.0,
                            180
                            * math.sin((local - 8) / 8 * math.pi)
                            * (1 - min(0.9, wet[h])),
                        )
                        if day
                        else 0.0
                    )
                elif var == "cape":
                    v = (
                        max(0.0, 300 * wet[h] - 150 + rnd.gauss(0, 60))
                        if wind[h] > 40
                        else 0.0
                    )
                elif var == "soil_temperature_0_to_7cm":
                    v = 3.0 + 0.5 * (base_temp(h) + t_off[h])
                elif var == "weather_code":
                    v = (
                        (73 if rain > 1 else 71)
                        if rain > 0.1 and temp < 0.5
                        else (
                            63
                            if rain > 1.5
                            else 61
                            if rain > 0.1
                            else 3
                            if wet[h] > 0.1
                            else 2
                        )
                    )
                else:
                    raise KeyError(var)
                vals.append(round(v, 2))
            hourly[key] = vals
    return {
        "latitude": LAT,
        "longitude": LON,
        "elevation": 5.0,
        "timezone": "Europe/Amsterdam",
        "hourly": hourly,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mdi", required=True, help="mdi.js from the @mdi/js npm package")
    ap.add_argument("--out", default=str(ROOT / "_site"))
    a = ap.parse_args()
    out = Path(a.out)

    api, calc, const = load_sources()
    variables = tuple(api.BASE_VARIABLES) + tuple(api.DUNKELFLAUTE_VARIABLES)
    now = datetime.now(TZ)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    data = api.parse_ensemble(
        sample_answer(variables, start.astimezone(UTC)), variables
    )
    result = calc.summarize(data, TZ, LAT, True)
    fetched = now.replace(minute=0, second=0, microsecond=0).astimezone(UTC).isoformat()
    attrs = {
        "plume_version": 1,
        "model": const.MODEL,
        "members": result.members,
        "dunkelflaute": result.dunkelflaute,
        "dunkelflaute_threshold": const.DEFAULT_DUNKELFLAUTE_THRESHOLD,
        "attribution_url": const.ATTRIBUTION_URL,
        "days": result.days,
        "series": result.series,
        "device_class": "timestamp",
        "friendly_name": "Demo plume updated",
    }
    states = {
        "sensor.demo_plume_updated": {
            "entity_id": "sensor.demo_plume_updated",
            "state": fetched,
            "attributes": attrs,
        }
    }

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in ["index.html", "demo.js", "demo-kit.js", "demo.css"]:
        shutil.copy(DEMO / f, out / f)
    shutil.copy(CARD, out / CARD.name)
    shutil.copy(COMP / "brand" / "icon.png", out / "icon-light.png")
    shutil.copy(COMP / "brand" / "dark_icon.png", out / "icon-dark.png")
    version = json.loads((COMP / "manifest.json").read_text())["version"]
    html = (out / "index.html").read_text(encoding="utf-8")
    html = html.replace(
        '<span class="dk-ver" id="version"></span>',
        f'<span class="dk-ver" id="version">{version}</span>',
    )
    html = html.replace(
        '<span id="built"></span>', f'<span id="built">{now.date().isoformat()}</span>'
    )
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "data.js").write_text(
        "// SAMPLE DATA: synthetic ensemble (seeded random numbers, not a forecast), summarised by calc.py\n"
        f"window.demoStates = {json.dumps(states, separators=(',', ':'))};\n",
        encoding="utf-8",
    )
    (out / ".nojekyll").write_text("")

    src = CARD.read_text(encoding="utf-8") + "".join(
        (DEMO / f).read_text(encoding="utf-8")
        for f in ["demo.js", "demo-kit.js", "index.html"]
    )
    names = sorted(set(re.findall(r"mdi:([a-z0-9-]+)", src)))
    mdi_src = Path(a.mdi).read_text(encoding="utf-8")
    paths = dict(re.findall(r'export var (mdi\w+) = "([^"]+)";', mdi_src))
    icons = {}
    for n in names:
        key = "mdi" + "".join(p.capitalize() for p in n.split("-"))
        if key in paths:
            icons[n] = paths[key]
        else:
            print(f"note: icon mdi:{n} not in @mdi/js")
    mv = re.search(r"Material Design Icons v([\d.]+)", mdi_src)
    (out / "mdi.js").write_text(
        f"// Material Design Icons {mv.group(1) if mv else ''} by Pictogrammers (Pictogrammers Free License, icons under the "
        "Apache License 2.0; only the icons this demo uses)\n"
        f"window.demoIcons = {json.dumps(icons, separators=(',', ':'))};\n",
        encoding="utf-8",
    )

    fail = []
    private = re.compile(
        r"\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b"
    )
    for p in out.rglob("*"):
        if p.suffix in {".html", ".js", ".css"}:
            t = p.read_text(encoding="utf-8")
            if private.search(t):
                fail.append(f"private IP address in {p.name}")
            fail += [
                f"local path {b} in {p.name}"
                for b in ["/config/", "/root/", "/home/"]
                if b in t
            ]
    if not result.days:
        fail.append("no days in the sample data")
    if fail:
        sys.exit("\n".join(fail))
    print(
        f"demo {version}: {len(result.days)} days, {len(icons)} icons, dunkelflaute={result.dunkelflaute}, site in {out}"
    )


if __name__ == "__main__":
    main()
