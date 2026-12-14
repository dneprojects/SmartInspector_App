"""A device once shown to speak eBUS or Habitron keeps counting as such for a while, also when a check hears nothing."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .rules import ha_devices
from .rules.network import NEEDS_PROOF, shown

KEEP_DAYS = 30


class Proven:
    """proven.json in the data folder: address:port -> protocol and the day it was last shown."""

    def __init__(self, data_dir: Path) -> None:
        self.path = data_dir / "proven.json"

    def load(self) -> dict[str, dict[str, str]]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {key: item for key, item in doc.items() if isinstance(item, dict)} if isinstance(doc, dict) else {}

    def apply(self, facts: dict[str, Any], rules: dict[str, Any], now: datetime) -> None:
        """Note what this scan has shown and mark the open ports that were shown before."""
        lan = facts.get("lan")
        if lan is None:
            return
        table = {int(port): name for port, name in rules["control_ports"].items() if name in NEEDS_PROOF}
        ha = ha_devices(facts)
        today = now.date().isoformat()
        oldest = (now - timedelta(days=KEEP_DAYS)).date().isoformat()
        before = self.load()
        known = {key: item for key, item in before.items() if str(item.get("seen", "")) >= oldest}
        for host in lan["hosts"]:
            for port in host["ports"]:
                name = table.get(port["port"])
                if name is None:
                    continue
                key = f"{host['ip']}:{port['port']}"
                if shown(ha.get(host["ip"]), port, name):
                    known[key] = {"kind": name, "seen": today}
                elif (known.get(key) or {}).get("kind") == name:
                    port["remembered"] = True
        if known != before:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(known, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
