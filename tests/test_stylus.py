import io
import json
import unittest
from contextlib import redirect_stdout

from stylus_driver.calibration import apply_pressure_curve, deadzone
from stylus_driver.cli import main
from stylus_driver.decoder import decode_packet, decode_stream, encode_packet


class TestStylusDecoder(unittest.TestCase):
    def test_encode_decode_round_trip(self):
        packet = encode_packet(pressure=0x0800, tilt_x=-5, tilt_y=12, buttons=0x05)
        self.assertEqual(len(packet), 7)
        decoded = decode_packet(packet)
        self.assertTrue(decoded["valid"])
        self.assertEqual(decoded["pressure"], 0x0800)
        self.assertEqual(decoded["tilt_x"], -5)
        self.assertEqual(decoded["tilt_y"], 12)
        self.assertTrue(decoded["barrel_button_1"])
        self.assertFalse(decoded["barrel_button_2"])
        self.assertTrue(decoded["eraser"])

    def test_bad_packets_rejected(self):
        packet = encode_packet(100, buttons=1, header=0xA0)
        self.assertFalse(decode_packet(packet[:-1])["valid"])
        corrupted = bytearray(packet)
        corrupted[6] ^= 0xFF
        res = decode_packet(bytes(corrupted))
        self.assertFalse(res["valid"])
        self.assertIn("checksum", res["error"])
        bad_header = encode_packet(100, header=0xA7)
        invalid_header = bytes([0x10]) + bad_header[1:6] + bytes([sum(bad_header[:1]) & 0xFF])
        self.assertFalse(decode_packet(invalid_header)["valid"])
        self.assertFalse(decode_packet("not bytes")["valid"])

    def test_stream_decoding_leaves_trailing(self):
        blob = encode_packet(1) + encode_packet(2) + b"\xab"
        packets, trailing = decode_stream(blob)
        self.assertEqual([p["pressure"] for p in packets], [1, 2])
        self.assertEqual(trailing, b"\xab")

    def test_pressure_curve(self):
        self.assertEqual(apply_pressure_curve(2048, 4096, 1.0), 2048)
        self.assertEqual(apply_pressure_curve(0, 4096, 1.0), 0)
        self.assertEqual(apply_pressure_curve(99999, 4096, 1.0), 4096)
        self.assertLess(apply_pressure_curve(1024, 4096, 2.0), 1024)
        self.assertGreater(apply_pressure_curve(1024, 4096, 0.5), 1024)
        self.assertEqual(deadzone(10, 20), 0)
        self.assertEqual(deadzone(25, 20), 25)
        with self.assertRaises(ValueError):
            apply_pressure_curve(10, 0, 1.0)
        with self.assertRaises(ValueError):
            apply_pressure_curve(10, 100, 0)

    def test_cli_decode_encode_curve(self):
        packet = encode_packet(2048, buttons=1)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["decode", "--hex", packet.hex()])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertTrue(out["valid"])
        self.assertEqual(out["pressure"], 2048)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["encode", "--pressure", "2048", "--buttons", "1"])
        self.assertEqual(rc, 0)
        self.assertEqual(buf.getvalue().strip(), packet.hex())

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["curve", "--gamma", "1.5", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(len(json.loads(buf.getvalue())), 7)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["decode", "--hex", "00"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
