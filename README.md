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

Note on incomplete packets
-------------------------

If a packet's `payload_len` field declares more bytes than are actually present in the message, the parser treats the packet as incomplete and raises a `ValueError` with a clear message like:

```
incomplete: declared payload_len=100 but only 12 bytes available
```

This prevents the service from generating responses that claim an incorrect payload size.

## Project layout

- `src/heartbeat_service.py`: packet parsing and `handle_heartbeat(packet: bytes) -> bytes`
- `tests/test_heartbeat_service.py`: happy-path unit tests

## Run tests

From the project root directory:

```bash
python -m unittest discover -s tests -v
```

## Run the demo

A small demo simulates a gateway making a single read that may be incomplete. Run:

```bash
python demo/stream_gateway_sim.py
```

Expected output when the gateway gets a partial packet:

```
Gateway error while handling packet: incomplete: declared payload_len=100 but only 12 bytes available
```

This demonstrates the service refusing to generate a response that would claim a payload length inconsistent with the payload bytes included.