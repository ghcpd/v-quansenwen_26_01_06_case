# REPROT: Heartbeat framing bug — partial reads and response length mismatch

Short summary
-------------
A demo run revealed that the gateway returned a response whose 16-bit `payload_len` header declared more bytes than the response actually contained. A strict downstream parser then raised a `ValueError` and the demo crashed. This report explains how to reproduce, the root cause, and the fix that was applied.

Environment
-----------
- OS: Windows (development workspace)
- No external dependencies
- Project layout (relevant files):
  - `src/heartbeat_service.py`
  - `demo/stream_gateway_sim.py`
  - `tests/test_heartbeat_service.py`

How to reproduce (before the fix)
--------------------------------
1. Run the demo that simulates a partial socket read:

```bash
python demo/stream_gateway_sim.py
```

2. Observed behavior (example):

```
Gateway response bytes: 26
Traceback (most recent call last):
  File "demo/stream_gateway_sim.py", line 91, in <module>
    main()
  File "demo/stream_gateway_sim.py", line 85, in main
    parsed = strict_parse_single_frame(response)
  File "demo/stream_gateway_sim.py", line 62, in strict_parse_single_frame
    raise ValueError(
ValueError: incomplete: declared payload_len=100 but only 12 bytes available
```

Root cause
----------
- `parse_heartbeat(packet)` previously "trusted" the declared `payload_len` and sliced the available bytes to that length even if the bytes were missing.
- `build_heartbeat_response` used the `declared_payload_len` from the parsed message when constructing the response header, instead of the actual payload length.
- In the simulated partial-read scenario, the gateway accepted a truncated packet, echoed the `declared_payload_len` in its response header, but did not include that many payload bytes — causing downstream framing to fail.

Fix implemented
----------------
1. Make parsing strict: `parse_heartbeat` now validates that the declared `payload_len` bytes are actually present and raises a clear `ValueError` when they are not.
   - New error message format: `incomplete: declared payload_len=100 but only 12 bytes available`
2. Make response headers correct: `build_heartbeat_response` now uses `len(message.payload)` when writing the 2-byte `payload_len` field so the header always matches included bytes.
3. Update the demo to handle parse errors gracefully: `demo/stream_gateway_sim.py` catches `ValueError` from `handle_heartbeat` and prints a human-readable message instead of crashing.
4. Add tests:
   - `test_parse_heartbeat_raises_on_incomplete_payload` — ensures incomplete packets raise `ValueError`.
   - `test_response_uses_actual_payload_length` — ensures responses report the actual payload length included.

Files changed
-------------
- `src/heartbeat_service.py` — added validation check in `parse_heartbeat` and use of actual payload length in `build_heartbeat_response`.
- `demo/stream_gateway_sim.py` — added a `try`/`except ValueError` around `handle_heartbeat(partial_read)` and a friendly print message.
- `tests/test_heartbeat_service.py` — added tests for the new behaviors.
- `README.md` — documented the incomplete-packet behavior and demo output.

Verification
------------
- Unit tests:

```bash
python -m unittest discover -s tests -v
```

All tests pass.

- Demo behavior after fix:

```bash
python demo/stream_gateway_sim.py
```

Expected output (partial packet example):

```
Gateway error while handling packet: incomplete: declared payload_len=100 but only 12 bytes available
```

Notes and next steps
--------------------
- The public API `handle_heartbeat(packet: bytes) -> bytes` was preserved unchanged.
- No external dependencies were added.
- Potential follow-ups:
  - Add an optional tolerant parser that returns a partial message instead of raising, if consumers prefer forgiving behavior.
  - Add an integration demo that demonstrates a full (non-truncated) round trip to show successful parsing and echoing.

Prepared by: automated report generator
Date: 2026-01-06
