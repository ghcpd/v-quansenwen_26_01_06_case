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

From the project root run the unit test suite:

```bash
python -m unittest discover -s tests -v
```

## Run the demo

The `demo/stream_gateway_sim.py` script shows a common framing scenario: a gateway
may treat a single socket read as a complete packet while a downstream consumer
frames strictly based on the header's declared payload length. Run the demo with:

```bash
python demo/stream_gateway_sim.py
```

The demo intentionally simulates a partial socket read and demonstrates that the
service responds in a safe and consistent way (responses never claim more
payload bytes than are actually included).

