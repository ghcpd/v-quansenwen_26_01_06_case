# Session Heartbeat Service (Python)

A minimal Python demo project that simulates a session-based heartbeat service used in distributed systems.

Clients send periodic heartbeat packets to keep sessions alive. The server parses the packet and echoes back the metadata for monitoring.

## Packet format

Each heartbeat packet is a binary message with the following structure:

| session_id_len (1 byte) |
| session_id (N bytes)    |
| payload_len (2 bytes, big-endian) |
| payload (M bytes)       |

- `session_id_len`: length of `session_id` in bytes
- `session_id`: identifies the client session
- `payload_len`: length of `payload` in bytes (big-endian)
- `payload`: optional diagnostic or metadata bytes

The response echoes the same structure. Important behavior:

- The service strictly validates that `payload_len` matches the number of payload bytes present.
- If an incoming packet *declares* more payload bytes than are actually included, the service treats the input as *incomplete* and returns a well-formed error response. The error response preserves `session_id` (when available) and never advertises a `payload_len` that doesn't match the included payload bytes.

## Project layout

- `src/heartbeat_service.py`: packet parsing and `handle_heartbeat(packet: bytes) -> bytes`
- `tests/test_heartbeat_service.py`: happy-path unit tests

## Run tests

From the project root directory:

```bash
python -m unittest discover -s tests -v
```
