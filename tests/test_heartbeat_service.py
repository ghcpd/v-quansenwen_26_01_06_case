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

    def test_truncated_payload_is_handled(self):
        """If the declared payload length is larger than the bytes provided,
        the implementation should treat the input as truncated and not claim a
        larger payload in responses.
        """

        session_id = b"session-123"
        full_payload = b"X" * 100

        full_packet = build_packet(session_id, full_payload)

        # Simulate a partial read that stops after 12 payload bytes.
        partial = full_packet[: 1 + len(session_id) + 2 + 12]

        response = handle_heartbeat(partial)
        parsed = parse_heartbeat(response)

        # The response must not claim more payload bytes than are present.
        self.assertEqual(parsed.session_id, session_id)
        self.assertEqual(parsed.payload, partial[-12:])
        self.assertEqual(parsed.declared_payload_len, len(parsed.payload))


if __name__ == "__main__":
    unittest.main()
