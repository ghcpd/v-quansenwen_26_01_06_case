"""Session Heartbeat Service

Implements parsing and response generation for a simple binary heartbeat packet.

Packet format:

| session_id_len (1 byte) |
| session_id (N bytes)    |
| payload_len (2 bytes)   |
| payload (M bytes)       |

The response echoes back the same structure.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HeartbeatMessage:
    session_id: bytes
    payload: bytes
    declared_payload_len: int


def _read_u8(buffer: bytes, offset: int) -> tuple[int, int]:
    return buffer[offset], offset + 1


def _read_u16_be(buffer: bytes, offset: int) -> tuple[int, int]:
    value = (buffer[offset] << 8) | buffer[offset + 1]
    return value, offset + 2


def parse_heartbeat(packet: bytes) -> HeartbeatMessage:
    """Parse a heartbeat packet into a structured message."""

    if not isinstance(packet, (bytes, bytearray)):
        raise TypeError("packet must be bytes")

    # Minimal sanity checks for normal usage.
    if len(packet) < 1:
        raise ValueError("packet too short")

    offset = 0
    session_id_len, offset = _read_u8(packet, offset)

    if len(packet) < offset + session_id_len + 2:
        raise ValueError("packet too short for session_id and payload_len")

    session_id = packet[offset : offset + session_id_len]
    offset += session_id_len

    payload_len, offset = _read_u16_be(packet, offset)

    # Validate that the declared payload length is actually available.
    if len(packet) < offset + payload_len:
        available = len(packet) - offset
        raise ValueError(
            f"incomplete: declared payload_len={payload_len} but only {available} bytes available"
        )

    payload = packet[offset : offset + payload_len]

    return HeartbeatMessage(
        session_id=bytes(session_id),
        payload=bytes(payload),
        declared_payload_len=payload_len,
    )


def build_heartbeat_response(message: HeartbeatMessage) -> bytes:
    """Build a heartbeat response packet that echoes session_id and payload."""

    if len(message.session_id) > 255:
        raise ValueError("session_id too long")

    session_id_len = len(message.session_id)

    # Use the actual payload bytes length for the response metadata so the
    # response header always matches the number of payload bytes included.
    payload_len = len(message.payload) & 0xFFFF

    return bytes(
        [session_id_len]
        + list(message.session_id)
        + [(payload_len >> 8) & 0xFF, payload_len & 0xFF]
    ) + message.payload


def handle_heartbeat(packet: bytes) -> bytes:
    """Handle an incoming heartbeat packet and return a response packet."""

    message = parse_heartbeat(packet)
    return build_heartbeat_response(message)
