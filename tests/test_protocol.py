import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371.protocol import encode_write, encode_read


class TestProtocol(unittest.TestCase):
    def test_write_frame(self):
        self.assertEqual(encode_write(0x25, 0x87), bytes((0x00, 0x25, 0x87)))

    def test_read_frame(self):
        self.assertEqual(encode_read(0x25), bytes((0x80, 0x25, 0x00)))

    def test_bad_values(self):
        with self.assertRaises(ValueError):
            encode_write(0x25, 0x100)


if __name__ == "__main__":
    unittest.main()
