"""Supervisor collector and the add-on rules against a stand-in Supervisor."""

from __future__ import annotations

import asyncio
import copy
import json
from importlib import resources

import jsonschema
from aiohttp.test_utils import TestClient, TestServer
from conftest import NOW
from fakes import ADDON_SECRETS, TOKEN, serve, supervisor_app, supervisor_data

from smart_inspector import fixes
from smart_inspector.collectors import collect
from smart_inspector.collectors.supervisor import SupervisorClient, collect_supervisor, own_ingress_port, summarize_options
from smart_inspector.i18n import Texts
from smart_inspector.rules import run
from smart_inspector.scan import evaluate
from smart_inspector.web.app import APP, create_app


def _collect(rules, data=None, token=TOKEN):
    async def go():
        server = await serve(supervisor_app(data))
        try:
            async with SupervisorClient(str(server.make_url("")), token) as client:
                return await collect_supervisor(client, rules), await own_ingress_port(client)
        finally:
            await server.close()

    return asyncio.run(go())


def _facts(config, rules, sup, **sections):
    facts = collect(config, rules, now=NOW)
    facts["supervisor_status"] = sup.pop("supervisor_status")
    facts.update(sup)
    facts.update(sections)
    facts["mode"] = "addon"
    facts["sources"] = sorted({*facts["sources"], "supervisor", *(["host_net"] if "host_ports" in sections else [])})
    return facts


def _keys(findings, check_id):
    return {f.key: f.severity for f in findings if f.check_id == check_id}


def test_collects_derived_values_only(rules):
    sup, ingress_port = _collect(rules)
    assert ingress_port == 62001
    assert set(sup["supervisor_status"].values()) == {"ok"}
    assert sup["system"]["core"] == {
        "version": "2026.9.2", "version_latest": "2026.12.0", "update_available": True, "releases_behind": 3, "ssl": False, "port": 8123,
    }
    assert sup["network"] == {
        "interface": "end0", "type": "ethernet", "address": "192.168.1.10", "prefix": 24, "subnet": "192.168.1.0/24", "gateway": "192.168.1.1",
    }
    by_slug = {a["slug"]: a for a in sup["addons"]}
    assert len(by_slug) == 6
    assert by_slug["core_samba"]["options_summary"] == {
        "password_set": True, "allow_hosts": 4, "allow_hosts_wide": 4,
        "shares": ["addons", "backup", "config", "share"], "compatibility_mode": False,
    }
    assert by_slug["core_ssh"]["options_summary"] == {"password_set": True, "keys": 1, "tcp_forwarding": True}
    assert by_slug["core_mosquitto"]["options_summary"] == {"logins": 1, "require_certificate": False}
    assert by_slug["core_mosquitto"]["ports"] == [
        {"container": 1883, "proto": "tcp", "host": 1883}, {"container": 8883, "proto": "tcp", "host": None},
    ]
    assert by_slug["local_hub"]["options_summary"] is None
    assert by_slug["local_smart_inspector"]["is_self"] is True
    assert sup["mounts"] == [
        {"name": "mount_1", "type": "cifs", "usage": "backup", "read_only": False, "state": "active", "smb_version": "1.0", "is_default_backup": True}
    ]
    text = json.dumps(sup)
    for label, secret in ADDON_SECRETS.items():
        assert secret not in text, label


def test_unknown_addon_options_are_dropped():
    assert summarize_options(None, {"password": "x"}) is None
    assert summarize_options("ssh_community", {"ssh": {"password": "", "authorized_keys": ["k1", "k2"], "allow_tcp_forwarding": False}}) == {
        "password_set": False, "keys": 2, "tcp_forwarding": False,
    }


def test_wrong_token_yields_nothing(rules):
    sup, ingress_port = _collect(rules, token="wrong")
    assert ingress_port is None
    assert sup["system"] is None and sup["addons"] is None and sup["network"] is None
    assert set(sup["supervisor_status"].values()) == {"error"}


def test_addon_rules_on_weak_installation(config, rules):
    sup, _ = _collect(rules)
    facts = _facts(config, rules, sup)
    schema = json.loads((resources.files("smart_inspector") / "model" / "schema" / "facts.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(facts, schema)
    findings = run(facts, rules, Texts("de"), NOW)
    assert _keys(findings, "ADD-01") == {"password": "medium", "forwarding": "low"}
    assert _keys(findings, "ADD-03") == {"wide_hosts": "medium"}  # factory setting with a password
    assert _keys(findings, "ADD-05") == {"unprotected": "high", "host_network": "info"}
    unprotected = next(f for f in findings if f.check_id == "ADD-05" and f.key == "unprotected")
    assert unprotected.affected == ["Bastel-Tool (auch: Vollzugriff, Bewertung 2 von 8)"]  # one finding per app
    assert _keys(findings, "ADD-06") == {"system": "high", "addons": "medium", "channel": "low"}
    assert _keys(findings, "ADD-09") == {"smb1": "medium"}
    assert _keys(findings, "ADD-10") == {"issues": "info"}
    system = next(f for f in findings if f.check_id == "ADD-06" and f.key == "system")
    assert system.affected == ["Core 2026.9.2 → 2026.12.0", "OS 17.1 → 17.2"]
    # port checks did not run
    for check_id in ("ADD-02", "ADD-04", "ADD-07", "ADD-08", "NET-01", "NET-02"):
        assert [f.key for f in findings if f.check_id == check_id] == ["needs_host_net"], check_id
    assert [f.key for f in findings if f.check_id == "RTR-02"] == ["needs_tr064"]
    assert not [f for f in findings if f.key == "error"]


def test_addon_rules_on_tidy_installation(config, rules):
    data = supervisor_data()
    details = data["addon_info"]
    del details["abc_tool"], details["local_hub"]
    details["core_samba"]["options"].update(allow_hosts=["192.168.1.50/32"], enabled_shares=["share"])
    details["core_ssh"]["options"].update(password="", server={"tcp_forwarding": False})
    data["/addons"]["addons"] = [a for a in data["/addons"]["addons"] if a["slug"] in details]
    data["/core/info"].update(version="2026.12.0", update_available=False)
    data["/os/info"]["update_available"] = False
    data["/supervisor/info"]["channel"] = "stable"
    data["/resolution/info"]["issues"] = []
    data["/mounts"]["mounts"][0]["version"] = None
    sup, _ = _collect(rules, data)
    findings = run(_facts(config, rules, sup), rules, Texts("de"), NOW)
    for check_id in ("ADD-01", "ADD-03", "ADD-06", "ADD-09", "ADD-10"):
        assert [f.status for f in findings if f.check_id == check_id] == ["ok"], check_id
    assert _keys(findings, "ADD-05") == {"host_network": "info"}


def test_samba_without_password_and_missing_addons(config, rules):
    data = supervisor_data()
    data["addon_info"]["core_samba"]["options"]["password"] = ""
    data["addon_info"]["core_samba"]["options"]["compatibility_mode"] = True
    del data["addon_info"]["core_ssh"]
    data["/addons"]["addons"] = [a for a in data["/addons"]["addons"] if a["slug"] != "core_ssh"]
    data["/mounts"]["mounts"] = []
    sup, _ = _collect(rules, data)
    findings = run(_facts(config, rules, sup), rules, Texts("de"), NOW)
    assert _keys(findings, "ADD-03") == {"no_password": "critical", "wide_hosts": "high", "compat": "medium"}
    assert [(f.status, f.key) for f in findings if f.check_id == "ADD-01"] == [("not_applicable", "no_ssh_addon")]
    assert [(f.status, f.key) for f in findings if f.check_id == "ADD-09"] == [("not_applicable", "no_mounts")]


def test_host_port_rules(config, rules, tmp_path):
    sup, _ = _collect(rules)

    def port(number, **extra):
        base = {"port": number, "kind": "tcp", "http": None, "mqtt_anonymous": None, "label": None, "addon": None,
                "addon_name": None, "ingress": False}
        base.update(extra)
        return base

    def http(auth, title=None):
        return {"status": 200, "auth": auth, "title": title, "server": None}

    open_ports = [
        port(8123, kind="http", http=http("login", "Home Assistant"), label="core"),
        port(4357, kind="http", http=http("none", "Observer"), label="observer"),
        port(22222, kind="ssh", label="dev_ssh"),
        port(1883, kind="mqtt", mqtt_anonymous=True, label="mqtt", addon="core_mosquitto", addon_name="Mosquitto broker"),
        port(8099, kind="http", http=http("none", "Smart Hub"), addon="local_hub", addon_name="Smart Hub", ingress=True),
        port(1984, kind="http", http=http("none", "go2rtc"), addon="x_go2rtc", addon_name="go2rtc"),
        port(7777, addon="local_hub", addon_name="Smart Hub"),
        port(5555),
        port(41234),
        port(8095, kind="http", http=http("unclear", "Player"), addon="x_music_assistant", addon_name="Music Assistant"),
        port(9000, kind="http", http=http("unclear")),
    ]
    host_ports = {"target": "192.168.1.10", "scanned": 65535, "truncated": False, "open": open_ports}
    facts = _facts(config, rules, copy.deepcopy(sup), host_ports=host_ports)
    findings = run(facts, rules, Texts("de"), NOW)
    assert _keys(findings, "ADD-02") == {"open": "medium"}
    assert _keys(findings, "ADD-04") == {"open": "info"}
    assert _keys(findings, "ADD-07") == {"stream": "high", "ingress": "medium", "unclear": "info"}
    assert _keys(findings, "ADD-08") == {"anonymous": "high"}
    assert _keys(findings, "NET-01") == {"unknown": "medium", "control": "medium", "dynamic": "info"}
    net01 = {f.key: f.affected for f in findings if f.check_id == "NET-01"}
    assert net01["unknown"] == ["Port 5555", "Port 9000"] and net01["dynamic"] == ["Port 41234"]
    assert _keys(findings, "NET-02") == {"open": "medium", "unclear": "info"}
    ingress = next(f for f in findings if f.check_id == "ADD-07" and f.key == "ingress")
    assert ingress.affected == ["Smart Hub: Port 8099 (Smart Hub)"]
    # single ports of the host can be marked as harmless, changing ports cannot
    host = {(f.check_id, f.key): f for f in findings if f.check_id in ("NET-01", "NET-02")}
    control = host["NET-01", "control"]
    assert control.entries == [{"id": "NET-01.control:host:7777", "label": "Smart Hub: Port 7777", "accepted": False}]
    assert [e["id"] for e in host["NET-01", "unknown"].entries] == ["NET-01.unknown:host:5555", "NET-01.unknown:host:9000"]
    assert not host["NET-01", "dynamic"].entries
    assert host["NET-02", "open"].entries[0] == {
        "id": "NET-02.open:host:4357", "label": "Port 4357 (Observer)", "accepted": False, "href": "http://192.168.1.10:4357",
    }
    facts["accepted"] = ["NET-01.control:host:7777", "NET-01.unknown:host:5555"]
    marked = {(f.check_id, f.key): f for f in run(facts, rules, Texts("de"), NOW) if f.check_id == "NET-01"}
    control = marked["NET-01", "control"]
    assert (control.severity, control.weight, control.affected) == ("info", 0, []) and control.accepted == ["Smart Hub: Port 7777"]
    assert control.evidence == "Alle Einträge sind als unproblematisch markiert."
    unknown = marked["NET-01", "unknown"]
    assert (unknown.severity, unknown.affected, unknown.accepted) == ("medium", ["Port 9000"], ["Port 5555"])
    assert unknown.evidence.startswith("1 von ")
    for item in (control.to_dict(), unknown.to_dict()):
        assert fixes.guide(item, Texts("de"), rules)["title"] == "Offenen Port am Host klären"
    assert fixes.guide(marked["NET-01", "dynamic"].to_dict(), Texts("de"), rules) is None
    # an app that serves its control port to the own machine only: no finding from that version on
    assert rules["addon_local_ports"] == [{"match": "smart_hub", "port": 7777, "from": "3.6.8"}]
    del facts["accepted"]
    hub = next(a for a in facts["addons"] if a["slug"] == "local_hub")
    hub["slug"] = open_ports[6]["addon"] = "local_smart_hub"
    facts["host_ports"]["open"] = open_ports
    for version, key in (("3.6.7", "outdated"), ("3.6.8", None), ("4.0.3-beta.192", None), (None, "control")):
        hub["version"] = version
        keys = _keys(run(facts, rules, Texts("de"), NOW), "NET-01")
        assert {"control", "outdated"} & set(keys) == ({key} if key else set()), version
    # an older version: the update is the remedy
    hub["version"] = "3.6.7"
    old = next(f for f in run(facts, rules, Texts("de"), NOW) if (f.check_id, f.key) == ("NET-01", "outdated"))
    assert (old.severity, old.affected) == ("medium", ["Smart Hub: Port 7777"])
    assert old.title == "Steuer-Port am Host offen, App veraltet" and old.recommendation == "App auf Version 3.6.8 oder neuer aktualisieren."
    assert old.evidence.endswith("Ab Version 3.6.8 bedient die App nur noch den eigenen Rechner.")
    assert old.entries == [{"id": "NET-01.outdated:host:7777", "label": "Smart Hub: Port 7777", "accepted": False}]
    steps = fixes.guide(old.to_dict(), Texts("de"), rules)
    assert steps["title"] == "App aktualisieren" and [link["href"] for link in steps["links"]] == ["/config/updates", "/config/apps"]

    async def pages():
        app = create_app(config, tmp_path / "data", dev=True)
        _, doc, _ = evaluate(facts, rules, Texts("de"), NOW)
        app[APP]["store"].save("20261214-230000", doc, facts)
        item = next(f for f in doc["findings"] if (f["check_id"], f["key"]) == ("NET-01", "outdated"))
        async with TestClient(TestServer(app)) as client:
            report = await (await client.get("/report/20261214-230000?embed=1")).text()
            page = await (await client.get(f"/fix/20261214-230000/{item['id']}")).text()
        return item, report, page

    # the report leads to the steps, the entry can be marked there
    item, report, page = asyncio.run(pages())
    assert f'href="../fix/20261214-230000/{item["id"]}"' in report
    assert "App aktualisieren" in page and 'name="entry" value="NET-01.outdated:host:7777"' in page
    open_ports[6]["port"] = 9999  # another port of the same app still counts
    assert "control" in _keys(run(facts, rules, Texts("de"), NOW), "NET-01")

    host_ports["open"] = [open_ports[0], port(1883, kind="mqtt", mqtt_anonymous=False, label="mqtt")]
    facts = _facts(config, rules, copy.deepcopy(sup), host_ports=host_ports)
    facts["questionnaire"]["third_parties"] = "yes"
    findings = run(facts, rules, Texts("de"), NOW)
    for check_id in ("ADD-02", "ADD-04", "ADD-07", "ADD-08", "NET-01", "NET-02"):
        assert [f.status for f in findings if f.check_id == check_id] == ["ok"], check_id
