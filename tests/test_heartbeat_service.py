import unittest
from pathlib import Path
import sys


# Allow importing from ../src without external tooling.
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from heartbeat_service import handle_heartbeat, parse_heartbeat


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

    def test_parse_heartbeat_raises_on_incomplete_payload(self):
        # Declared payload length is larger than provided bytes -> incomplete
        session_id = b"s"
        payload = b"1234"
        declared = len(payload) + 10
        # build packet with override
        packet = bytes([len(session_id)]) + session_id + bytes([(declared >> 8) & 0xFF, declared & 0xFF]) + payload
        with self.assertRaises(ValueError) as cm:
            parse_heartbeat(packet)
        self.assertIn("incomplete: declared payload_len", str(cm.exception))

    def test_response_uses_actual_payload_length(self):
        # If an internal message claims a larger declared length than the actual
        # payload bytes included, the response must report the actual payload
        # length (so headers match included bytes).
        from heartbeat_service import HeartbeatMessage, build_heartbeat_response

        msg = HeartbeatMessage(session_id=b"s", payload=b"abc", declared_payload_len=100)
        resp = build_heartbeat_response(msg)
        parsed = parse_heartbeat(resp)
        self.assertEqual(parsed.declared_payload_len, len(msg.payload))
        self.assertEqual(parsed.payload, msg.payload)


if __name__ == "__main__":
    unittest.main()
