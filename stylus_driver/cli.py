"""CLI for the example stylus packet decoder and pressure calibration."""
from __future__ import annotations

import argparse
import json
import sys

from stylus_driver.calibration import apply_pressure_curve, deadzone
from stylus_driver.decoder import decode_packet, decode_stream, encode_packet


def _parse_hex(text):
    cleaned = text.replace("0x", "").replace(",", "").replace(" ", "").strip()
    if len(cleaned) % 2 != 0:
        raise ValueError("hex string must have an even number of digits")
    return bytes.fromhex(cleaned)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="stylus-driver",
        description="Decode example stylus HID packets and inspect pressure curves.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_decode = sub.add_parser("decode", help="Decode a hex packet")
    p_decode.add_argument("--hex", required=True, help="7-byte hex packet, e.g. a0080000000133")
    p_decode.add_argument("--gamma", type=float, default=1.0)
    p_decode.add_argument("--max-pressure", type=int, default=65535)

    p_make = sub.add_parser("encode", help="Build a packet from fields")
    p_make.add_argument("--pressure", type=int, required=True, help="0..65535")
    p_make.add_argument("--tilt-x", type=int, default=0)
    p_make.add_argument("--tilt-y", type=int, default=0)
    p_make.add_argument("--buttons", type=int, default=0)

    p_stream = sub.add_parser("decode-stream", help="Decode concatenated packets from a hex blob")
    p_stream.add_argument("--hex", required=True)

    p_curve = sub.add_parser("curve", help="Print a pressure curve table")
    p_curve.add_argument("--gamma", type=float, default=1.0)
    p_curve.add_argument("--max-pressure", type=int, default=4096)
    p_curve.add_argument("--json", action="store_true")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "decode":
            packet = _parse_hex(args.hex)
            result = decode_packet(packet)
            if result.get("valid"):
                result["calibrated_pressure"] = apply_pressure_curve(
                    deadzone(result["pressure"]), args.max_pressure, args.gamma
                )
            print(json.dumps(result, indent=2))
            return 0 if result.get("valid") else 2
        if args.command == "encode":
            print(encode_packet(args.pressure, args.tilt_x, args.tilt_y, args.buttons).hex())
            return 0
        if args.command == "decode-stream":
            packets, trailing = decode_stream(_parse_hex(args.hex))
            print(json.dumps({"packets": packets, "trailing_bytes": trailing.hex()}, indent=2))
            return 0
        if args.command == "curve":
            values = [0, 256, 512, 1024, 2048, 3072, 4096]
            rows = [
                {"raw": v, "mapped": apply_pressure_curve(v, args.max_pressure, args.gamma)}
                for v in values
            ]
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                print("raw -> mapped")
                for row in rows:
                    print(f"{row['raw']:5d} -> {row['mapped']:5d}")
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
