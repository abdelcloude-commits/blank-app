import unittest
from datetime import datetime, date
from zoneinfo import ZoneInfo
import astro_calc

class TestAstroCalc(unittest.TestCase):

    def test_current_positions(self):
        df_pos, dt_ny = astro_calc.get_current_positions()
        self.assertFalse(df_pos.empty)
        self.assertEqual(len(df_pos), len(astro_calc.BODIES))
        self.assertIsNotNone(dt_ny.tzinfo)

    def test_find_ingresses_sun_2025(self):
        # Sun enters 12 signs each year
        ingresses = astro_calc.find_ingresses(
            ["Soleil"],
            datetime(2025, 1, 1),
            datetime(2025, 12, 31)
        )
        self.assertEqual(len(ingresses), 12)
        for ing in ingresses:
            self.assertEqual(ing["Astre"], "☀️ Soleil")
            self.assertTrue(ing["Date & Heure New York"].endswith("EST") or ing["Date & Heure New York"].endswith("EDT"))

    def test_aries_ingress_0_deg(self):
        # Sun enters Aries around March 20 (Spring Equinox)
        ingresses = astro_calc.find_ingresses(
            ["Soleil"],
            datetime(2025, 1, 1),
            datetime(2025, 12, 31),
            filter_sign_deg=0
        )
        self.assertEqual(len(ingresses), 1)
        sun_aries = ingresses[0]
        self.assertIn("Bélier", sun_aries["Signe Entré"])
        self.assertEqual(sun_aries["_dt_utc"].month, 3)
        self.assertEqual(sun_aries["_dt_utc"].day, 20)

    def test_ny_timezone_dst(self):
        # Verify DST handling: March event is EDT (UTC-4), Jan event is EST (UTC-5)
        ingresses = astro_calc.find_ingresses(
            ["Soleil"],
            datetime(2025, 1, 1),
            datetime(2025, 12, 31)
        )
        jan_event = ingresses[0] # Jan 19 Sun in Aquarius
        mar_event = ingresses[2] # March 20 Sun in Aries

        self.assertIn("EST", jan_event["Date & Heure New York"])
        self.assertIn("EDT", mar_event["Date & Heure New York"])

if __name__ == "__main__":
    unittest.main()
