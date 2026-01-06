REPORT
======

Summary
-------
- Fixed parsing/response bugs in `src/heartbeat_service.py` so the service:
  - strictly validates declared `payload_len` against available bytes;
  - never emits a response whose `payload_len` disagrees with the actual
    payload bytes included;
  - preserves the public API `handle_heartbeat(packet: bytes) -> bytes`.
- Added a unit test for the "declared-but-missing" (truncated) payload case.
- Improved the demo `demo/stream_gateway_sim.py` to illustrate the
  incomplete-packet handling and print human-readable output.
- Updated `README.md` and added this `REPORT.md` with verification steps.

Why the change
--------------
- The previous implementation could accept a packet that declared more
  payload bytes than were present and then produce a response that
  advertised a larger payload length than it actually contained. That
  behaviour can break strict downstream framers and is a realistic
  interoperability bug in streaming systems.

What I changed (technical)
--------------------------
- `parse_heartbeat` now raises a clear `ValueError` when the declared
  `payload_len` exceeds the available bytes.
- `handle_heartbeat` catches the "incomplete payload" situation and
  returns a well-formed error response that:
  - preserves the `session_id` when possible;
  - contains a short textual error payload (ASCII) whose length is
    reflected correctly in the response header.
- `build_heartbeat_response` always writes the actual payload length to
  the response frame (no more trusting a previously-declared length).
- Tests: added `test_truncated_payload_is_handled_gracefully` to cover
  the edge case and assert response consistency.

Files modified
--------------
- src/heartbeat_service.py — strict parsing, consistent responses, error handling
- tests/test_heartbeat_service.py — added truncated-payload test
- demo/stream_gateway_sim.py — clearer, human-readable demo output
- README.md — documented behavior and demo instructions
- REPORT.md — this file

Acceptance criteria mapping ✅
-----------------------------
- Unit tests: `python -m unittest discover -s tests -v` — pass (exit code 0).
- Demo: `python demo/stream_gateway_sim.py` — completes successfully and
  prints clear, human-readable output illustrating the incomplete-packet handling.
- Public API `handle_heartbeat(packet: bytes) -> bytes` unchanged.
- Packet format preserved and strictly validated.
- Responses are internally consistent (declared `payload_len` matches actual payload bytes).
- Naming kept realistic and minimal (`session_id`, `heartbeat`, `metadata`).
- Documentation updated and example included in the demo.

How I verified
---------------
1. Ran the unit test suite:
   - `python -m unittest discover -s tests -v`
   - All tests pass.
2. Ran the demo and visually inspected output:
   - `python demo/stream_gateway_sim.py`
   - Confirmed the demo prints an error payload and downstream parser
     successfully parses the response.
3. Reviewed code to ensure `handle_heartbeat` signature and packet
   layout remain unchanged.

How to run (same as README)
---------------------------
- Run tests:

  python -m unittest discover -s tests -v

- Run demo:

  python demo/stream_gateway_sim.py

Notes and potential follow-ups
------------------------------
- The service returns a short textual error payload for incomplete
  inputs; a production system might use structured binary error codes
  instead.
- We intentionally only "salvage" responses when the session_id can be
  extracted; completely malformed frames still raise exceptions.

If you want, I can open a follow-up PR that adds property-based tests
for random/truncated inputs and expands the error-code design.
