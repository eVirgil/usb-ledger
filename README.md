# USB Ledger

USB Ledger is a **Linux-native USB & serial device enumeration tool** for Brogrammer.  
It discovers all USB-backed serial ports (e.g. `/dev/ttyACM0`, `/dev/ttyUSB0`), maps each
to its underlying physical USB device, and produces a **stable, canonical inventory**
for safe orchestration and automation.

Key properties:

- Uses **udev (pyudev)** as the single source of truth.
- **No probing / handshakes** – never talks to devices to guess what they are.
- **No reliance on `/dev/ttyUSB#` ordering**.
- Groups **multi-port devices** under one physical USB device.
- Provides a normalized graph: `devices`, `ports`, `index`.

## API surface

The public API is intentionally small:

- `enumerate_ledger()` → returns the inventory dict:
  - `{\"devices\": {...}, \"ports\": {...}, \"index\": {...}}`
- `get_ledger_json(indent: int = 2)` → returns the same structure as JSON text.

See the module docstring in `enumerate.py` for implementation details.

## Documentation

Additional documentation for this component lives under `docs/`:

- `docs/README.md` – high-level overview and quick start.
- `docs/DATA_MODEL.md` – detailed schema, examples, and lookup patterns.

These docs are written to support:

- Deterministic flashing and targeting.
- Remote orchestration safety.
- Stable device inventory and fleet analytics.
- Physical topology awareness and debugging dashboards.

