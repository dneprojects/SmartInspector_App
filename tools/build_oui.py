"""Build the vendor table of the app from the public registry of the IEEE.

    python tools/build_oui.py oui.csv

oui.csv: https://standards-oui.ieee.org/oui/oui.csv (registry MA-L). The result is
smart_inspector/smart_inspector/oui_data/oui.tsv.gz: one line per block, "AABBCC<tab>name", sorted.
"""

from __future__ import annotations

import csv
import gzip
import io
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "smart_inspector" / "smart_inspector" / "oui_data" / "oui.tsv.gz"
SKIP = {"IEEE Registration Authority", "Private"}  # blocks handed on in smaller parts, or without a public name
MAX_NAME = 48


def rows(source: Path) -> dict[str, str]:
    table: dict[str, str] = {}
    with source.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (row.get("Assignment") or "").strip().upper()
            name = " ".join((row.get("Organization Name") or "").split())
            if len(key) != 6 or any(c not in "0123456789ABCDEF" for c in key) or not name or name in SKIP:
                continue
            table[key] = name[:MAX_NAME].rstrip(" ,")
    return table


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    table = rows(Path(argv[1]))
    if len(table) < 30000:
        print(f"only {len(table)} entries, not written")
        return 1
    text = "".join(f"{key}\t{name}\n" for key, name in sorted(table.items()))
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as packed:
        packed.write(text.encode("utf-8"))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(buffer.getvalue())
    print(f"{len(table)} entries, {len(buffer.getvalue())} bytes -> {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
