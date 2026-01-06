# Session Heartbeat Service (Python)

A minimal Python demo project that simulates a session-based heartbeat service used in distributed systems.

Clients send periodic heartbeat packets to keep sessions alive. The server parses the packet and echoes back the metadata for monitoring.

## Packet format

Each heartbeat packet is a binary message with the following structure:

| session_id_len (1 byte) |
| session_id (N bytes)    |
| payload_len (2 bytes)   |
| payload (M bytes)       |

- `session_id_len`: length of `session_id` in bytes (0-255)
- `session_id`: identifies the client session (bytes)
- `payload_len`: length of `payload` in bytes (big-endian, 0-65535)
- `payload`: optional diagnostic or metadata bytes

The response echoes the same structure with the same session_id and payload.

## Project layout

- `src/heartbeat_service.py`: packet parsing and `handle_heartbeat(packet: bytes) -> bytes`
- `tests/test_heartbeat_service.py`: unit tests including edge cases
- `demo/stream_gateway_sim.py`: demonstration of heartbeat exchange

## Run tests

From the project root directory:

```bash
python -m unittest discover -s tests -v
```

## Run demo

From the project root directory:

```bash
python demo/stream_gateway_sim.py
```

The demo simulates a client sending a heartbeat packet and the server responding, printing the details of the exchange.
