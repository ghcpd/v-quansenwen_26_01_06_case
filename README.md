# Session Heartbeat Service (Python)

A minimal Python demo project that simulates a session-based heartbeat service used in distributed systems.

Clients send periodic heartbeat packets to keep sessions alive. The server parses the packet and echoes back the metadata for monitoring.

## Packet format

Each heartbeat packet is a binary message with the following structure:

| session_id_len (1 byte) |
| session_id (N bytes)    |
| payload_len (2 bytes)   |
| payload (M bytes)       |

- `session_id_len`: length of `session_id` in bytes
- `session_id`: identifies the client session
- `payload_len`: length of `payload` in bytes (big-endian)
- `payload`: optional diagnostic or metadata bytes

The response echoes the same structure.

## Project layout

- `src/heartbeat_service.py`: packet parsing and `handle_heartbeat(packet: bytes) -> bytes`
- `tests/test_heartbeat_service.py`: happy-path unit tests

## Run tests

From the project root directory:

```bash
python -m unittest discover -s tests -v
```

## Run demo

The `demo/stream_gateway_sim.py` script demonstrates two scenarios:

- handling a full, well-formed packet (should parse and echo cleanly)
- handling a partial socket read where the declared `payload_len` is larger than the bytes present (the library treats this as an incomplete packet and will raise a `ValueError` — the demo shows how a gateway can detect and report this gracefully)

Run it with:

```bash
python demo/stream_gateway_sim.py
```
