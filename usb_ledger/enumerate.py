from __future__ import annotations

import json
import os
import platform
from typing import Any, Dict, Optional, Tuple


def _empty_inventory() -> Dict[str, Dict[str, Any]]:
    return {"devices": {}, "ports": {}, "index": {}}


def _is_linux() -> bool:
    return platform.system() == "Linux"


def _build_device_key(vid: str, pid: str, serial: Optional[str], id_path: str) -> str:
    vid = vid.lower()
    pid = pid.lower()
    if serial:
        return f"usb:{vid}:{pid}:{serial}"
    return f"usb:{vid}:{pid}:{id_path}"


def _collect_symlinks_for_devnode(devnode: str) -> Tuple[list[str], list[str]]:
    by_id: list[str] = []
    by_path: list[str] = []

    def _scan_dir(root: str, bucket: list[str]) -> None:
        if not os.path.isdir(root):
            return
        try:
            for name in os.listdir(root):
                full = os.path.join(root, name)
                try:
                    target = os.path.realpath(full)
                except OSError:
                    continue
                if target == devnode:
                    bucket.append(full)
        except OSError:
            return

    _scan_dir("/dev/serial/by-id", by_id)
    _scan_dir("/dev/serial/by-path", by_path)
    return by_id, by_path


def enumerate_ledger() -> Dict[str, Dict[str, Any]]:
    """Enumerate USB-backed serial devices using udev as source of truth."""
    if not _is_linux():
        return _empty_inventory()

    try:
        import pyudev  # type: ignore[import]
    except Exception:
        return _empty_inventory()

    context = pyudev.Context()

    devices: Dict[str, Dict[str, Any]] = {}
    ports: Dict[str, Dict[str, Any]] = {}
    index: Dict[str, str] = {}

    for tty_dev in context.list_devices(subsystem="tty"):
        devnode = getattr(tty_dev, "device_node", None) or tty_dev.get("DEVNAME")
        if not devnode or not devnode.startswith("/dev/tty"):
            continue

        usb_dev = None
        for ancestor in tty_dev.ancestors:
            vid = ancestor.get("ID_VENDOR_ID")
            pid = ancestor.get("ID_MODEL_ID")
            if vid and pid:
                usb_dev = ancestor
                break
        if usb_dev is None:
            continue

        vid = usb_dev.get("ID_VENDOR_ID")
        pid = usb_dev.get("ID_MODEL_ID")
        if not vid or not pid:
            continue

        serial = (
            usb_dev.get("ID_SERIAL_SHORT")
            or usb_dev.get("ID_SERIAL")
            or None
        )
        id_path = usb_dev.get("ID_PATH") or ""
        if not id_path:
            # Fall back to sys_name as a stable per-machine identifier
            id_path = getattr(usb_dev, "sys_name", "")
        if not id_path:
            # Without serial or path we cannot build a stable key
            if not serial:
                continue

        device_key = _build_device_key(vid, pid, serial, id_path)

        manufacturer = (
            usb_dev.get("ID_VENDOR_FROM_DATABASE")
            or usb_dev.get("ID_VENDOR")
        )
        product = (
            usb_dev.get("ID_MODEL_FROM_DATABASE")
            or usb_dev.get("ID_MODEL")
        )
        revision = usb_dev.get("ID_REVISION") or ""
        usb_path = getattr(usb_dev, "sys_name", "")
        driver = getattr(usb_dev, "driver", None)

        name_parts = [p for p in [manufacturer, product] if p]
        name = " ".join(name_parts) if name_parts else product or ""

        if device_key not in devices:
            devices[device_key] = {
                "kind": "usb_device",
                "name": name,
                "identity": {
                    "vid": vid.lower(),
                    "pid": pid.lower(),
                    "serial": serial,
                },
                "topology": {
                    "usb_path": usb_path,
                    "id_path": id_path,
                },
                "driver": driver,
                "manufacturer": manufacturer,
                "product": product,
                "revision": revision,
                "ports": [],
            }

        port_key = f"tty:{devnode}"
        if port_key in ports:
            continue

        by_id, by_path = _collect_symlinks_for_devnode(devnode)

        ports[port_key] = {
            "devnode": devnode,
            "subsystem": "tty",
            "description": name or product or "",
            "symlinks": {
                "by_id": by_id,
                "by_path": by_path,
            },
            "device": device_key,
        }

        devices[device_key]["ports"].append(port_key)

        index[f"devnode:{devnode}"] = port_key
        if serial:
            index.setdefault(f"serial:{serial}", device_key)
        for path in by_id:
            index[f"by-id:{os.path.basename(path)}"] = device_key
        for path in by_path:
            index[f"by-path:{os.path.basename(path)}"] = device_key

    return {"devices": devices, "ports": ports, "index": index}


def get_ledger_json(indent: int = 2) -> str:
    """Return the USB ledger as a JSON string."""
    return json.dumps(enumerate_ledger(), indent=indent, sort_keys=True)

