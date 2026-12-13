"""Data of the app under its former name is taken over once."""

from __future__ import annotations

import json
from datetime import timedelta

from conftest import NOW

from smart_inspector.web import takeover


def _former(configs, name="db71f60f_security_check"):
    folder = configs / name
    (folder / "reports").mkdir(parents=True)
    (folder / "settings.json").write_text('{"scope": {"lan": true}}', encoding="utf-8")
    (folder / "watch.json").write_text('{"salt": "s"}', encoding="utf-8")
    (folder / "reports" / "20261210-103720.json").write_text("{}", encoding="utf-8")
    (folder / "reports" / "20261210-103720.facts.json").write_text("{}", encoding="utf-8")
    (folder / "reports" / "notes.txt").write_text("x", encoding="utf-8")
    (folder / "router.key").write_text("k", encoding="utf-8")
    return folder


def test_takes_the_data_of_the_former_app_once(tmp_path):
    configs, data = tmp_path / "addon_configs", tmp_path / "addon_configs" / "db71f60f_smart_inspector"
    _former(configs)
    other = configs / "abc_other_app"
    other.mkdir()
    (other / "settings.json").write_text("{}", encoding="utf-8")
    assert takeover.take_over(data, NOW, configs) == 4
    assert json.loads((data / "settings.json").read_text(encoding="utf-8")) == {"scope": {"lan": True}}
    assert sorted(p.name for p in (data / "reports").iterdir()) == ["20261210-103720.facts.json", "20261210-103720.json"]
    assert not (data / "router.key").exists()  # only the files the app keeps itself
    assert takeover.note(data)
    mark = json.loads((data / takeover.MARK_FILE).read_text(encoding="utf-8"))
    assert mark["from"] == "db71f60f_security_check" and mark["files"] == 4
    # once only, also when the former data changes later
    (configs / "db71f60f_security_check" / "settings.json").write_text('{"scope": {}}', encoding="utf-8")
    assert takeover.take_over(data, NOW + timedelta(days=1), configs) is None
    assert json.loads((data / "settings.json").read_text(encoding="utf-8")) == {"scope": {"lan": True}}
    takeover.clear_note(data)
    assert not takeover.note(data)


def test_own_data_is_never_overwritten_and_the_newest_former_folder_wins(tmp_path):
    configs = tmp_path / "addon_configs"
    old, new = _former(configs, "local_security_check"), _former(configs)
    (new / "settings.json").write_text('{"scope": {"router": true}}', encoding="utf-8")
    import os

    os.utime(old / "settings.json", (1, 1))
    os.utime(old / "watch.json", (1, 1))
    for path in (old / "reports").iterdir():
        os.utime(path, (1, 1))
    data = configs / "db71f60f_smart_inspector"
    assert takeover.take_over(data, NOW, configs) == 4
    assert json.loads((data / "settings.json").read_text(encoding="utf-8")) == {"scope": {"router": True}}

    own = tmp_path / "own"
    own.mkdir()
    (own / "settings.json").write_text('{"mine": 1}', encoding="utf-8")
    assert takeover.take_over(own, NOW, configs) is None
    assert json.loads((own / "settings.json").read_text(encoding="utf-8")) == {"mine": 1} and not takeover.note(own)


def test_nothing_to_take(tmp_path):
    # no access to the folders of the other apps: asked again at the next start
    data = tmp_path / "data"
    assert takeover.take_over(data, NOW, tmp_path / "missing") is None and not (data / takeover.MARK_FILE).exists()
    # access, but no former app
    configs = tmp_path / "addon_configs"
    configs.mkdir()
    assert takeover.take_over(data, NOW, configs) is None
    assert (data / takeover.MARK_FILE).exists() and not takeover.note(data)
