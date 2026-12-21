# Changelog

## [2.0.0] - 2026-12-21
- Made packet format explicit (7 bytes with checksum and header range) and
  added `encode_packet`, `decode_stream`, and strict validation errors.
- Rewrote pressure calibration in pure Python (no numpy) with validation,
  min-pressure support, and deadzone helper.
- Rewrote CLI with stdlib argparse: `decode`, `encode`, `decode-stream`,
  `curve`; removed click/rich dependencies.
- Replaced misleading "universal Bluetooth stylus driver" framing with the
  honest scope (example report format codec).
- Added 5 tests covering codec, errors, curves, and CLI.

## [1.0.0] - 2026-12-21
- Initial scaffold.
