# USB Ledger Data Model

The ledger is a normalized inventory graph: devices (physical USB units), ports (serial interfaces), and an index for O(1) lookup. No flat metadata blob; no duplicated USB identity per port.

## Top-level keys

| Key | Type | Description |
|-----|------|-------------|
| `devices` | object | Canonical physical USB devices, keyed by `device_key`. |
| `ports` | object | Serial interfaces, keyed by `port_key`. |
| `index` | object | Lookup map: alias → `device_key` or `port_key`. |

## Devices

One entry per physical USB device. Key = canonical `device_key` (`usb:<vid>:<pid>:<serial>` or `usb:<vid>:<pid>:<id_path>`).

| Field | Type | Description |
|-------|------|-------------|
| `kind` | string | `"usb_device"`. |
| `name` | string | Human-readable name (e.g. manufacturer + product). |
| `identity` | object | `vid`, `pid`, `serial` (optional). |
| `topology` | object | `usb_path` (e.g. `1-3.2`), `id_path` (full physical path). |
| `driver` | string \| null | Driver name. |
| `manufacturer` | string \| null | From udev. |
| `product` | string \| null | From udev. |
| `revision` | string | Device revision. |
| `ports` | string[] | List of `port_key`s belonging to this device. |

Example:

```json
{
  "devices": {
    "usb:2341:0043:A50285BI": {
      "kind": "usb_device",
      "name": "Arduino Uno",
      "identity": {
        "vid": "2341",
        "pid": "0043",
        "serial": "A50285BI"
      },
      "topology": {
        "usb_path": "1-3.2",
        "id_path": "pci-0000:00:14.0-usb-0:3.2:1.0"
      },
      "driver": "cdc_acm",
      "manufacturer": "Arduino SA",
      "product": "Arduino Uno",
      "revision": "0001",
      "ports": ["tty:/dev/ttyACM0"]
    }
  }
}
```

## Ports

One entry per serial interface. Key = `port_key` = `tty:<devnode>` (e.g. `tty:/dev/ttyACM0`).

| Field | Type | Description |
|-------|------|-------------|
| `devnode` | string | Device node (e.g. `/dev/ttyACM0`). |
| `subsystem` | string | `"tty"`. |
| `description` | string | Human-readable description. |
| `symlinks` | object | `by_id`: list of `/dev/serial/by-id/...` paths; `by_path`: list of `/dev/serial/by-path/...` paths. |
| `device` | string | `device_key` of the owning USB device. |

Example:

```json
{
  "ports": {
    "tty:/dev/ttyACM0": {
      "devnode": "/dev/ttyACM0",
      "subsystem": "tty",
      "description": "Arduino Uno",
      "symlinks": {
        "by_id": ["/dev/serial/by-id/usb-Arduino_SA_Arduino_Uno_A50285BI-if00"],
        "by_path": ["/dev/serial/by-path/pci-0000:00:14.0-usb-0:3.2:1.0"]
      },
      "device": "usb:2341:0043:A50285BI"
    }
  }
}
```

## Index

Fast lookups without scanning. Keys are prefixed; values are either a `device_key` or a `port_key`.

| Prefix | Example key | Value | Use case |
|--------|-------------|--------|----------|
| `serial:` | `serial:A50285BI` | `device_key` | Find device by serial number. |
| `devnode:` | `devnode:/dev/ttyACM0` | `port_key` | Find port by device node. |
| `by-id:` | `by-id:usb-Arduino_SA_Arduino_Uno_A50285BI-if00` | `device_key` | Find device by stable by-id symlink name. |
| `by-path:` | `by-path:pci-0000:00:14.0-usb-0:3.2:1.0` | `device_key` | Find device by physical path. |

Example:

```json
{
  "index": {
    "serial:A50285BI": "usb:2341:0043:A50285BI",
    "devnode:/dev/ttyACM0": "tty:/dev/ttyACM0",
    "by-id:usb-Arduino_SA_Arduino_Uno_A50285BI-if00": "usb:2341:0043:A50285BI",
    "by-path:pci-0000:00:14.0-usb-0:3.2:1.0": "usb:2341:0043:A50285BI"
  }
}
```

## Usage patterns

- **Target by serial:** `device_key = inventory["index"]["serial:" + serial]`; then `inventory["devices"][device_key]["ports"]` for port keys.
- **Target by devnode:** `port_key = inventory["index"]["devnode:" + devnode]`; then `inventory["ports"][port_key]["device"]` for the device key.
- **Target by stable symlink:** use `by-id:...` or `by-path:...` to get `device_key`, then resolve ports from `devices[device_key]["ports"]`.
