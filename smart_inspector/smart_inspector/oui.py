"""Vendor of a network adapter, from the first three bytes of its address. The table is built by tools/build_oui.py."""

from __future__ import annotations

import functools
import gzip
from pathlib import Path

_TABLE = Path(__file__).parent / "oui_data" / "oui.tsv.gz"
_HEX = set("0123456789abcdefABCDEF")


@functools.lru_cache(maxsize=1)
def _table() -> tuple[str, list[str]]:
    """All prefixes in one string, six characters each and sorted, and the name of each."""
    keys: list[str] = []
    names: list[str] = []
    shared: dict[str, str] = {}
    try:
        with gzip.open(_TABLE, "rt", encoding="utf-8") as handle:
            for line in handle:
                key, _, name = line.rstrip("\n").partition("\t")
                if len(key) == 6 and name:
                    keys.append(key)
                    names.append(shared.setdefault(name, name))
    except (OSError, EOFError, ValueError):
        return "", []
    return "".join(keys), names


def vendor(address: str | None) -> str | None:
    """Name for "aa:bb:cc" or a longer address. None: not in the table, or an address a device made up itself."""
    digits = "".join(c for c in str(address or "") if c in _HEX).upper()[:6]
    if len(digits) < 6 or digits[1] in "26AE":
        return None
    keys, names = _table()
    low, high = 0, len(names)
    while low < high:
        middle = (low + high) // 2
        found = keys[middle * 6 : middle * 6 + 6]
        if found == digits:
            return names[middle]
        if found < digits:
            low = middle + 1
        else:
            high = middle
    return None
