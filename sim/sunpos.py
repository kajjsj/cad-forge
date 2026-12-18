"""Solar position (simplified NOAA/Cooper algorithms) — pure math, no deps.

Azimuth is degrees clockwise from north (0 = N, 90 = E, 180 = S),
elevation is degrees above the horizon. Latitude/longitude in degrees,
tz is the local UTC offset in hours for the given clock times.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class SunPos:
    azimuth_deg: float
    elevation_deg: float
    daylight: bool


def _declination(day_of_year: int) -> float:
    return 23.44 * math.sin(math.radians(360.0 / 365.0 * (284 + day_of_year)))


def _equation_of_time_minutes(day_of_year: int) -> float:
    b = math.radians(360.0 / 364.0 * (day_of_year - 81))
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


def sun_position(lat: float, lon: float, day_of_year: int, local_hour: float,
                 tz: float = 0.0) -> SunPos:
    decl = math.radians(_declination(day_of_year))
    lat_r = math.radians(lat)
    solar_time = local_hour + _equation_of_time_minutes(day_of_year) / 60.0 \
        + lon / 15.0 - tz
    hour_angle = math.radians(15.0 * (solar_time - 12.0))
    sin_el = (math.sin(lat_r) * math.sin(decl)
              + math.cos(lat_r) * math.cos(decl) * math.cos(hour_angle))
    el = math.degrees(math.asin(max(-1.0, min(1.0, sin_el))))
    cos_az = (math.sin(decl) - math.sin(lat_r) * sin_el) \
        / max(1e-9, math.cos(lat_r) * math.cos(math.radians(el)))
    az = math.degrees(math.acos(max(-1.0, min(1.0, cos_az))))
    if solar_time > 12.0:
        az = 360.0 - az
    return SunPos(azimuth_deg=az % 360.0, elevation_deg=el, daylight=el > 0.5)


def shadow_hint(elevation_deg: float) -> float:
    """Ground shadow length per unit object height (inf at horizon)."""
    if elevation_deg <= 0.5:
        return float("inf")
    return 1.0 / math.tan(math.radians(elevation_deg))
