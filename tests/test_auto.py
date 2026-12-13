"""Daily check: when it is due, its setting and how the watcher waits for it."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta

from aiohttp.test_utils import TestClient, TestServer
from test_scan_web import _client_app, _csrf, _wait_done
from test_watch import FakeCore

from smart_inspector import watch
from smart_inspector.web import auto, watcher
from smart_inspector.web.app import APP, _launch, _tell_score, auto_check


def test_due_once_a_day_within_three_hours():
    on = {"on": True, "hour": 3}
    night = datetime(2026, 12, 14, 3, 0).astimezone()
    assert auto.due({"on": False, "hour": 3}, night, None, None) is None
    assert auto.due(on, night - timedelta(minutes=1), None, None) is None  # the slot of the day before is long over
    assert auto.due(on, night, None, None) == night
    assert auto.due(on, night + timedelta(hours=2, minutes=59), "20261213-140000", None) == night
    assert auto.due(on, night + timedelta(hours=3), None, None) is None  # missed: waits for the next day
    assert auto.due(on, night + timedelta(minutes=5), None, night) is None  # started already, also when the check failed
    assert auto.due(on, night + timedelta(minutes=5), "20261214-030000", None) is None  # a report since the slot began
    assert auto.due(on, night + timedelta(days=1), "20261214-030000", night) == night + timedelta(days=1)
    # midnight: the slot may have begun the day before
    assert auto.due({"on": True, "hour": 23}, night.replace(hour=1), None, None) == night.replace(hour=23) - timedelta(days=1)


def test_setting_is_normalized_and_the_round_waits():
    assert auto.normalize(None) == auto.normalize({"hour": 24}) == auto.normalize({"on": True, "hour": "4"}) == {"on": True, "hour": 3}  # never set: on
    assert auto.normalize({"on": False}) == auto.normalize({"on": 1, "hour": 3.0}) == {"on": False, "hour": 3}
    assert auto.normalize({"on": True, "hour": 0}) == {"on": True, "hour": 0}
    night = datetime(2026, 12, 14, 2, 30).astimezone()
    assert auto.ahead({"on": True, "hour": 3}, night, watch.ROUND_HOURS)
    assert not auto.ahead({"on": False, "hour": 3}, night, watch.ROUND_HOURS)
    assert not auto.ahead({"on": True, "hour": 3}, night.replace(hour=3), watch.ROUND_HOURS)  # its hour has come
    assert not auto.ahead({"on": True, "hour": 5}, night, watch.ROUND_HOURS)  # after the hours of the round
    assert not auto.ahead({"on": True, "hour": 23}, night, watch.ROUND_HOURS)


def test_daily_check_starts_by_itself(config, tmp_path):
    async def go():
        app = _client_app(config, tmp_path)
        sc = app[APP]
        async with TestClient(TestServer(app)) as client:
            now = datetime.now().astimezone()
            page = await (await client.get("/settings")).text()
            assert '<details class="hb-card" name="settings" id="automatik" data-help="automatische-pruefung">' in page
            assert 'name="auto_on" value="1" checked' in page and '<option value="3" selected>03:00</option>' in page  # never set: on
            other = (now.hour + 12) % 24
            form = {"csrf": _csrf(page), "auto_on": "1", "auto_hour": str(other)}
            await client.post("/settings", data={"csrf": _csrf(page), "auto_hour": str(now.hour)}, allow_redirects=False)
            assert sc["settings"].load()["auto"] == {"on": False, "hour": now.hour} and not await auto_check(app, now)  # switched off
            assert "<dt>Automatische Prüfung</dt><dd>aus</dd>" in await (await client.get("/")).text()
            assert (await client.post("/settings", data=form, allow_redirects=False)).status == 303
            assert json.loads((tmp_path / "data" / "settings.json").read_text(encoding="utf-8"))["auto"] == {"on": True, "hour": other}
            page = await (await client.get("/settings")).text()
            assert 'name="auto_on" value="1" checked' in page and f'<option value="{other}" selected>{other:02d}:00</option>' in page
            assert f"<dt>Automatische Prüfung</dt><dd>täglich {other:02d}:00</dd>" in await (await client.get("/")).text()
            assert not await auto_check(app, now)  # not its hour

            await client.post("/settings", data={**form, "auto_hour": str(now.hour)}, allow_redirects=False)
            assert await auto_check(app, now) and sc["state"].state == "running"
            assert not await auto_check(app, now)  # running
            status = await _wait_done(client)
            assert status["state"] == "done" and len(sc["store"].ids()) == 1
            assert not await auto_check(app, now)  # started for this day
            sc["auto_tried"] = None  # as after a restart of the app
            assert not await auto_check(app, now)  # the report of this day is there
            await client.post("/settings", data={**form, "auto_hour": "77"}, allow_redirects=False)
            assert sc["settings"].load()["auto"] == {"on": True, "hour": 3}

    asyncio.run(go())


def test_daily_check_tells_when_the_score_went_down(config, tmp_path):
    class Core(FakeCore):
        async def score_note(self, title, message):
            FakeCore.calls.append(("score", title, message))

    async def go():
        FakeCore.calls = []
        app = _client_app(config, tmp_path, notifier=Core)
        sc = app[APP]
        async with TestClient(TestServer(app)) as client:
            await _launch(app, daily=True)
            await _wait_done(client)
            assert FakeCore.calls == []  # no report before
            first = sc["store"].ids()[0]
            path = sc["store"].path(first, "json")
            doc = json.loads(path.read_text(encoding="utf-8"))
            score = doc["summary"]["score"]
            doc["summary"]["score"] = score + 7
            path.write_text(json.dumps(doc), encoding="utf-8")
            while datetime.now().strftime("%Y%m%d-%H%M%S") == first:
                await asyncio.sleep(0.1)
            await _launch(app, daily=True)
            await _wait_done(client)
            text = f"Security Score von {score + 7} auf {score} gesunken.\n\nBericht: App Smart Inspector, Seite Bericht."
            assert FakeCore.calls == [("score", "Smart Inspector: Security Score", text)]
            await _launch(app)  # a check started by hand tells nothing
            await _wait_done(client)
            await _tell_score(sc, 50, 50)
            await _tell_score(sc, None, 50)
            await _tell_score(sc, 50, 60)
            assert len(FakeCore.calls) == 1

    asyncio.run(go())


def test_round_of_the_watcher_waits_for_the_daily_check(config, tmp_path):
    async def go():
        app = _client_app(config, tmp_path)
        sc = app[APP]
        day = datetime(2026, 12, 10, 12, 0).astimezone()
        sc["watch"].save_settings({"on": True})
        settings = sc["settings"].load()
        sc["settings"].save(settings["answers"], settings["scope"], {"on": True, "hour": 4})
        assert await watcher.tick(sc, day) == []
        night = (day + timedelta(days=1)).replace(hour=2, minute=10)
        assert await watcher.tick(sc, night) == []  # a quick run
        assert sc["watch"].load()["last_round"] == day.isoformat(timespec="seconds")
        late = night.replace(hour=4, minute=20)  # the check did not come
        assert await watcher.tick(sc, late) == []
        assert sc["watch"].load()["last_round"] == late.isoformat(timespec="seconds")

    asyncio.run(go())
