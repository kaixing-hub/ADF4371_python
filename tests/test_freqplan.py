import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371.freqplan import FreqPlan


class TestFreqPlan(unittest.TestCase):
    def test_5ghz_rf8_integer(self):
        p = FreqPlan.compute(5e9)
        self.assertTrue(p.integer_mode)
        self.assertEqual(p.channel, "RF8")
        self.assertEqual(p.int_word, 50)
        self.assertEqual(p.frac1, 0)
        self.assertEqual(p.frac2, 0)
        self.assertEqual(p.divider, 1)
        self.assertEqual(p.div_sel, 0)
        self.assertFalse(p.x2)
        self.assertFalse(p.x4)
        self.assertEqual(p.power_code, 3)
        self.assertAlmostEqual(p.n, 50.0, places=9)

    def test_10ghz_rf16_uses_x2(self):
        p = FreqPlan.compute(10e9, channel="RF16")
        self.assertEqual(p.f_vco_hz, 5e9)
        self.assertTrue(p.x2)
        self.assertFalse(p.x4)
        self.assertEqual(p.int_word, 50)

    def test_20ghz_rf32_uses_x4_and_filter(self):
        p = FreqPlan.compute(20e9, channel="RF32")
        self.assertEqual(p.f_vco_hz, 5e9)
        self.assertTrue(p.x4)
        self.assertEqual(p.x4_filter, 1)
        self.assertEqual(p.x4_bias, 0)

    def test_x4_table_edges(self):
        self.assertEqual(FreqPlan.compute(17.9e9, channel="RF32").x4_filter, 7)
        self.assertEqual(FreqPlan.compute(18.5e9, channel="RF32").x4_filter, 3)
        self.assertEqual(FreqPlan.compute(20.4e9, channel="RF32").x4_filter, 1)
        self.assertEqual(FreqPlan.compute(22e9, channel="RF32").x4_filter, 0)
        self.assertEqual(FreqPlan.compute(27e9, channel="RF32").x4_bias, 1)

    def test_rf8_divider_choice(self):
        p = FreqPlan.compute(1e9, channel="RF8")
        self.assertEqual(p.divider, 4)
        self.assertEqual(p.div_sel, 2)
        self.assertEqual(p.f_vco_hz, 4e9)
        p2 = FreqPlan.compute(62.5e6, channel="RF8")
        self.assertEqual(p2.divider, 64)
        self.assertEqual(p2.div_sel, 6)
        self.assertEqual(p2.f_vco_hz, 4e9)

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            FreqPlan.compute(33e9, channel="RF32")
        with self.assertRaises(ValueError):
            FreqPlan.compute(5e9, channel="RF16")

    def test_pfd_limit(self):
        with self.assertRaises(ValueError):
            FreqPlan.compute(5e9, ref_hz=300e6, r=1)
        p = FreqPlan.compute(5e9, ref_hz=300e6, r=2)
        self.assertAlmostEqual(p.pfd_hz, 150e6)

    def test_integer_mode_rejects_non_integer(self):
        with self.assertRaises(ValueError):
            FreqPlan.compute(5.001e9, integer=True)

    def test_fractional_reconstruction(self):
        p = FreqPlan.compute(5.001e9, integer=False)
        self.assertFalse(p.integer_mode)
        self.assertTrue(p.frac1 > 0 or p.frac2 > 0)
        self.assertAlmostEqual(p.n_reconstructed, p.n, places=9)


if __name__ == "__main__":
    unittest.main()
