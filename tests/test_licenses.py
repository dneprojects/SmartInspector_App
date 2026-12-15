"""Documentation page with handbook and license information; the license table is written at the image build."""

import asyncio
import json
import re
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from smart_inspector import licenses
from smart_inspector.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "smart_inspector"


def test_table_lists_the_installed_packages(tmp_path, monkeypatch):
    rows = licenses.collect()
    names = [row["name"] for row in rows]
    assert names == sorted(names, key=str.lower) and len(set(row["key"] for row in rows)) == len(rows)
    assert {"aiohttp", "Jinja2", "PyYAML", "cryptography", "yarl", "multidict"} <= set(names)  # dependencies included
    assert not {"pip", "setuptools", "wheel"} & {row["key"] for row in rows}
    for row in rows:
        assert set(row) == {"key", "name", "version", "license", "author", "url", "text"}
        assert row["version"] and "@" not in row["author"] and (not row["url"] or row["url"].startswith("http"))
    aiohttp = next(row for row in rows if row["name"] == "aiohttp")
    assert "Apache" in aiohttp["license"] and "Apache License" in aiohttp["text"]

    # written once, read afterwards; a broken file falls back to the running environment
    monkeypatch.setattr(licenses, "FILE", tmp_path / "licenses.json")
    assert licenses.write() == len(rows)
    assert json.loads((tmp_path / "licenses.json").read_text(encoding="utf-8")) == rows
    (tmp_path / "licenses.json").write_text(json.dumps([{"key": "one", "name": "One", "version": "1", "license": "MIT", "author": "", "url": "", "text": ""}]), encoding="utf-8")
    assert [row["name"] for row in licenses.load()] == ["One"]
    (tmp_path / "licenses.json").write_text("{", encoding="utf-8")
    assert licenses.load() == rows


def test_the_image_build_writes_the_table():
    lines = (APP / "Dockerfile").read_text(encoding="utf-8").splitlines()
    build = lines.index("RUN python3 -m smart_inspector.licenses")
    assert build > lines.index("COPY smart_inspector /app/smart_inspector") and build > lines.index("WORKDIR /app")
    assert "smart_inspector/smart_inspector/licenses.json" in (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert not licenses.FILE.exists()  # never in the repository


def test_documentation_page_leads_to_handbook_and_licenses(config, tmp_path, monkeypatch):
    rows = [
        {"key": "alpha", "name": "Alpha", "version": "1.2", "license": "MIT", "author": "A <b>", "url": "https://example.org/alpha", "text": "Permission is <hereby> granted"},
        {"key": "beta", "name": "Beta", "version": "0.1", "license": "", "author": "", "url": "", "text": ""},
    ]
    monkeypatch.setattr(licenses, "load", lambda: rows)

    async def go():
        async with TestClient(TestServer(create_app(config, tmp_path / "data", dev=True))) as client:
            html = await (await client.get("/")).text()
            assert '<a href="./docs"><svg><use href="#i-book"/></svg>Dokumentation</a>' in html

            page = await client.get("/docs")
            html = await page.text()
            assert page.status == 200 and '<a href="./docs" class="active" aria-current="page">' in html
            assert re.findall(r'<dt><a href="([^"]+)">([^<]+)</a></dt>', html) == [("./help", "Smart Inspector"), ("./licenses", "Lizenzinformation")]
            assert '<dl class="hb-kv hb-plain">' in html and (await client.get("/help")).status == 200

            # one card with the table, no menu, close leads back
            page = await client.get("/licenses")
            html = await page.text()
            frame = html[html.index('<header class="hb-header">'):html.index('<footer class="hb-actionbar">')]
            assert page.status == 200 and "<nav" not in frame and "hb-menubtn" not in frame
            assert html.count('<section class="hb-card">') == 1 and "<details" not in html
            assert '<table class="hb-table" data-hb-sort="licenses">' in html and html.count("<tr>") == 3
            assert '<a href="./licenses/alpha">MIT</a>' in html and "licenses/beta" not in html
            assert "A &lt;b&gt;" in html and '<a href="https://example.org/alpha" target="_blank" rel="noopener noreferrer">' in html
            assert '<a class="hb-btn" href="./docs">Schließen</a>' in html

            page = await client.get("/licenses/alpha")
            html = await page.text()
            assert page.status == 200 and "<h2>Alpha 1.2, MIT</h2>" in html
            assert "<nav" not in html[html.index('<header class="hb-header">'):html.index('<footer class="hb-actionbar">')]
            assert '<pre class="lic-text">Permission is &lt;hereby&gt; granted</pre>' in html
            assert '<a class="hb-btn" href="../licenses">Schließen</a>' in html
            for missing in ("beta", "gamma", "..%2Falpha"):
                assert (await client.get("/licenses/" + missing)).status == 404

    asyncio.run(go())
