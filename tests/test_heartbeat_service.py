import unittest
from pathlib import Path
import sys


# Allow importing from ../src without external tooling.
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from heartbeat_service import (
    handle_heartbeat,
    parse_heartbeat,
    HeartbeatMessage,
    build_heartbeat_response,
)


def build_packet(session_id: bytes, payload: bytes) -> bytes:
    if len(session_id) > 255:
        raise ValueError("session_id too long")

    payload_len = len(payload)
    return bytes([len(session_id)]) + session_id + bytes(
        [(payload_len >> 8) & 0xFF, payload_len & 0xFF]
    ) + payload


class TestHeartbeatService(unittest.TestCase):
    def test_handle_heartbeat_echoes_fields(self):
        session_id = b"session-123"
        payload = b"diag=ok;uptime=42"

        packet = build_packet(session_id, payload)
        response = handle_heartbeat(packet)

        parsed = parse_heartbeat(response)
        self.assertEqual(parsed.session_id, session_id)
        self.assertEqual(parsed.payload, payload)
        self.assertEqual(parsed.declared_payload_len, len(payload))

    def test_multiple_sessions(self):
        cases = [
            (b"a", b"ping"),
            (b"client-xyz", b"meta=1"),
            (b"alpha", b""),
        ]

        for session_id, payload in cases:
            packet = build_packet(session_id, payload)
            response = handle_heartbeat(packet)
            parsed = parse_heartbeat(response)
            self.assertEqual(parsed.session_id, session_id)
            self.assertEqual(parsed.payload, payload)

    def test_incomplete_payload_raises(self):
        # Declared payload_len is larger than actual payload bytes -> error
        session_id = b"s"
        payload = b"short"
        declared = len(payload) + 10

        packet = bytes([len(session_id)]) + session_id + bytes(
            [(declared >> 8) & 0xFF, declared & 0xFF]
        ) + payload

        with self.assertRaises(ValueError):
            parse_heartbeat(packet)

        with self.assertRaises(ValueError):
            handle_heartbeat(packet)

    def test_response_uses_actual_payload_len(self):
        # If a message carries a declared_payload_len that differs from
        # the actual payload length, the response must claim the true
        # length matching the actual payload bytes.
        msg = HeartbeatMessage(session_id=b"s", payload=b"abc", declared_payload_len=10)
        resp = build_heartbeat_response(msg)
        parsed = parse_heartbeat(resp)
        self.assertEqual(parsed.payload, b"abc")
        self.assertEqual(parsed.declared_payload_len, 3)


if __name__ == "__main__":
    unittest.main()
