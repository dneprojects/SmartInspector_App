"""Watcher: known state, what counts as new, the event list and the messages to Home Assistant."""

from __future__ import annotations

import asyncio
import copy
import json
import re
from datetime import datetime, timedelta

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from conftest import NOW, _user, edit_store
from test_scan_web import Stage, _client_app, _wait_done

from smart_inspector import watch
from smart_inspector.collectors import collect
from smart_inspector.i18n import Texts
from smart_inspector.notify import EVENT_TYPE, NOTIFICATION_ID, CoreNotifier, NotifyError
from smart_inspector.web import watcher
from smart_inspector.web.app import APP

SALT = "salt"
NET = {"address": "192.168.1.10", "subnet": "192.168.1.0/24", "gateway": "192.168.1.1"}
ARP = {"192.168.1.1": "00:11:22:33:44:01", "192.168.1.20": "00:11:22:33:44:20", "10.0.0.5": "00:11:22:33:44:99", "192.168.1.10": "00:11:22:33:44:10"}


def _facts(config, rules):
    facts = collect(config, rules, now=NOW)
    facts["network"] = dict(NET)
    facts["addons"] = [
        {"slug": "a_ssh", "name": "Terminal", "host_network": False, "full_access": False, "docker_api": False, "privileged": [], "protected": True},
        {"slug": "self", "name": "Smart Inspector", "is_self": True, "host_network": True, "privileged": [], "protected": True},
    ]
    facts["host_ports"] = {"open": [{"port": 8123, "label": "core"}, {"port": 22, "label": "ssh"}]}
    facts["lan"] = {"hosts": [{"ip": "192.168.1.20", "name": "kamera", "ports": [{"port": 80}, {"port": 554}]}]}
    facts["router"] = {
        "igd": {"mappings": [{"protocol": "TCP", "external_port": 443, "internal_client": "192.168.1.10", "internal_port": 443, "enabled": True}]},
        "tr064": {"mappings": [], "hosts": [{"ip": "192.168.1.1", "name": "fritz.box"}]},
    }
    return facts


def _kinds(events):
    return sorted((e["kind"], e["level"]) for e in events)


def test_first_run_only_learns(config, rules):
    state: dict = {}
    seen = watch.snapshot(_facts(config, rules), ARP, SALT)
    assert watch.compare(state, seen, rules, NOW) == []
    assert watch.counts(state) == {"accounts": 5, "tokens": 1, "apps": 1, "devices": 2, "host_ports": 2, "device_ports": 2, "forwards": 1}
    names = sorted(d["name"] for d in state["known"]["devices"].values())
    assert names == ["fritz.box", "kamera"]  # the address of this host and other networks are left out
    assert "00:11:22:33:44" not in json.dumps(state)  # only the vendor part of an address is kept
    assert watch.compare(state, copy.deepcopy(seen), rules, NOW + timedelta(minutes=15)) == []


def test_changes_are_reported_once(config, rules):
    state: dict = {}
    facts = _facts(config, rules)
    watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW)

    later = copy.deepcopy(facts)
    first = later["accounts"][0]
    later["accounts"].append({**first, "id": "u_new", "name": "Neu", "is_owner": False, "is_admin": True, "mfa": False})
    later["accounts"].append({**first, "id": "u_plain", "name": "Gast2", "is_owner": False, "is_admin": False, "mfa": False})
    later["tokens"]["long_lived_details"].append({"user": "Tom", "client_name": "skript", "created_at": "2026-12-01T10:00:00"})
    later["addons"][0].update(host_network=True, protected=False)
    later["addons"].append({"slug": "b_new", "name": "Werkzeug", "full_access": True, "privileged": ["SYS_ADMIN"], "protected": True})
    later["addons"].append({"slug": "c_new", "name": "Harmlos", "privileged": [], "protected": True})
    later["host_ports"]["open"].append({"port": 5900, "label": None})
    later["lan"]["hosts"][0]["ports"].append({"port": 23})
    later["router"]["tr064"]["mappings"] = [
        {"protocol": "TCP", "external_port": 8123, "internal_client": "192.168.1.10", "internal_port": 8123, "enabled": True},
        {"protocol": "UDP", "external_port": 51820, "internal_client": "192.168.1.30", "internal_port": 51820, "enabled": True},
        {"protocol": "TCP", "external_port": 22, "internal_client": "192.168.1.30", "internal_port": 22, "enabled": False},
    ]
    events = watch.compare(state, watch.snapshot(later, ARP, SALT), rules, NOW + timedelta(minutes=15))
    assert _kinds(events) == [
        ("account_new", "medium"),
        ("admin_new", "high"),
        ("app_new", "high"),
        ("app_new", "info"),
        ("app_rights", "high"),
        ("app_unprotected", "high"),
        ("device_port_new", "medium"),
        ("forward_new", "critical"),
        ("forward_new", "high"),
        ("host_port_new", "medium"),
        ("token_new", "medium"),
    ]
    texts = Texts("de")
    lines = sorted(watch.text(texts, e) for e in events)
    assert "Neue App: Harmlos" in lines and "Neue App: Werkzeug (SYS_ADMIN, full_access)" in lines
    assert "Neue Portfreigabe: TCP 8123 auf 192.168.1.10:8123" in lines and "Neuer offener Port: kamera, Port 23" in lines
    assert "Neues langlebiges Token: skript (Tom)" in lines and "App mit mehr Rechten: Terminal (host_network)" in lines
    assert watch.compare(state, watch.snapshot(later, ARP, SALT), rules, NOW + timedelta(minutes=30)) == []

    # a change of an account that exists
    again = copy.deepcopy(later)
    again["accounts"][1].update(is_admin=True)
    was_admin = facts["accounts"][1]["is_admin"]
    again["accounts"][0].update(mfa=not first["mfa"])
    events = watch.compare(state, watch.snapshot(again, ARP, SALT), rules, NOW + timedelta(minutes=45))
    expected = ([] if was_admin else [("admin_new", "high")]) + ([("mfa_removed", "high")] if first["mfa"] else [])
    assert _kinds(events) == sorted(expected)


def test_dynamic_host_ports_are_left_out(config, rules, tmp_path):
    floor = rules["thresholds"]["dynamic_port_min"]
    state: dict = {}
    facts = _facts(config, rules)
    watch.compare(state, watch.snapshot(facts, ARP, SALT, floor), rules, NOW)
    later = copy.deepcopy(facts)
    later["host_ports"]["open"] += [
        {"port": floor + 5, "label": None, "addon": None},
        {"port": floor - 1, "label": None, "addon": None},
        {"port": floor + 6, "label": None, "addon": "a_ssh", "addon_name": "Terminal"},
        {"port": floor + 7, "label": "core", "addon": None},
    ]
    events = watch.compare(state, watch.snapshot(later, ARP, SALT, floor), rules, NOW + timedelta(minutes=15))
    assert sorted(e["params"]["port"] for e in events) == [floor - 1, floor + 6, floor + 7]
    assert str(floor + 5) not in state["known"]["host_ports"]
    assert {e["params"]["port"]: e["params"]["app"] for e in events} == {floor - 1: "", floor + 6: "Terminal", floor + 7: ""}

    # such ports learned before leave the known state with the next run that reads the ports
    state["known"]["host_ports"].update({str(floor + 9): {"port": floor + 9, "label": "", "seen": "2026-12-01"}, "5901": {"port": 5901, "label": "", "seen": "2026-12-01"}})
    quick = copy.deepcopy(later)
    quick["host_ports"] = None
    watch.compare(state, watch.snapshot(quick, ARP, SALT, floor), rules, NOW + timedelta(minutes=30))
    assert str(floor + 9) in state["known"]["host_ports"]
    assert watch.compare(state, watch.snapshot(later, ARP, SALT, floor), rules, NOW + timedelta(minutes=45)) == []
    assert sorted(state["known"]["host_ports"], key=int) == ["22", "5901", "8123", str(floor - 1), str(floor + 6), str(floor + 7)]

    # open events of such ports from before are taken away
    store = watch.Watch(tmp_path)
    rows = [{"kind": "host_port_new", "level": "medium", "params": {"port": port, "label": label}} for port, label in ((floor + 5, None), (floor + 8, ""), (22, None), (floor + 7, "core"))]
    added = store.add_events([*rows, {"kind": "device_port_new", "level": "medium", "params": {"ip": "192.168.1.20", "port": floor + 5, "name": ""}}], NOW)
    store.acknowledge({added[1]["id"]})
    assert store.drop_dynamic(floor) is True
    left = [(e["kind"], e["params"]["port"]) for e in store.events()]
    assert left == [("host_port_new", floor + 8), ("host_port_new", 22), ("host_port_new", floor + 7), ("device_port_new", floor + 5)]
    store.add_events([e for e in events if e["params"]["port"] == floor + 6], NOW)
    assert store.drop_dynamic(floor) is False and len(store.events()) == 5
    assert watch.Watch(tmp_path / "empty").drop_dynamic(floor) is False and not (tmp_path / "empty").exists()


def test_a_new_device_gets_its_name_from_the_router_first():
    class Flags:
        def load(self):
            return {"scope": {"anonymize": False}}

    asked: list[str] = []

    async def listed():
        asked.append("router")
        return {"192.168.1.20": "kamera-garten"}

    async def name_of(ip):
        asked.append(ip)
        return {"192.168.1.21": "tablet"}.get(ip)

    def seen():
        return {"devices": {key: {"ip": f"192.168.1.{key}", "name": ""} for key in ("20", "21", "22")}}

    async def go():
        sc = {"settings": Flags(), "router_names": listed, "name_reader": name_of}
        state = {"known": {"devices": {}}, "names": {}, "settings": {"router": True}}
        first = seen()
        await watcher._name_new(sc, state, first, NOW, ask_router=True)
        assert [d["name"] for d in first["devices"].values()] == ["kamera-garten", "tablet", ""]
        assert asked == ["router", "192.168.1.21", "192.168.1.22"]
        # the router is not asked again within the hour, nor by a round, nor with the setting off
        for later, flag, on in ((timedelta(minutes=15), True, True), (timedelta(hours=2), False, True), (timedelta(hours=2), True, False)):
            asked.clear()
            state["settings"]["router"] = on
            await watcher._name_new(sc, state, seen(), NOW + later, ask_router=flag)
            assert "router" not in asked and len(asked) == 3
        asked.clear()
        state["settings"]["router"] = True
        await watcher._name_new(sc, state, seen(), NOW + timedelta(hours=2), ask_router=True)
        assert asked[0] == "router"

    asyncio.run(go())


def test_vendor_names_stand_for_identifiers():
    from smart_inspector import oui

    assert oui.vendor("b8:27:eb") == oui.vendor("B827EB112233") == "Raspberry Pi Foundation"
    assert oui.vendor("02:27:eb") is None and oui.vendor("ff:ff:ff") is None and oui.vendor("b8:27") is None and oui.vendor(None) is None
    texts = Texts("de")
    known = {"kind": "device_new", "level": "info", "params": {"ip": "192.168.1.64", "name": "", "oui": "b8:27:eb"}}
    assert watch.text(texts, known) == "Neues Gerät im Heimnetz: 192.168.1.64 (Raspberry Pi Foundation)"
    assert watch.details(texts, known) == [("Adresse", "192.168.1.64"), ("Hersteller", "Raspberry Pi Foundation"), ("Hersteller-Kennung", "b8:27:eb")]
    unknown = {"kind": "device_new", "level": "info", "params": {"ip": "192.168.1.65", "name": "", "oui": "ff:ff:ff"}}
    assert watch.text(texts, unknown) == "Neues Gerät im Heimnetz: 192.168.1.65 (ff:ff:ff)"
    assert ("Hersteller", "Raspberry Pi Foundation") not in watch.details(texts, unknown) and len(watch.details(texts, unknown)) == 2


def test_a_part_that_was_not_read_keeps_its_state(config, rules):
    state: dict = {}
    facts = _facts(config, rules)
    watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW)
    quick = copy.deepcopy(facts)
    quick.update(host_ports=None, lan=None, router=None)
    seen = watch.snapshot(quick, ARP, SALT)
    assert seen["host_ports"] is None and seen["device_ports"] is None and seen["forwards"] is None
    assert watch.compare(state, seen, rules, NOW + timedelta(minutes=15)) == []
    assert watch.counts(state)["forwards"] == 1 and watch.counts(state)["host_ports"] == 2
    # the router answered, but gave no list: nothing is learned or lost
    quick["router"] = {"igd": {"mappings": None}, "tr064": None}
    assert watch.snapshot(quick, ARP, SALT)["forwards"] is None
    # outside the app: no network, no devices
    assert watch.snapshot(quick, None, SALT)["devices"] is None


def test_a_new_device_is_reported_at_its_second_run(config, rules):
    state: dict = {}
    facts = _facts(config, rules)
    facts.update(lan=None)
    watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW)
    more = {**ARP, "192.168.1.50": "00:aa:bb:cc:dd:50", "192.168.1.51": "02:aa:bb:cc:dd:51", "192.168.1.52": "00:aa:bb:cc:dd:52"}
    step = timedelta(minutes=15)
    assert watch.compare(state, watch.snapshot(facts, more, SALT), rules, NOW + step) == []
    assert len(state["pending"]) == 3
    del more["192.168.1.52"]  # seen once only
    events = watch.compare(state, watch.snapshot(facts, more, SALT), rules, NOW + 2 * step)
    assert _kinds(events) == [("device_new", "info"), ("device_roaming", "info")]
    assert watch.text(Texts("de"), next(e for e in events if e["kind"] == "device_new")) == "Neues Gerät im Heimnetz: 192.168.1.50 (00:aa:bb)"
    assert state["pending"] == {}
    assert watch.compare(state, watch.snapshot(facts, more, SALT), rules, NOW + 3 * step) == []
    # the same device with another address is still known
    moved = {("192.168.1.77" if ip == "192.168.1.50" else ip): mac for ip, mac in more.items()}
    assert watch.compare(state, watch.snapshot(facts, moved, SALT), rules, NOW + 4 * step) == []
    # not seen in the runs of a month: new again; the days without a run do not count
    month = timedelta(days=watch.FORGET_DAYS + 1)
    assert watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW + month) == []
    assert watch.counts(state)["devices"] == 4
    assert watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW + 2 * month) == []
    assert watch.counts(state)["devices"] == 2 and watch.counts(state)["host_ports"] == 2
    assert watch.compare(state, watch.snapshot(facts, more, SALT), rules, NOW + 2 * month + step) == []
    assert len(watch.compare(state, watch.snapshot(facts, more, SALT), rules, NOW + 2 * month + 2 * step)) == 2


def test_a_new_device_carries_the_name_a_run_knew(config, rules):
    state: dict = {}
    facts = _facts(config, rules)
    watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW)
    more = {**ARP, "192.168.1.50": "00:aa:bb:cc:dd:50", "192.168.1.51": "02:aa:bb:cc:dd:51"}
    named = copy.deepcopy(facts)
    named["router"]["tr064"]["hosts"].append({"ip": "192.168.1.50", "name": "drucker"})
    named["lan"]["hosts"].append({"ip": "192.168.1.51", "name": "tablet", "ports": []})
    step = timedelta(minutes=15)
    assert watch.compare(state, watch.snapshot(named, more, SALT), rules, NOW + step) == []
    assert sorted(state["names"].values()) == ["drucker", "tablet"]
    quick = copy.deepcopy(facts)
    quick.update(lan=None, router=None)  # the run that reports reads no names
    events = watch.compare(state, watch.snapshot(quick, more, SALT), rules, NOW + 2 * step)
    texts = Texts("de")
    assert sorted(watch.text(texts, e) for e in events) == ["Neues Gerät im Heimnetz: drucker", "Neues Gerät mit wechselnder Adresse: tablet"]
    new = next(e for e in events if e["kind"] == "device_new")
    assert watch.details(texts, new) == [("Adresse", "192.168.1.50"), ("Name", "drucker"), ("Hersteller-Kennung", "00:aa:bb")]
    assert state["names"] == {} and "drucker" in [d["name"] for d in state["known"]["devices"].values()]


def test_ports_of_a_new_device_are_learned_without_an_event(config, rules):
    state: dict = {}
    facts = _facts(config, rules)
    watch.compare(state, watch.snapshot(facts, ARP, SALT), rules, NOW)
    more = {**ARP, "192.168.1.50": "00:aa:bb:cc:dd:50"}
    quick = copy.deepcopy(facts)
    quick.update(lan=None)
    step = timedelta(minutes=15)
    # first seen in a run that reads the ports: the device waits, its ports are learned
    full = copy.deepcopy(facts)
    full["lan"]["hosts"].append({"ip": "192.168.1.50", "name": "drucker", "ports": [{"port": 631}]})
    assert watch.compare(state, watch.snapshot(full, more, SALT), rules, NOW + step) == []
    events = watch.compare(state, watch.snapshot(quick, more, SALT), rules, NOW + 2 * step)
    assert _kinds(events) == [("device_new", "info")]
    # the next run with ports: what the new device offers is no event, a port after that is
    full["lan"]["hosts"][-1]["ports"].append({"port": 80})
    assert watch.compare(state, watch.snapshot(full, more, SALT), rules, NOW + 3 * step) == []
    assert not any(d.get("fresh") for d in state["known"]["devices"].values())
    full["lan"]["hosts"][-1]["ports"].append({"port": 23})
    events = watch.compare(state, watch.snapshot(full, more, SALT), rules, NOW + 4 * step)
    assert [watch.text(Texts("de"), e) for e in events] == ["Neuer offener Port: drucker, Port 23"]
    # a new device that is away when the ports are read keeps its mark
    later = {**more, "192.168.1.60": "00:aa:bb:cc:dd:60"}
    watch.compare(state, watch.snapshot(quick, later, SALT), rules, NOW + 5 * step)
    assert _kinds(watch.compare(state, watch.snapshot(quick, later, SALT), rules, NOW + 6 * step)) == [("device_new", "info")]
    assert watch.compare(state, watch.snapshot(full, more, SALT), rules, NOW + 7 * step) == []
    full["lan"]["hosts"].append({"ip": "192.168.1.60", "name": "", "ports": [{"port": 8080}]})
    assert watch.compare(state, watch.snapshot(full, later, SALT), rules, NOW + 8 * step) == []
    assert watch.counts(state)["device_ports"] == 6


def test_round_is_due_once_a_night():
    night = datetime(2026, 12, 10, 3, 0).astimezone()
    assert watch.round_due({}, night.replace(hour=14))  # never made
    last = {"last_round": (night - timedelta(hours=24)).isoformat()}
    assert watch.round_due(last, night) and not watch.round_due(last, night.replace(hour=1)) and not watch.round_due(last, night.replace(hour=6))
    assert not watch.round_due({"last_round": (night - timedelta(hours=1)).isoformat()}, night)
    assert watch.round_due({"last_round": (night - timedelta(hours=40)).isoformat()}, night.replace(hour=14))  # made up


def test_event_list_is_kept_short_and_events_can_be_marked(tmp_path):
    store = watch.Watch(tmp_path)
    assert store.events() == [] and store.settings() == {"on": False, "lan": False, "router": False, "notify": "high"}
    store.save_settings({"on": True, "lan": True, "router": "yes", "notify": "all"})
    assert store.settings() == {"on": True, "lan": True, "router": True, "notify": "high"}
    store.save_settings({"on": True, "notify": "medium"})
    assert store.settings() == {"on": True, "lan": False, "router": False, "notify": "medium"}
    assert watch.notify_levels(store.settings()) == ("critical", "high", "medium") and watch.notify_levels({"notify": "critical"}) == ("critical",)
    old = NOW - timedelta(days=watch.KEEP_DAYS + 1)
    store.add_events([{"kind": "token_new", "level": "medium", "params": {"user": "a", "client": "b"}}], old)
    added = store.add_events([{"kind": "admin_new", "level": "high", "params": {"name": "x"}}] * 2, NOW)
    assert [e["id"] for e in added] == [NOW.strftime("%Y%m%d-%H%M%S") + "-1", NOW.strftime("%Y%m%d-%H%M%S") + "-2"]
    assert [e["kind"] for e in store.events()] == ["admin_new", "admin_new"] and not any(e["ack"] for e in store.events())
    store.acknowledge({added[0]["id"], "unknown"})
    assert [e["ack"] for e in store.events()] == [True, False]
    store.acknowledge(None)
    assert all(e["ack"] for e in store.events())
    many = [{"kind": "device_new", "level": "info", "params": {"ip": str(n)}} for n in range(watch.KEEP_EVENTS + 20)]
    store.add_events(many, NOW + timedelta(seconds=1))
    assert len(store.events()) == watch.KEEP_EVENTS
    store.events_path.write_text("{broken", encoding="utf-8")
    assert store.events() == []


class FakeCore:
    """Stand-in for the client to Home Assistant: records what the watcher tells."""

    calls: list[tuple] = []
    fail = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return None

    async def event(self, data):
        if FakeCore.fail:
            raise NotifyError("502")
        FakeCore.calls.append(("event", data))

    async def notification(self, title, message):
        FakeCore.calls.append(("notification", title, message))

    async def dismiss(self):
        FakeCore.calls.append(("dismiss",))


def test_runs_in_the_app_and_tells_home_assistant(config, tmp_path, rules):
    async def go():
        FakeCore.calls, FakeCore.fail = [], False
        arp = {"127.0.0.2": "00:11:22:33:44:02"}
        asked: list[str] = []

        async def name_of(ip):
            asked.append(ip)
            return {"127.0.0.3": "tablet"}.get(ip)

        async with Stage() as stage:
            app = _client_app(config, tmp_path, stage, rules, notifier=FakeCore, arp_reader=lambda: dict(arp), name_reader=name_of)
            sc = app[APP]
            now = datetime(2026, 12, 10, 12, 0).astimezone()
            assert await watcher.tick(sc, now) is None  # switched off
            assert not sc["watch"].path.exists()
            sc["watch"].save_settings({"on": True, "lan": True, "router": True})

            assert await watcher.tick(sc, now) == []  # the first run is a round and only learns
            state = sc["watch"].load()
            assert state["last_round"] == state["last_quick"] == now.isoformat(timespec="seconds")
            learned = watch.counts(state)
            assert learned["devices"] == 1 and learned["host_ports"] == 4 and learned["device_ports"] >= 1 and learned["forwards"] >= 1
            assert learned["accounts"] == 5 and learned["apps"] >= 2
            assert FakeCore.calls == [] and sc["watch"].events() == []
            for secret in ("00:11:22:33:44:02",):
                assert secret not in sc["watch"].path.read_text(encoding="utf-8")

            assert await watcher.tick(sc, now + timedelta(minutes=5)) is None  # not due yet
            sc["state"].state = "running"
            assert await watcher.tick(sc, now + timedelta(minutes=20)) is None  # a check is running
            sc["state"].state = "idle"

            def add_admin(data):
                data["users"].append(_user("u-eindringling", "Fremd", admin=True))

            edit_store(config, "auth", add_admin)
            arp["127.0.0.3"] = "00:11:22:33:44:03"
            first = await watcher.tick(sc, now + timedelta(minutes=20))
            assert [(e["kind"], e["level"], e["ack"]) for e in first] == [("admin_new", "high", False)]
            assert sc["watch"].load()["last_round"] == now.isoformat(timespec="seconds")  # a quick run, no round
            assert FakeCore.calls[0] == ("event", {"kind": "admin_new", "level": "high", "text": "Neuer Administrator: Fremd", "time": first[0]["time"]})
            assert FakeCore.calls[1][:2] == ("notification", "Smart Inspector: Wächter")
            assert FakeCore.calls[1][2] == "- Neuer Administrator: Fremd\n\nAlle Meldungen: App Smart Inspector, Seite Wächter."

            second = await watcher.tick(sc, now + timedelta(minutes=40))
            assert [(e["kind"], e["level"]) for e in second] == [("device_new", "info")]
            assert FakeCore.calls[2][1]["text"] == "Neues Gerät im Heimnetz: tablet" and asked == ["127.0.0.3"]  # asked once, at the first sight
            assert [c[0] for c in FakeCore.calls] == ["event", "notification", "event"]  # a hint changes no notification

            # Home Assistant does not answer: the events are kept all the same
            FakeCore.fail = True
            edit_store(config, "auth", lambda data: data["users"].append(_user("u-zwei", "Zwei", admin=True)))
            third = await watcher.tick(sc, now + timedelta(minutes=60))
            assert [e["kind"] for e in third] == ["admin_new"] and len(sc["watch"].events()) == 3
            FakeCore.fail = False

            sc["watch"].acknowledge({first[0]["id"]})
            await watcher.refresh_notification(sc)
            assert FakeCore.calls[-1] == ("notification", "Smart Inspector: Wächter", "- Neuer Administrator: Zwei\n\nAlle Meldungen: App Smart Inspector, Seite Wächter.")
            sc["watch"].acknowledge(None)
            await watcher.refresh_notification(sc)
            assert FakeCore.calls[-1] == ("dismiss",)

            # the next night: a round again
            night = (now + timedelta(days=1)).replace(hour=3)
            assert await watcher.tick(sc, night) == []
            assert sc["watch"].load()["last_round"] == night.isoformat(timespec="seconds")

    asyncio.run(go())


def test_notification_names_the_newest_open_events_first():
    texts = Texts("de")
    events = [{"id": str(n), "kind": "admin_new", "level": "high", "params": {"name": f"N{n}"}, "ack": False} for n in range(11)]
    events.append({"id": "x", "kind": "device_new", "level": "info", "params": {"ip": "1.2.3.4", "name": "", "oui": ""}, "ack": False})
    events.append({"id": "y", "kind": "admin_new", "level": "high", "params": {"name": "Alt"}, "ack": True})
    lines = watcher.notification_text(texts, events, ("critical", "high")).split("\n")
    assert lines[0] == "- Neuer Administrator: N10" and lines[7] == "- Neuer Administrator: N3" and lines[8] == "und 3 weitere"
    assert "Alt" not in "".join(lines) and "1.2.3.4" not in "".join(lines)


def test_client_posts_to_home_assistant_with_the_token():
    async def go():
        seen: list[tuple] = []

        async def handler(request: web.Request) -> web.Response:
            seen.append((request.path, request.headers.get("Authorization"), await request.json()))
            return web.Response(status=500 if request.path.endswith("dismiss") else 200, text="[]")

        app = web.Application()
        app.router.add_post("/{tail:.*}", handler)
        server = TestServer(app)
        await server.start_server()
        try:
            async with CoreNotifier(str(server.make_url("/core/api")), "tok") as core:
                await core.event({"kind": "admin_new"})
                await core.notification("Titel", "Text")
                try:
                    await core.dismiss()
                except NotifyError as err:
                    assert str(err) == "500"
                else:
                    raise AssertionError("no error")
        finally:
            await server.close()
        assert seen[0] == (f"/core/api/events/{EVENT_TYPE}", "Bearer tok", {"kind": "admin_new"})
        assert seen[1] == ("/core/api/services/persistent_notification/create", "Bearer tok", {"notification_id": NOTIFICATION_ID, "title": "Titel", "message": "Text"})
        async with CoreNotifier("http://127.0.0.1:9", "tok") as core:
            try:
                await core.event({})
            except NotifyError:
                pass
            else:
                raise AssertionError("no error")

    asyncio.run(go())


def _csrf(html: str) -> str:
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def test_page_and_settings_outside_the_app(config, tmp_path):
    async def go():
        async with TestClient(TestServer(_client_app(config, tmp_path))) as client:
            html = await (await client.get("/watch")).text()
            assert "Der Wächter ist aus." in html and "Noch kein Lauf." in html and 'href="./watch" class="active"' in html
            assert 'class="hb-count"' not in html and 'form="ack-all"' not in html
            settings = await (await client.get("/settings")).text()
            assert 'name="watch_on" value="1">' in settings and 'name="watch_lan" value="1" disabled>' in settings
            assert '<option value="high" selected>Hoch</option>' in settings
            form = {"csrf": _csrf(settings), "audience": "owner", "watch_on": "1", "watch_lan": "1", "watch_router": "1", "watch_notify": "medium"}
            saved = await client.post("/settings", data=form, allow_redirects=False)
            assert saved.status == 303
            store = watch.Watch(tmp_path / "data")
            assert store.settings() == {"on": True, "lan": False, "router": False, "notify": "medium"}  # no network outside the app
            settings = await (await client.get("/settings")).text()
            assert 'name="watch_on" value="1" checked>' in settings and '<option value="medium" selected>Mittel</option>' in settings
            assert "Der Wächter ist aus." not in await (await client.get("/watch")).text()

            # a run outside the app reads the files only
            sc = client.server.app[APP]
            now = datetime(2026, 12, 10, 12, 0).astimezone()
            assert await watcher.tick(sc, now) == []
            assert watch.counts(store.load()) == {"accounts": 5, "tokens": 1, "apps": 0, "devices": 0, "host_ports": 0, "device_ports": 0, "forwards": 0}
            edit_store(config, "auth", lambda data: data["users"].append(_user("u-x", "<script>alert(1)</script>", admin=True)))
            assert len(await watcher.tick(sc, now + timedelta(minutes=16))) == 1
            store.add_events([{"kind": "host_port_new", "level": "medium", "params": {"port": 5900, "label": None}}], now)

            html = await (await client.get("/watch")).text()
            assert "<script>alert(1)" not in html and "Neuer Administrator: &lt;script&gt;" in html
            assert '<span class="hb-dot hb-sev-high" role="img" title="Hoch" aria-label="Hoch"></span>' in html
            assert "Neuer offener Port am HA-Host: 5900" in html and "<dt>Port</dt><dd>5900</dd>" in html and "<dt>Dienst</dt>" not in html
            assert "<dt>Stufe</dt><dd>Mittel</dd>" in html and "Am HA-Host nimmt ein neuer Dienst Verbindungen an" in html
            first_id = store.events()[0]["id"]
            assert f'<a class="hb-open" href="#m-{first_id}">' in html and f'<details class="hb-subcard" id="m-{first_id}">' in html
            assert f'<label class="hb-check"><input type="checkbox" name="id" value="{first_id}">Bekannt</label>' in html
            assert 'form="ack" class="hb-btn hb-primary" data-hb-save>Speichern</button>' in html and " style=" not in html
            assert 'class="hb-count"' not in html and '<span class="hb-badge hb-warn">2 offen</span>' in html
            assert 'form="ack-all"' in html and "<dt>Konten</dt><dd>6</dd>" in html and "<dt>Geräte im Heimnetz</dt>" not in html
            assert "<dt>Letzter Lauf</dt><dd>10.12.2026 12:16</dd>" in html
            assert 'class="hb-count"' not in await (await client.get("/")).text()  # the menu shows no count

            refused = await client.post("/watch/ack", data={"id": "all"}, allow_redirects=False)
            assert refused.status == 303 and refused.headers["Location"] == "../?msg=err_form"
            first = store.events()[0]["id"]
            done = await client.post("/watch/ack", data={"csrf": _csrf(html), "id": first}, allow_redirects=False)
            assert done.status == 303 and done.headers["Location"] == "../watch"
            assert [e["ack"] for e in store.events()] == [True, False]
            html = await (await client.get("/watch")).text()
            assert "Als bekannt markiert (1)" in html and '<span class="hb-badge hb-warn">1 offen</span>' in html and 'form="ack-all"' not in html
            await client.post("/watch/ack", data={"csrf": _csrf(html), "id": "all"}, allow_redirects=False)
            html = await (await client.get("/watch")).text()
            assert "Keine offenen Meldungen." in html and 'class="hb-count"' not in html and "Als bekannt markiert (2)" in html

    asyncio.run(go())


def test_marking_as_known_updates_the_notification(config, tmp_path, rules):
    async def go():
        FakeCore.calls, FakeCore.fail = [], False
        async with Stage() as stage:
            app = _client_app(config, tmp_path, stage, rules, notifier=FakeCore, arp_reader=dict)
            async with TestClient(TestServer(app)) as client:
                html = await (await client.get("/settings")).text()
                assert 'name="watch_lan" value="1">' in html
                form = {"csrf": _csrf(html), "audience": "owner", "watch_lan": "1", "watch_router": "1", "watch_notify": "critical"}
                await client.post("/settings", data=form, allow_redirects=False)
                store = app[APP]["watch"]
                assert store.settings() == {"on": False, "lan": True, "router": True, "notify": "critical"}
                added = store.add_events([
                    {"kind": "admin_new", "level": "high", "params": {"name": "A"}},
                    {"kind": "forward_new", "level": "critical", "params": {"protocol": "TCP", "external": 22, "target": "192.168.1.5", "internal": 22}},
                ], NOW)
                await client.post("/watch/ack", data={"csrf": _csrf(html), "id": added[0]["id"]}, allow_redirects=False)
                assert FakeCore.calls[-1][0] == "notification" and "Portfreigabe: TCP 22" in FakeCore.calls[-1][2] and "Administrator" not in FakeCore.calls[-1][2]
                await client.post("/watch/ack", data={"csrf": _csrf(html), "id": added[1]["id"]}, allow_redirects=False)
                assert FakeCore.calls[-1] == ("dismiss",)

    asyncio.run(go())


def test_live_score_counts_the_open_events_of_a_week(rules):
    def event(level, days=0, ack=False):
        return {"level": level, "ack": ack, "time": (NOW - timedelta(days=days)).isoformat(timespec="seconds")}

    assert watch.rate([], rules, NOW) == {"score": 100, "light": "green", "light_reason": "none", "counts": dict.fromkeys(watch.LEVELS, 0)}
    rated = watch.rate([event("critical"), event("high"), event("medium"), event("medium"), event("info")], rules, NOW)
    assert rated["score"] == 78 and (rated["light"], rated["light_reason"]) == ("red", "severity")
    assert rated["counts"] == {"critical": 1, "high": 1, "medium": 2, "info": 1}
    # marked as known or older than a week: no longer counted
    rated = watch.rate([event("critical", ack=True), event("high", days=watch.SCORE_DAYS + 1), event("medium", days=6)], rules, NOW)
    assert rated["score"] == 97 and (rated["light"], rated["light_reason"]) == ("green", "severity") and rated["counts"]["medium"] == 1
    assert watch.rate([event("high")], rules, NOW)["light"] == "yellow" and watch.rate([event("info")], rules, NOW)["score"] == 100
    many = watch.rate([event("medium")] * 9, rules, NOW)  # a level never costs more than its budget
    assert many["score"] == 85 and (many["light"], many["light_reason"]) == ("yellow", "score")


def test_overview_shows_the_live_score_and_a_check_runs_the_watcher(config, tmp_path):
    def live(html):
        return html.split('data-help="live-score"')[1].split("</section>")[0]

    async def go():
        async with TestClient(TestServer(_client_app(config, tmp_path))) as client:
            store = client.server.app[APP]["watch"]
            html = await (await client.get("/")).text()
            assert '<div class="hb-cardpair">' in html and html.count('<section class="hb-card result"') == 2
            assert "<h2>Live Score</h2>" in live(html) and "Wächter aus" in live(html) and 'class="shield grey big"' in live(html)
            assert '<a class="hb-btn" href="watch">Wächter öffnen</a>' in live(html) and 'href="settings#waechter"' in live(html)
            await client.post("/scan", data={"csrf": _csrf(html)}, allow_redirects=False)
            assert (await _wait_done(client))["state"] == "done" and not store.path.exists()  # switched off: the check leaves it alone

            store.save_settings({"on": True})
            html = await (await client.get("/")).text()
            assert "Noch kein Lauf" in live(html) and "Der erste Lauf lernt den Stand." in live(html)
            await client.post("/scan", data={"csrf": _csrf(html)}, allow_redirects=False)
            assert (await _wait_done(client))["state"] == "done"
            state = store.load()
            assert state["last_quick"] and state["last_round"] == state["last_quick"] and store.events() == []  # the first run learns
            html = await (await client.get("/")).text()
            assert "Keine neuen Meldungen" in live(html) and 'class="shield green big"' in live(html) and ">100</text>" in live(html)
            assert "Wächter-Lauf vom " in live(html) and 'class="chip sev' not in live(html)

            edit_store(config, "auth", lambda data: data["users"].append(_user("u-neu", "Neu", admin=True)))
            await client.post("/scan", data={"csrf": _csrf(html)}, allow_redirects=False)
            assert (await _wait_done(client))["state"] == "done"
            assert [(e["kind"], e["ack"]) for e in store.events()] == [("admin_new", False)]
            html = await (await client.get("/")).text()
            assert "Hohe Meldungen offen" in live(html) and 'class="shield yellow big"' in live(html) and ">94</text>" in live(html)
            assert '<a class="chip sev sev-high" href="watch"><b>1</b>Hoch</a>' in live(html) and 'class="hb-count"' not in html

            store.acknowledge(None)
            html = await (await client.get("/")).text()
            assert "Keine neuen Meldungen" in live(html) and ">100</text>" in live(html)

    asyncio.run(go())
