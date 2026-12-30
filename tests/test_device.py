import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371.device import Device
from adf4371.freqplan import FreqPlan


class TestDevice(unittest.TestCase):
    def test_dummy_apply(self):
        dev = Device.open("dummy")
        plan = FreqPlan.compute(5e9)
        locked = dev.apply(plan, settle_ms=0)
        self.assertTrue(locked)
        self.assertEqual(dev.read_register(0x10), 0x32)
        self.assertEqual(dev.read_register(0x7C) & 1, 1)
        dev.close()

    def test_set_frequency_context(self):
        with Device.open("dummy") as dev:
            self.assertTrue(dev.set_frequency(5e9, settle_ms=0))


if __name__ == "__main__":
    unittest.main()
