# USB Ledger

Linux-native device enumeration for USB-backed serial ports. Uses udev as the single source of truth; no probing or handshakes. Output is a normalized inventory (devices, ports, index) with stable, canonical keys so targeting and orchestration remain deterministic across reboots and re-plugs.

## Platform

- **Linux only.** On other platforms the API returns an empty inventory `{"devices": {}, "ports": {}, "index": {}}`.
- **Dependencies:** `pyudev` (required on Linux). No reliance on port ordering or `/dev/ttyUSB*` indices.

## Quick start

```python
from brogram_tools.usb_ledger import enumerate_ledger, get_ledger_json

inventory = enumerate_ledger()
# inventory["devices"], inventory["ports"], inventory["index"]

print(get_ledger_json())  # Pretty-printed JSON
```

## Output shape

Single JSON object:

```json
{
  "devices": { ... },
  "ports": { ... },
  "index": { ... }
}
```

- **devices** — One object per physical USB device, keyed by canonical `device_key`.
- **ports** — One object per serial interface (TTY), keyed by `port_key` (`tty:/dev/ttyACM0`).
- **index** — O(1) lookups: `serial:...`, `devnode:...`, `by-id:...`, `by-path:...` to device or port keys.

## Identity rules

Canonical `device_key` (globally unique per machine):

1. `usb:<vid>:<pid>:<serial>` if the device has a serial.
2. Else `usb:<vid>:<pid>:<id_path>` (physical topology).
3. Never key by VID:PID alone or by `/dev/tty*` alone.

Port key is always `tty:<devnode>` (e.g. `tty:/dev/ttyACM0`).

## Data model

See [DATA_MODEL.md](DATA_MODEL.md) for the full schema, examples, and index usage.

## API

| Function | Description |
|----------|-------------|
| `enumerate_ledger()` | Returns the full inventory dict `{"devices", "ports", "index"}`. |
| `get_ledger_json(indent=2)` | Returns the same inventory as a JSON string. |

## Behavior

- Enumerates only USB-backed TTYs (parent chain must expose `ID_VENDOR_ID` / `ID_MODEL_ID`).
- Groups multiple TTY interfaces under one physical device.
- Handles devices without serial numbers (uses `id_path` in the key).
- Stable across reboot, port reordering, and unplug/replug; tolerates multiple devices with the same VID/PID.

## Non-goals

- No handshake or probe commands.
- No device-type inference from VID/PID only.
- No reliance on `/dev/ttyUSB#` ordering.
