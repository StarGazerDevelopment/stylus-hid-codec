"""Packet decoding for a simple 7-byte stylus HID report format.

This is a documented *example* report format for a generic 2-channel stylus
(no vendor claim)::

    byte 0: header (0xA0..0xA7 accepted; lower 3 bits ignored)
    byte 1: pressure high byte
    byte 2: pressure low byte   -> pressure = (hi << 8) | lo, 0..65535
    byte 3: tilt X (signed int8, degrees)
    byte 4: tilt Y (signed int8, degrees)
    byte 5: buttons bitfield: bit0 barrel 1, bit1 barrel 2, bit2 eraser, bit3 hover
    byte 6: checksum = (sum of bytes 0..5) & 0xFF

It is not a driver for any specific commercial stylus; real BLE stylus
protocols differ and should be added as separate decoders.
"""

from __future__ import annotations

VALID_HEADER_MIN = 0xA0
VALID_HEADER_MAX = 0xA7
PACKET_LENGTH = 7


def _signed_byte(value):
    return value - 256 if value > 127 else value


def decode_packet(packet_bytes: bytes) -> dict:
    if not isinstance(packet_bytes, (bytes, bytearray)):
        return {"valid": False, "error": "packet must be bytes"}
    if len(packet_bytes) != PACKET_LENGTH:
        return {"valid": False, "error": f"expected {PACKET_LENGTH} bytes, got {len(packet_bytes)}"}
    data = bytes(packet_bytes)
    header = data[0]
    if not (VALID_HEADER_MIN <= header <= VALID_HEADER_MAX):
        return {"valid": False, "error": f"invalid header 0x{header:02X}"}
    expected = sum(data[:6]) & 0xFF
    if data[6] != expected:
        return {
            "valid": False,
            "error": f"checksum mismatch: got 0x{data[6]:02X}, expected 0x{expected:02X}",
        }
    pressure = (data[1] << 8) | data[2]
    tilt_x = _signed_byte(data[3])
    tilt_y = _signed_byte(data[4])
    buttons = data[5]
    return {
        "valid": True,
        "header": header,
        "pressure": pressure,
        "tilt_x": tilt_x,
        "tilt_y": tilt_y,
        "barrel_button_1": bool(buttons & 0x01),
        "barrel_button_2": bool(buttons & 0x02),
        "eraser": bool(buttons & 0x04),
        "hover": bool(buttons & 0x08),
    }


def encode_packet(
    pressure: int,
    tilt_x: int = 0,
    tilt_y: int = 0,
    buttons: int = 0,
    header: int = 0xA0,
) -> bytes:
    """Build a packet in the documented format (used for tests and replay)."""
    if not 0 <= pressure <= 0xFFFF:
        raise ValueError("pressure must be 0..65535")
    if not -128 <= tilt_x <= 127 or not -128 <= tilt_y <= 127:
        raise ValueError("tilt must be -128..127")
    if not 0 <= buttons <= 0xFF:
        raise ValueError("buttons must be a byte")
    if not VALID_HEADER_MIN <= header <= VALID_HEADER_MAX:
        raise ValueError("invalid header")
    body = bytes(
        [
            header,
            (pressure >> 8) & 0xFF,
            pressure & 0xFF,
            tilt_x & 0xFF,
            tilt_y & 0xFF,
            buttons,
        ]
    )
    checksum = sum(body) & 0xFF
    return body + bytes([checksum])


def decode_stream(blob: bytes, offset: int = 0):
    """Decode back-to-back fixed-size packets; returns (packets, trailing_bytes)."""
    packets = []
    if offset:
        blob = blob[offset:]
    usable = len(blob) - (len(blob) % PACKET_LENGTH)
    for i in range(0, usable, PACKET_LENGTH):
        packets.append(decode_packet(blob[i : i + PACKET_LENGTH]))
    return packets, bytes(blob[usable:])
