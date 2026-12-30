import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371.freqplan import FreqPlan
from adf4371.register_builder import build_registers, write_sequence
from adf4371.registers import REG_MAP


class TestBuilder(unittest.TestCase):
    def test_5ghz_registers(self):
        regs = build_registers(FreqPlan.compute(5e9))
        self.assertEqual(regs[0x00], 0x18)
        self.assertEqual(regs[0x01], 0x00)
        self.assertEqual(regs[0x10], 0x32)
        self.assertEqual(regs[0x11], 0x00)
        self.assertEqual(regs[0x1F], 0x01)
        self.assertEqual(regs[0x24], 0x80)
        self.assertEqual(regs[0x25], 0x87)
        self.assertEqual(regs[0x20], 0x1C)

    def test_5ghz_fields(self):
        regs = build_registers(FreqPlan.compute(5e9))
        self.assertEqual(REG_MAP.register(0x25).get_field(regs[0x25], "RF_OUT_POWER"), 3)
        self.assertEqual(REG_MAP.register(0x25).get_field(regs[0x25], "RF_EN"), 1)
        self.assertEqual(REG_MAP.register(0x25).get_field(regs[0x25], "X2_EN"), 0)
        self.assertEqual(REG_MAP.register(0x25).get_field(regs[0x25], "X4_EN"), 0)
        self.assertEqual(REG_MAP.register(0x25).get_field(regs[0x25], "MUTE_LD"), 1)
        self.assertEqual(REG_MAP.register(0x20).get_field(regs[0x20], "MUXOUT"), 1)

    def test_rf32_registers(self):
        regs = build_registers(FreqPlan.compute(20e9, channel="RF32"))
        r25 = REG_MAP.register(0x25)
        self.assertEqual(r25.get_field(regs[0x25], "X4_EN"), 1)
        self.assertEqual(r25.get_field(regs[0x25], "X2_EN"), 0)
        r71 = REG_MAP.register(0x71)
        self.assertEqual(r71.get_field(regs[0x71], "BAND_SEL_X4"), 1)
        self.assertEqual(r71.get_field(regs[0x71], "BIAS_X4"), 0)

    def test_write_sequence(self):
        regs = build_registers(FreqPlan.compute(5e9))
        seq = write_sequence(regs)
        addrs = [a for a, _ in seq]
        self.assertNotIn(0x7C, addrs)
        self.assertIn(0x10, addrs)
        self.assertIn(0x25, addrs)
        self.assertEqual(addrs, sorted(addrs))


if __name__ == "__main__":
    unittest.main()
