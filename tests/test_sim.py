import math
import unittest

from sim.sunpos import shadow_hint, sun_position
from sim.sunstudy import parse_date, parse_hours


class TestSunPos(unittest.TestCase):
    def test_equinox_noon_at_equator_overhead(self):
        s = sun_position(0.0, 0.0, 80, 12.0)
        self.assertAlmostEqual(s.elevation_deg, 90.0, delta=6.0)

    def test_northern_summer_noon_south_facing(self):
        s = sun_position(40.0, 0.0, 172, 12.0)
        self.assertGreater(s.elevation_deg, 60.0)
        self.assertAlmostEqual(s.azimuth_deg, 180.0, delta=15.0)

    def test_morning_east_evening_west(self):
        am = sun_position(40.0, 0.0, 172, 8.0)
        pm = sun_position(40.0, 0.0, 172, 17.0)
        self.assertTrue(am.daylight and pm.daylight)
        self.assertLess(am.azimuth_deg, 135.0)
        self.assertGreater(pm.azimuth_deg, 225.0)

    def test_polar_winter_night(self):
        s = sun_position(78.0, 15.0, 15, 12.0)
        self.assertFalse(s.daylight)

    def test_lon_shifts_solar_noon(self):
        west = sun_position(40.0, 30.0, 172, 12.0)
        self.assertLess(west.elevation_deg, 80.0)

    def test_shadow_hint(self):
        self.assertAlmostEqual(shadow_hint(45.0), 1.0, delta=0.01)
        self.assertEqual(shadow_hint(0.1), float("inf"))


class TestParsing(unittest.TestCase):
    def test_parse_date(self):
        self.assertEqual(parse_date("06-21"), 172)
        self.assertEqual(parse_date("2026-06-21"), 172)
        self.assertEqual(parse_date("12-31"), 365)

    def test_parse_hours(self):
        self.assertEqual(parse_hours("8-12", 2.0), [8.0, 10.0, 12.0])
        self.assertEqual(parse_hours("8,12,17", 2.0), [8.0, 12.0, 17.0])


if __name__ == "__main__":
    unittest.main()
