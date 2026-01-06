Report — Session Heartbeat Service

Summary
-------
This change makes parsing and response generation robust when a heartbeat header
declares more payload bytes than are actually present in the input. Instead of
producing inconsistent responses, the parser now treats such inputs as
truncated in a controlled way: the returned message contains only the available
payload bytes and the declared payload length is adjusted to match the bytes
included in the response.

What I changed
--------------
- src/heartbeat_service.py
  - The `parse_heartbeat` function now detects when `payload_len` is larger than
    the available bytes and truncates the payload to the actual available size.
    The returned `HeartbeatMessage.declared_payload_len` reflects the actual
    included payload length. This prevents building responses that claim a
    different payload length than the bytes they contain.
- tests/test_heartbeat_service.py
  - Added `test_truncated_payload_is_handled` to verify a partial socket-read
    scenario: the response echoes only the present payload bytes and the
    response header's length matches the included bytes.
- README.md
  - Added instructions to run the demo and clarified the behavior for
    truncated inputs.

Why
---
A naive gateway that echoes the parsed message could reply with a header that
claims a larger payload length than it actually attached. A downstream strict
framer would then reject such responses or raise runtime errors. The fix keeps
behavior predictable and safe while preserving the public API
`handle_heartbeat(packet: bytes) -> bytes` and the original packet format.

Verification
------------
- Unit tests:
  - Command: `python -m unittest discover -s tests -v`
  - Result: 3 tests ran, all OK (exit code 0).
- Demo:
  - Command: `python demo/stream_gateway_sim.py`
  - Output (example):
    - `Gateway response bytes: 13`
    - `Downstream parsed session_id: b'session-123'`
    - `Downstream parsed payload bytes: 12`
  - The demo now completes successfully and shows a consistent response where
    the declared payload length equals the actual bytes present.

Notes
-----
- The public API and packet format remain unchanged.
- No external dependencies were added.
