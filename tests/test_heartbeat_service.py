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


if __name__ == "__main__":
    unittest.main()
