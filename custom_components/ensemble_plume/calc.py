"""Statistics over the ensemble members.

Kept free of Home Assistant imports. Every probability is the share of
members (in percent) for which a condition holds, so it is only as good as
the ensemble itself. Thresholds are rules of thumb, not official
definitions; the Dunkelflaute ones in particular are a heuristic.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from .api import EnsembleData

# Rules of thumb for the daily chances.
RAIN_MM = 1.0  # wet day: at least 1 mm
FROST_C = 0.0  # frost: minimum temperature below 0 degrees C
STORM_GUST_KMH = 75.0  # storm: gust of at least 75 km/h (9 Beaufort)
THUNDER_CAPE = 500.0  # thunderstorm risk: CAPE of at least 500 J/kg
SNOW_CM = 0.5  # snow day: at least 0.5 cm fresh snow
SLIPPERY_MM = 0.1  # slippery: precipitation in an hour with air or soil <= 0
CONFIDENT_SPREAD_C = 3.0
DAY_CODE_HOURS = 3  # a weather code counts for the day from 3 hours on
PRECIPITATION_CODE = 50  # WMO codes from 51 on are drizzle, rain, snow, showers, thunder  # confident: 10-90 % band of the maximum below 3 degrees C

# Dunkelflaute heuristic: little wind at turbine height AND little sun.
DUNKELFLAUTE_WIND_KMH = 18.0  # daily mean wind at 100 m below 5 m/s
DUNKELFLAUTE_SUN_SHARE = 0.35  # irradiance below 35 % of a clear day
# Clear-sky transmittance applied to the extraterrestrial daily irradiance;
# gives 1.3 kWh/m2 in December and 8.2 kWh/m2 in June at 52 degrees N.
CLEAR_SKY_TRANSMITTANCE = 0.72

# The fan charts: temperature every 3 hours, precipitation and gusts per 6.
TEMPERATURE_STEP_H = 3
BLOCK_STEP_H = 6

# Weather codes (WMO) ordered by how severe they are; the day uses the
# median over the members of each member's most severe code.
SEVERITY = [0, 1, 2, 3, 45, 48, 51, 53, 55, 61, 80, 63, 81, 71, 85, 73, 77,
            65, 82, 75, 86, 56, 57, 66, 67, 95, 96, 99]  # fmt: skip
_RANK = {code: rank for rank, code in enumerate(SEVERITY)}

Member = Sequence[float | None]


def percentile(values: Sequence[float], p: float) -> float:
    """Percentile ``p`` (0..1) with linear interpolation."""
    ordered = sorted(values)
    k = (len(ordered) - 1) * p
    low = int(k)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (k - low)


def chance(flags: Sequence[bool]) -> int:
    """Share of True in percent."""
    return round(100 * sum(flags) / len(flags)) if flags else 0


def clear_sky_kwh(latitude: float, day: date) -> float:
    """Approximate clear-sky irradiance on a horizontal surface, kWh/m2/day."""
    n = day.timetuple().tm_yday
    phi = math.radians(max(-89.0, min(89.0, latitude)))
    decl = 0.409 * math.sin(2 * math.pi * n / 365 - 1.39)
    dr = 1 + 0.033 * math.cos(2 * math.pi * n / 365)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(decl))))
    h0 = (
        24 / math.pi * 1.367 * dr
        * (ws * math.sin(phi) * math.sin(decl)
           + math.cos(phi) * math.cos(decl) * math.sin(ws))
    )  # fmt: skip
    return max(h0, 0.0) * CLEAR_SKY_TRANSMITTANCE


def _day_code(values: Sequence[float | None], wet: bool = True) -> int:
    """The most severe weather code that lasts at least 3 hours.

    A single hour of drizzle does not make a rainy day; on a dry day
    (``wet`` False: less than 1 mm and no snow day) precipitation codes are
    left out, so a day with a trace of drizzle shows clouds. Without any
    code that lasts 3 hours, the most severe one is used.
    """
    codes = [int(v) for v in values if v is not None]
    if not wet:
        codes = [c for c in codes if c < PRECIPITATION_CODE] or [3]
    if not codes:
        return 0
    lasting = [c for c in set(codes) if codes.count(c) >= DAY_CODE_HOURS]
    return max(lasting or codes, key=lambda c: _RANK.get(c, 0))


def _or(value: float | None, default: float) -> float:
    return default if value is None else value


def _r1(value: float) -> float:
    return round(value, 1)


@dataclass(slots=True)
class PlumeResult:
    """What the entities and the card show."""

    members: int
    days: list[dict[str, Any]]
    series: dict[str, dict[str, Any]]
    confident_until: date | None = None
    first_frost: date | None = None
    dunkelflaute: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def day(self, offset: int, today: date) -> dict[str, Any] | None:
        """The day ``offset`` days after ``today``, if in the forecast."""
        wanted = (today + timedelta(days=offset)).isoformat()
        return next((d for d in self.days if d["date"] == wanted), None)


def _fan(
    times: Sequence[datetime],
    members: Sequence[Member],
    step: int,
    reduce: Callable[[list[float]], float],
    digits: int,
) -> dict[str, Any]:
    """Percentiles per block of ``step`` hours (sum, max or first value)."""
    start = None
    out: dict[str, list[float | None]] = {
        k: [] for k in ("p05", "p25", "p50", "p75", "p95")
    }
    needed = max(len(members) // 2, 1)
    for i in range(0, len(times) - step + 1, step):
        values = []
        for m in members:
            block = [x for x in m[i : i + step] if x is not None]
            if block:
                values.append(reduce(block))
        if start is None:
            start = int(times[i].timestamp())
        for key, p in (
            ("p05", 0.05), ("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p95", 0.95)
        ):  # fmt: skip
            out[key].append(
                round(percentile(values, p), digits) if len(values) >= needed else None
            )
    return {"start": start, "step_h": step, **out}


def _first(block: list[float]) -> float:
    return block[0]


def summarize(
    data: EnsembleData,
    tz: tzinfo,
    latitude: float,
    dunkelflaute: bool,
) -> PlumeResult:
    """Daily statistics and fan chart series from all members."""
    local = [t.astimezone(tz) for t in data.times]
    v = data.values
    n = data.members
    temp, rain, gust = v["temperature_2m"], v["precipitation"], v["wind_gusts_10m"]
    snow, sun, cape = v["snowfall"], v["sunshine_duration"], v["cape"]
    soil, code = v["soil_temperature_0_to_7cm"], v["weather_code"]
    wind100 = v.get("wind_speed_100m")
    radiation = v.get("shortwave_radiation")
    use_df = dunkelflaute and wind100 is not None and radiation is not None

    by_day: dict[date, list[int]] = {}
    for i, t in enumerate(local):
        by_day.setdefault(t.date(), []).append(i)

    days: list[dict[str, Any]] = []
    for day, idx in sorted(by_day.items()):
        # Partial days at the edges of the forecast are left out.
        if len(idx) < 20:
            continue
        tmax: list[float] = []
        tmin: list[float] = []
        rsum: list[float] = []
        gmax: list[float] = []
        cmax: list[float] = []
        ssum: list[float] = []
        sunh: list[float] = []
        slip: list[bool] = []
        worst: list[int] = []
        wmean: list[float] = []
        rad: list[float] = []
        for k in range(n):
            tv = [x for i in idx if (x := temp[k][i]) is not None]
            if len(tv) < 12:
                continue
            tmax.append(max(tv))
            tmin.append(min(tv))
            rsum.append(sum(rain[k][i] or 0.0 for i in idx))
            gmax.append(max(gust[k][i] or 0.0 for i in idx))
            cmax.append(max(cape[k][i] or 0.0 for i in idx))
            ssum.append(sum(snow[k][i] or 0.0 for i in idx))
            sunh.append(sum(sun[k][i] or 0.0 for i in idx) / 3600)
            slip.append(
                any(
                    (rain[k][i] or 0.0) >= SLIPPERY_MM
                    and (_or(temp[k][i], 9.0) <= 0 or _or(soil[k][i], 9.0) <= 0)
                    for i in idx
                )
            )
            worst.append(
                _day_code(
                    [code[k][i] for i in idx],
                    rsum[-1] >= RAIN_MM or ssum[-1] >= SNOW_CM,
                )
            )
            if use_df and wind100 is not None and radiation is not None:
                w = [x for i in idx if (x := wind100[k][i]) is not None]
                r = [x for i in idx if (x := radiation[k][i]) is not None]
                if len(w) >= 12 and len(r) >= 12:
                    wmean.append(sum(w) / len(w))
                    # W/m2 mean of the preceding hour -> kWh/m2 per day
                    rad.append(sum(r) / 1000)
        if len(tmax) < max(n // 2, 1):
            continue
        worst.sort(key=lambda c: _RANK.get(c, 0))
        entry: dict[str, Any] = {
            "date": day.isoformat(),
            "tmax": _r1(percentile(tmax, 0.5)),
            "tmax_p10": _r1(percentile(tmax, 0.1)),
            "tmax_p90": _r1(percentile(tmax, 0.9)),
            "tmin": _r1(percentile(tmin, 0.5)),
            "tmin_p10": _r1(percentile(tmin, 0.1)),
            "tmin_p90": _r1(percentile(tmin, 0.9)),
            "precip": _r1(percentile(rsum, 0.5)),
            "precip_p90": _r1(percentile(rsum, 0.9)),
            "rain_chance": chance([x >= RAIN_MM for x in rsum]),
            "frost_chance": chance([x < FROST_C for x in tmin]),
            "gust": round(percentile(gmax, 0.5)),
            "gust_p90": round(percentile(gmax, 0.9)),
            "storm_chance": chance([x >= STORM_GUST_KMH for x in gmax]),
            "thunder_chance": chance([x >= THUNDER_CAPE for x in cmax]),
            "snow": _r1(percentile(ssum, 0.5)),
            "snow_chance": chance([x >= SNOW_CM for x in ssum]),
            "sun": _r1(percentile(sunh, 0.5)),
            "sun_p10": _r1(percentile(sunh, 0.1)),
            "sun_p90": _r1(percentile(sunh, 0.9)),
            "slippery_chance": chance(slip),
            "weather_code": worst[len(worst) // 2],
            "spread": _r1(percentile(tmax, 0.9) - percentile(tmax, 0.1)),
        }
        if use_df and len(wmean) >= max(n // 2, 1):
            clear = clear_sky_kwh(latitude, day)
            entry["df_chance"] = chance(
                [
                    w < DUNKELFLAUTE_WIND_KMH and r < DUNKELFLAUTE_SUN_SHARE * clear
                    for w, r in zip(wmean, rad, strict=True)
                ]
            )
            entry["wind100"] = round(percentile(wmean, 0.5))
            entry["sun_share"] = (
                round(100 * percentile(rad, 0.5) / clear) if clear else 0
            )
        days.append(entry)

    series = {
        "temperature": _fan(data.times, temp, TEMPERATURE_STEP_H, _first, 1),
        "precipitation": _fan(data.times, rain, BLOCK_STEP_H, sum, 1),
        "gusts": _fan(data.times, gust, BLOCK_STEP_H, max, 0),
    }

    confident_until: date | None = None
    for entry in days:
        if entry["spread"] >= CONFIDENT_SPREAD_C:
            break
        confident_until = date.fromisoformat(entry["date"])
    first_frost = next(
        (date.fromisoformat(d["date"]) for d in days if d["frost_chance"] >= 50), None
    )
    return PlumeResult(
        members=n,
        days=days,
        series=series,
        confident_until=confident_until,
        first_frost=first_frost,
        dunkelflaute=use_df,
    )
