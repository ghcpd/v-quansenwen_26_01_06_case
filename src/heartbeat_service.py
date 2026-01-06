"""Session Heartbeat Service

Implements parsing and response generation for a simple binary heartbeat packet.

Packet format (bytes):

| session_id_len (1) | session_id (N) | payload_len (2, big-endian) | payload (M) |

The response echoes the same structure. When an incoming packet declares more
payload bytes than are present, the service treats the input as
"incomplete" and returns a well-formed error response that preserves the
`session_id` (when available) and never advertises a payload length that
doesn't match the actual bytes included in the response.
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
    """Parse a heartbeat packet into a structured message.

    Raises ValueError for malformed or incomplete packets. For the
    "declared-but-missing-payload" case the function raises a ValueError
    describing the mismatch so callers may choose how to respond.
    """

    if not isinstance(packet, (bytes, bytearray)):
        raise TypeError("packet must be bytes")

    if len(packet) < 1:
        raise ValueError("packet too short: missing session_id_len")

    offset = 0
    session_id_len, offset = _read_u8(packet, offset)

    if len(packet) < offset + session_id_len + 2:
        raise ValueError("packet too short for session_id and payload_len")

    session_id = packet[offset : offset + session_id_len]
    offset += session_id_len

    payload_len, offset = _read_u16_be(packet, offset)

    # If the declared payload length exceeds the available bytes, treat as
    # an incomplete packet and surface a clear error to the caller.
    available = len(packet) - offset
    if payload_len > available:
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
    """Build a heartbeat response packet that echoes session_id and payload.

    IMPORTANT: the 2-byte `payload_len` written into the response always
    reflects the actual number of payload bytes included in the returned
    packet (no mismatches allowed).
    """

    if len(message.session_id) > 255:
        raise ValueError("session_id too long")

    session_id_len = len(message.session_id)

    # Always use the actual payload length for the response frame.
    payload_len = len(message.payload) & 0xFFFF

    return (
        bytes([session_id_len])
        + bytes(message.session_id)
        + bytes([(payload_len >> 8) & 0xFF, payload_len & 0xFF])
        + bytes(message.payload)
    )


def handle_heartbeat(packet: bytes) -> bytes:
    """Handle an incoming heartbeat packet and return a response packet.

    - For well-formed packets: echo back the same `session_id` and `payload`.
    - For packets that declare more payload bytes than present: return a
      well-formed error response that preserves `session_id` (when
      available) and contains a short textual `payload` describing the
      problem. The response will always be internally consistent (the
      `payload_len` matches the actual payload length).

    The public API (name and signature) is preserved.
    """

    try:
        msg = parse_heartbeat(packet)
    except ValueError as exc:
        # Only handle the "incomplete payload" case here; re-raise other
        # malformations (e.g. completely missing session_id_len).
        text = str(exc)
        if not text.startswith("incomplete:"):
            raise

        # Try to salvage the session_id so the response can be correlated
        # by the caller. If session_id is not present, return an empty
        # but well-formed error frame (session_id_len==0).
        try:
            if len(packet) < 1:
                raise IndexError
            off = 0
            sid_len = packet[off]
            off += 1
            if len(packet) < off + sid_len:
                raise IndexError
            session_id = bytes(packet[off : off + sid_len])
        except Exception:
            session_id = b""

        err_payload = f"ERR: {text}".encode("ascii", "replace")
        resp = HeartbeatMessage(
            session_id=session_id,
            payload=err_payload,
            declared_payload_len=len(err_payload),
        )
        return build_heartbeat_response(resp)

    # Normal, happy-path response: echo back the received payload. The
    # builder will ensure the response's length fields are consistent.
    return build_heartbeat_response(msg)

