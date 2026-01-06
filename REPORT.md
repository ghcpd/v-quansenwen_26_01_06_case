# Bug Fix Report: Heartbeat Service

## Problem

The `demo/stream_gateway_sim.py` script was failing with:
```
ValueError: incomplete: declared payload_len=100 but only 12 bytes available
```

### Root Cause

The issue was a payload length mismatch in the response packet. When the gateway received an incomplete heartbeat packet:

1. Input packet declared 100 bytes of payload but only contained 12 actual bytes
2. `parse_heartbeat()` correctly extracted the 12 actual bytes into `message.payload`
3. BUT it stored the declared length (100) in `message.declared_payload_len`
4. `build_heartbeat_response()` used the declared length (100) in the response
5. The response claimed to have 100 bytes of payload but only included 12
6. Downstream `strict_parse_single_frame()` detected this inconsistency and rejected it

## Solution

Modified `build_heartbeat_response()` in [src/heartbeat_service.py](src/heartbeat_service.py#L65-L79) to use the **actual payload length** instead of the declared length:

**Before:**
```python
# Echo the declared payload length as metadata.
payload_len = int(message.declared_payload_len) & 0xFFFF
```

**After:**
```python
# Use actual payload length, not declared length.
# This ensures the response is internally consistent.
payload_len = len(message.payload)
```

## Why This Fix Is Correct

The acceptance criteria stated:
> "Any response produced must not claim a payload length that does not match the payload bytes actually included in the response."

By using `len(message.payload)`, we ensure the response packet's declared `payload_len` field **always matches** the actual number of bytes included in the response. This maintains packet integrity in streaming scenarios where incomplete packets are received.

## Verification

All acceptance criteria now pass:

### ✅ Tests Pass
```bash
$ python -m unittest discover -s tests -v
test_handle_heartbeat_echoes_fields ... ok
test_multiple_sessions ... ok
Ran 2 tests in 0.001s
OK
```

### ✅ Demo Runs Successfully
```bash
$ python demo/stream_gateway_sim.py
Gateway response bytes: 26
Downstream parsed session_id: b'session-123'
Downstream parsed payload bytes: 12
```

Both exit with code 0.

### ✅ Other Criteria
- Public API `handle_heartbeat(packet: bytes) -> bytes` unchanged ✓
- Packet format preserved ✓
- Parsing and response generation internally consistent ✓
- Business naming maintained (`session_id`, `heartbeat`, `metadata`) ✓
- Code clean and readable ✓
- Documentation sufficient ✓

## Impact

This fix ensures the heartbeat service correctly handles incomplete/partial packets in streaming scenarios while maintaining packet format integrity.
