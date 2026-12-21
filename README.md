# Stylus HID Packet Codec

Decode, encode, and calibrate a simple documented 7-byte stylus HID report
format, with a small CLI and pure-Python pressure curves.

**Honest scope:** this is an *example* report format, not a driver for any
specific commercial Bluetooth stylus. It does not do BLE discovery or HID
transport. It is useful as a reference codec/test-harness for stylus report
formats and pressure calibration math.

## Packet format (7 bytes)

| Byte | Meaning |
|---|---|
| 0 | header `0xA0`–`0xA7` |
| 1–2 | pressure, big-endian unsigned 0..65535 |
| 3 | tilt X, signed int8 degrees |
| 4 | tilt Y, signed int8 degrees |
| 5 | buttons: bit0 barrel 1, bit1 barrel 2, bit2 eraser, bit3 hover |
| 6 | checksum: sum of bytes 0–5 mod 256 |

## Usage

```bash
python -m stylus_driver.cli decode --hex $(python -m stylus_driver.cli encode --pressure 2048 --buttons 1)
python -m stylus_driver.cli decode-stream --hex <concatenated hex packets>
python -m stylus_driver.cli curve --gamma 1.5 --max-pressure 4096
```

Requires Python 3.8+; stdlib only (no numpy/click/rich).

## Tests

```bash
python -m unittest discover -s tests -v
```

5 tests cover round-trip encode/decode, rejection of short/corrupt/bad-header
packets, stream decoding with trailing bytes, pressure-curve math and
validation, and all CLI commands.

## License

MIT
