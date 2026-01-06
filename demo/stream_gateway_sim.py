"""Stream framing scenario.

Simulates a gateway that treats a single socket read as a full heartbeat packet.
Then simulates a downstream consumer that frames responses strictly.

Run:
    python demo/stream_gateway_sim.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from heartbeat_service import handle_heartbeat  # noqa: E402


def build_packet(session_id: bytes, payload: bytes, payload_len_override: int | None = None) -> bytes:
    if len(session_id) > 255:
        raise ValueError("session_id too long")

    declared = len(payload) if payload_len_override is None else int(payload_len_override)
    declared &= 0xFFFF

    return bytes([len(session_id)]) + session_id + bytes(
        [(declared >> 8) & 0xFF, declared & 0xFF]
    ) + payload


@dataclass(frozen=True)
class StrictHeartbeat:
    session_id: bytes
    payload: bytes


def strict_parse_single_frame(buffer: bytes) -> StrictHeartbeat:
    """Parse exactly one frame and require that the buffer contains all declared bytes."""

    if len(buffer) < 1:
        raise ValueError("incomplete: missing session_id_len")

    offset = 0
    session_id_len = buffer[offset]
    offset += 1

    if len(buffer) < offset + session_id_len + 2:
        raise ValueError("incomplete: missing session_id or payload_len")

    session_id = buffer[offset : offset + session_id_len]
    offset += session_id_len

    payload_len = (buffer[offset] << 8) | buffer[offset + 1]
    offset += 2

    if len(buffer) < offset + payload_len:
        raise ValueError(
            f"incomplete: declared payload_len={payload_len} but only {len(buffer) - offset} bytes available"
        )

    payload = buffer[offset : offset + payload_len]
    return StrictHeartbeat(session_id=bytes(session_id), payload=bytes(payload))


def main() -> None:
    session_id = b"session-123"
    full_payload = b"X" * 100

    full_packet = build_packet(session_id=session_id, payload=full_payload)

    # Simulate a partial socket read that stops mid-payload.
    partial_read = full_packet[: 1 + len(session_id) + 2 + 12]

    # A naive gateway may treat a single recv() as a complete packet.
    print("--- Full packet path ---")
    try:
        resp = handle_heartbeat(full_packet)
        parsed = strict_parse_single_frame(resp)
        print(f"Full-packet: downstream parsed session_id={parsed.session_id!r}, payload_bytes={len(parsed.payload)}")
    except Exception as e:
        print("Full-packet handling failed:", e)

    print("\n--- Partial-read path ---")
    try:
        response = handle_heartbeat(partial_read)
        # If we get a response, try to parse it strictly.
        parsed = strict_parse_single_frame(response)
        print(f"Partial-read: downstream parsed session_id={parsed.session_id!r}, payload_bytes={len(parsed.payload)}")
    except ValueError as e:
        print("Partial-read: detected incomplete input (no response sent).", str(e))
    except Exception as e:
        print("Partial-read: unexpected error:", e)


if __name__ == "__main__":
    main()
