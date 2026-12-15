"""Licenses of the Python packages in the image.

The table is collected once at the image build (python3 -m smart_inspector.licenses) and only read at run time.
Outside the image, where no table was written, it is collected from the running environment.
"""

from __future__ import annotations

import json
import re
from email.utils import getaddresses
from importlib import metadata
from pathlib import Path
from typing import Any

FILE = Path(__file__).with_name("licenses.json")
_TOOLS = {"pip", "setuptools", "wheel"}  # installers of the base image, not used by the app
_TEXT_FILE = re.compile(r"(?i)(licen[cs]e|copying|notice)")
_URL_KEYS = ("homepage", "home", "home-page", "source", "source code", "repository", "github", "documentation")
_MAX_TEXT = 200_000


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _license(meta: Any) -> str:
    expression = (meta.get("License-Expression") or "").strip()
    if expression:
        return expression
    named = [c.rsplit("::", 1)[-1].strip() for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    named = [name for name in named if name != "OSI Approved"]
    if named:
        return ", ".join(dict.fromkeys(named))
    plain = (meta.get("License") or "").strip()
    return plain if "\n" not in plain and len(plain) <= 80 else ""  # some packages put the whole text there


def _author(meta: Any) -> str:
    for key in ("Author", "Maintainer"):
        value = re.sub(r"\s*<[^>]*>", "", meta.get(key) or "").strip()
        if value:
            return value
    for key in ("Author-email", "Maintainer-email"):
        names = [name for name, _ in getaddresses([meta.get(key) or ""]) if name]
        if names:
            return ", ".join(names)
    return ""


def _url(meta: Any) -> str:
    urls: dict[str, str] = {}
    for item in meta.get_all("Project-URL") or []:
        label, _, url = item.partition(",")
        urls.setdefault(label.strip().lower(), url.strip())
    found = next((urls[key] for key in _URL_KEYS if key in urls), "") or (meta.get("Home-page") or "").strip()
    found = found or next(iter(urls.values()), "")
    return found if found.startswith(("https://", "http://")) else ""


def _text(dist: metadata.Distribution) -> str:
    """License files the package ships in its metadata folder, one after the other."""
    parts = []
    for item in sorted(dist.files or [], key=str):
        if not item.parts[0].endswith(".dist-info") or not _TEXT_FILE.search(item.name):
            continue
        try:
            parts.append(Path(str(dist.locate_file(item))).read_text(encoding="utf-8", errors="replace").strip())
        except OSError:
            continue
    return "\n\n\n".join(part for part in parts if part)[:_MAX_TEXT]


def collect() -> list[dict[str, str]]:
    """One row per installed package, dependencies included, by name."""
    rows: dict[str, dict[str, str]] = {}
    for dist in metadata.distributions():
        try:
            meta = dist.metadata
            name = (meta.get("Name") or "").strip()
            if not name or slug(name) in _TOOLS or slug(name) in rows:
                continue
            rows[slug(name)] = {
                "key": slug(name),
                "name": name,
                "version": dist.version or "",
                "license": _license(meta),
                "author": _author(meta),
                "url": _url(meta),
                "text": _text(dist),
            }
        except Exception:  # noqa: BLE001 - a package with broken metadata must not stop the build
            continue
    return sorted(rows.values(), key=lambda row: row["name"].lower())


def load() -> list[dict[str, str]]:
    try:
        rows = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return collect()
    return rows if isinstance(rows, list) else collect()


def write() -> int:
    rows = collect()
    FILE.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return len(rows)


if __name__ == "__main__":
    print(f"licenses: {write()} packages")
