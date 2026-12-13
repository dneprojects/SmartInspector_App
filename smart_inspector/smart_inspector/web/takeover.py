"""Data of the app under its former name: taken over once, at the first start."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

FORMER_SLUG = "security_check"
ALL_CONFIGS = Path("/addon_configs")  # data folders of all apps, read-only
MARK_FILE = "takeover.json"
_FILES = ("settings.json", "accepted.json", "fixlog.json", "watch.json", "watch-events.json")
_REPORTS = "reports"
_MAX_BYTES = 20 * 1024 * 1024  # one file


def _plain(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() and path.stat().st_size <= _MAX_BYTES


def _files(folder: Path) -> list[Path]:
    """What a data folder holds of the files this app keeps."""
    found = [folder / name for name in _FILES if _plain(folder / name)]
    reports = folder / _REPORTS
    if reports.is_dir() and not reports.is_symlink():
        found += [path for path in sorted(reports.glob("*.json")) if _plain(path)]
    return found


def _mark(data_dir: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads((data_dir / MARK_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _write(data_dir: Path, doc: dict[str, Any]) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / MARK_FILE).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def take_over(data_dir: Path, now: datetime, configs: Path = ALL_CONFIGS) -> int | None:
    """Copy the data of the former app into the own folder. Returns the number of files, None when there was nothing to do."""
    if (data_dir / MARK_FILE).exists():
        return None
    if _files(data_dir):  # own data is never overwritten
        _write(data_dir, {"from": None, "note": False})
        return None
    if not configs.is_dir():
        return None  # no access: ask again at the next start
    sources = [folder for folder in configs.glob(f"*_{FORMER_SLUG}") if folder.is_dir() and not folder.is_symlink()]
    filled = [(max(path.stat().st_mtime for path in files), folder, files) for folder in sources if (files := _files(folder))]
    if not filled:
        _write(data_dir, {"from": None, "note": False})
        return None
    _, source, files = max(filled, key=lambda entry: entry[0])
    for path in files:
        target = data_dir / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    _write(data_dir, {"from": source.name, "time": now.isoformat(timespec="seconds"), "files": len(files), "note": True})
    return len(files)


def note(data_dir: Path) -> bool:
    """Data was taken over and no check has run since."""
    doc = _mark(data_dir)
    return bool(doc and doc.get("note"))


def clear_note(data_dir: Path) -> None:
    doc = _mark(data_dir)
    if doc and doc.get("note"):
        _write(data_dir, {**doc, "note": False})
