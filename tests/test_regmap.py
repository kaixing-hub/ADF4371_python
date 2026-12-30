import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371.registers import REG_MAP


class TestRegMap(unittest.TestCase):
    def test_register_count(self):
        self.assertGreaterEqual(len(REG_MAP.registers), 60)

    def test_output_power_enum(self):
        f = REG_MAP.register(0x25).field("RF_OUT_POWER")
        self.assertEqual(f.offset, 0)
        self.assertEqual(f.width, 2)
        self.assertEqual(f.code_for("+5dBm"), 3)
        self.assertEqual(f.code_for("-4dBm"), 0)
        self.assertEqual(f.label_for(1), "-1dBm")

    def test_div_sel_enum(self):
        f = REG_MAP.register(0x24).field("DIV_SEL")
        self.assertEqual(f.offset, 4)
        self.assertEqual(f.width, 3)
        self.assertEqual(f.code_for("Divide_by_64"), 6)

    def test_frac_slices(self):
        self.assertEqual(REG_MAP.register(0x14).field("FRAC1WORD").width, 8)
        self.assertEqual(REG_MAP.register(0x17).field("FRAC1WORD").offset, 0)
        self.assertEqual(REG_MAP.register(0x17).field("FRAC1WORD").width, 1)
        self.assertEqual(REG_MAP.register(0x17).field("FRAC2WORD").offset, 1)
        self.assertEqual(REG_MAP.register(0x17).field("FRAC2WORD").width, 7)

    def test_lock_readback(self):
        f = REG_MAP.register(0x7C).field("LOCK_DETECT_READBACK")
        self.assertEqual(f.offset, 0)
        self.assertEqual(f.width, 1)


if __name__ == "__main__":
    unittest.main()
