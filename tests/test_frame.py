"""Shared page frame (Habitron UI) and the help: copies in step, every help topic is an anchor of the documentation."""

import asyncio
import re
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from smart_inspector.web import docs
from smart_inspector.web.app import create_app

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "smart_inspector"
TEMPLATES = APP / "smart_inspector" / "web" / "templates"
DOCS = APP / "DOCS.md"


def test_help_topics_are_anchors_of_the_documentation():
    anchors = docs.anchors(docs.load())
    assert {"bedienung", "uebersicht", "umfang", "punktzahl", "bericht", "schweregrade", "gesamtwert", "archiv", "beheben", "aenderungen", "rechte-der-app", "einstellungen", "angaben-zur-anlage", "router-zugang", "optionen-der-app", "regelwerk", "regelwerk-aktualisieren", "online-abfragen"} <= anchors
    pages = sorted(p for p in TEMPLATES.glob("*.html.j2") if p.name != "base.html.j2")
    assert len(pages) == 8
    for page in pages:
        text = page.read_text(encoding="utf-8")
        own = re.findall(r"{% block help %}([^{]*){% endblock %}", text)
        assert len(own) == 1, page.name  # every page names its topic
        for topic in own + re.findall(r'data-help="([^"]*)"', text):
            assert topic in anchors, (page.name, topic)
    base = (TEMPLATES / "base.html.j2").read_text(encoding="utf-8")
    assert '<body class="hb{% block body_class %}{% endblock %}{{ " hb-embed" if bare }}" data-help="{% block help %}bedienung{% endblock %}">' in base


def test_anchors_and_escaping_of_the_documentation():
    assert docs.anchor("Online-Abfragen") == "online-abfragen" and docs.anchor("Rechte der App") == "rechte-der-app"
    assert docs.anchor("Größe & Übersicht (Änderung)") == "groesse-uebersicht-aenderung"
    hostile = (
        "# T <script>alert(1)</script>\n\n<img src=x onerror=alert(1)> [x](javascript:alert(1)) [y](data:text/html,x)\n"
        '[ok](https://example.org/?a=1&b="2) **fett `c<d`**\n\n| A | <b>B</b> |\n|---|---|\n| 1 | <i>2</i> |\n\n- <u>p</u>\n\n### U <s>\n'
    )
    (section,) = docs.render(hostile)
    html = section["html"]
    assert section["title"] == "T <script>alert(1)</script>" and re.fullmatch(r"[a-z0-9-]+", section["anchor"])
    assert set(re.findall(r"</?([a-z0-9]+)", html)) == {"p", "a", "b", "code", "div", "table", "thead", "tbody", "tr", "th", "td", "ul", "li", "h3"}
    assert re.findall(r'href="([^"]*)"', html) == ["https://example.org/?a=1&amp;b=&quot;2"]
    assert "[x](javascript:alert(1))" in html and "&lt;img src=x onerror=alert(1)&gt;" in html and "<b>fett <code>c&lt;d</code></b>" in html
    assert '<h3 id="u-s">U &lt;s&gt;</h3>' in html


def test_the_handbook_parts_of_the_documentation():
    # the handbook frame of Habitron UI: pictures from the app, steps with their result, where in the app, keys, glossary
    source = "\n".join(
        [
            "## A",
            "",
            "In der App: Menü › A",
            "",
            "<!-- bild: archiv | Bild <b> -->",
            "",
            "<!-- bild-telefon: uebersicht-telefon | T1 -->",
            "<!-- bild-telefon: bericht-telefon | T2 -->",
            "",
            "1. Tun → Ergebnis",
            "2. Weiter",
            "",
            '<kbd>F1</kbd> [B](#b) [x](#X"y)',
            "",
            "## Glossar",
            "",
            "- **Befund** (Befunde, Befunds): Erklärung",
            "- **Heimnetz**: Das Netz",
        ]
    )
    a, glossary = docs.render(source)
    html = a["html"]
    assert '<p class="hb-where">In der App: Menü › A</p>' in html
    # width and height are the picture's own
    assert re.search(r'<figure class="hb-shot"><img src="\./static/doc-archiv\.png" width="1280" height="[1-9]\d+" alt="Bild &lt;b&gt;">', html)
    assert "data:" not in html and "base64" not in html
    assert html.count('<figure class="hb-shot hb-phone">') == 2 and html.count('<div class="hb-shots">') == 1
    assert '<ol class="hb-howto"><li>Tun<span class="hb-then">Ergebnis</span></li><li>Weiter</li></ol>' in html
    assert '<kbd>F1</kbd> <a href="#b">B</a> [x](#X&quot;y)' in html
    assert glossary["html"] == (
        '<dl class="hb-glossary"><dt id="g-befund" data-terms="Befunde, Befunds">Befund</dt><dd>Erklärung</dd>'
        '<dt id="g-heimnetz">Heimnetz</dt><dd>Das Netz</dd></dl>'
    )


def test_every_picture_and_link_of_the_documentation_is_there():
    source = DOCS.read_text(encoding="utf-8")
    pictures = re.findall(r"<!-- *bild(?:-telefon)?: *([a-z0-9-]+)", source)
    assert len(pictures) > 8 and all(docs.picture_path(name).is_file() for name in pictures)
    sections = docs.render(source)
    html = "".join(s["html"] for s in sections)
    targets = docs.anchors(sections)
    assert not [t for t in re.findall(r'href="#([^"]+)"', html) if t not in targets]
    # .hb-then draws the arrow itself; a second one reads "→ →"
    assert not re.findall(r'class="hb-then">\s*(?:→|&rarr;|-&gt;)', html)


def test_help_page_is_built_from_the_documentation_of_the_app(config, tmp_path):
    # one source: the file Home Assistant shows; the image build copies it into the package
    assert docs.path() == DOCS and not (APP / "smart_inspector" / "DOCS.md").exists()
    assert "COPY DOCS.md /app/smart_inspector/DOCS.md" in (APP / "Dockerfile").read_text(encoding="utf-8")
    assert "!DOCS.md" in (APP / ".dockerignore").read_text(encoding="utf-8").split()
    source = DOCS.read_text(encoding="utf-8")
    sections = docs.render(source)
    # chapters (# and ##) are sections, parts (###) their h3; every heading one anchor
    titles = re.findall(r"^#{1,3} +(.+?) *$", source, flags=re.MULTILINE)
    chapters = re.findall(r"^#{1,2} +(.+?) *$", source, flags=re.MULTILINE)
    assert len(titles) == len(docs.anchors(sections)) > 30 and [s["title"] for s in sections] == chapters
    assert sections[-1]["title"] == docs.GLOSSARY

    async def go():
        async with TestClient(TestServer(create_app(config, tmp_path / "data", dev=True))) as client:
            page = await client.get("/help")
            html = await page.text()
            assert page.status == 200 and page.headers["Content-Security-Policy"] == (await client.get("/")).headers["Content-Security-Policy"]
            assert '<body class="hb hb-doc" data-help="bedienung">' in html and '<footer class="hb-actionbar">' in html
            # the pictures are loaded from the app, none stands in the page; every one is there
            pictures = re.findall(r'<img src="([^"]+)"', html[html.index('<main class="hb-content">'):])
            assert len(pictures) > 8 and "data:image/png" not in html and len(html) < 400_000
            for src in pictures:
                assert re.fullmatch(r"\./static/doc-[a-z0-9-]+[.]png", src), src
                picture = await client.get("/" + src[2:])
                assert picture.status == 200 and picture.content_type == "image/png", src
            assert '<a href="./help" class="active" aria-current="page">' in html and ">Dokumentation</h1>" in html
            for section in sections:
                assert f'<section class="hb-card hb-prose" id="{section["anchor"]}">' in html and section["html"] in html
            assert '<h3 id="regelwerk-aktualisieren">' in html and "nav_" not in html
            # nothing but the two scripts of the frame, no style attribute
            assert html.count("<script") == 2 and " style=" not in html and not re.search(r"<[a-z][^>]* on[a-z]+=", html)
            # the help link uses the same relative root as every other link of the page
            for path in ("/", "/settings"):
                other = await (await client.get(path)).text()
                assert r'HabitronUI.text = { help: "Hilfe", close: "Schlie\u00dfen",' in other  # labels of the help panel
                assert r'discard: { title: "\u00c4nderungen verwerfen?", body: "Die \u00c4nderungen sind noch nicht gespeichert.", go: "Verwerfen", stay: "Zur\u00fcck" },' in other
                assert r'busy: { done: "Fertig.", failed: "Fehlgeschlagen. Bitte erneut versuchen.", close: "Schlie\u00dfen" } };' in other
                assert "return './help?embed=1#' + topic;" in other and 'href="./help"' in other and 'href="./archive"' in other
            # inside the help panel: the same sections without the frame
            bare = await client.get("/help?embed=1")
            inner = await bare.text()
            assert bare.headers["Content-Security-Policy"] == page.headers["Content-Security-Policy"]
            assert '<body class="hb hb-doc hb-embed" data-help="bedienung">' in inner and inner.count("<script") == 1 and " style=" not in inner
            assert "<header" not in inner and "<nav" not in inner and "<footer" not in inner and "window.HabitronUI" in inner
            for section in sections:
                assert f'<section class="hb-card hb-prose" id="{section["anchor"]}">' in inner and section["html"] in inner

    asyncio.run(go())


def test_shared_files_are_one_version_and_fit_into_the_page():
    css = (TEMPLATES / "habitron-ui.css").read_text(encoding="utf-8")
    script = (TEMPLATES / "habitron-ui.js").read_text(encoding="utf-8")
    version = re.search(r"Habitron UI (\d+\.\d+\.\d+)", css).group(1)
    assert f"Habitron UI {version}" in script
    # both are written into the page as they are
    assert "</style" not in css.lower() and "</script" not in script.lower()
    # nothing fetched from the style: a picture stands in the style itself
    assert css.count("url(") == css.count('url("data:image/svg+xml,') and "@import" not in css


def test_form_rows_carry_the_row_class_of_the_shared_style():
    # fields stand in the shared form: a label for every field, no rows of the app's own
    for page in TEMPLATES.glob("*.html.j2"):
        text = page.read_text(encoding="utf-8")
        assert 'class="row' not in text, page.name
    text = _template("fix.html.j2")
    assert '<label for="f-{{ field.name }}">{{ field.label }}</label>' in text
    assert text.count('id="f-{{ field.name }}"') == 2 and '<div class="hb-form">' in text


def test_fix_page_is_built_from_the_shared_components():
    text = _template("fix.html.j2")
    assert 'class="card' not in text and text.count('<table class="hb-table hb-roomy">') == 3
    # the finding keeps the severity mark of the report inside a shared card
    assert '<h2><span class="hb-badge hb-sev-{{ finding.severity }}">' in text and "facts" not in text
    assert '<dl class="hb-kv hb-plain">' in text and '<dd class="hb-long"><strong>{{ finding.recommendation }}</strong></dd>' in text
    assert '<label class="hb-check"><input type="checkbox" name="understood" value="1" required>' in text
    assert text.count('<td class="hb-pick"><input type="checkbox"') == 2
    assert text.count(" data-hb-guard>") == 2
    # saving the ticks works once one changed; the change itself and the recheck are no saves
    assert text.count(" data-hb-save>") == 1 and '<button type="submit" class="hb-btn" data-hb-save>{{ t("web.accept_save") }}' in text
    # one main action per screen, in the action bar: the change on a fix, the recheck on a guide
    actions = text[text.index("{% block actions %}"):]
    assert 'form="fix" class="hb-btn hb-primary"' in actions and 'form="recheck" class="hb-btn hb-primary"' in actions
    assert 'id="recheck"><input type="hidden" name="csrf"' in text
    assert text.count("hb-primary") == 3 and '<button type="submit" class="hb-btn" data-hb-save>{{ t("web.accept_save") }}</button>' in text  # bar twice, confirming a change


def test_settings_page_is_built_from_the_shared_components():
    text = (TEMPLATES / "settings.html.j2").read_text(encoding="utf-8")
    for old in ('class="pcard', 'class="row', 'class="note', 'class="buttons', 'class="primary"', 'class="check', 'class="kv"', 'class="muted"'):
        assert old not in text, old
    # every card folds, one of them is open at a time
    assert text.count('<details class="hb-card" name="settings" id="') == 7 and "<section" not in text and " open" not in text
    assert text.count("<summary>") == 7 and text.count("</details>") == 7
    assert text.count('<div class="hb-form hb-wide">') == 3 and text.count('<div class="hb-form">') == 1
    assert text.count('<label class="hb-option"><input type="checkbox"') == 8 and '<dl class="hb-kv">' in text
    # every field of a form row has its label
    for field in re.findall(r'<(?:select|input) id="([^"]+)"', text):
        assert f'<label for="{field}">' in text, field
    # buttons follow the fields, the only main action is in the action bar
    assert '</span></label>\n    <div class="hb-buttons">' in text and text.count('<div class="hb-buttons">') == 1
    assert text.count("hb-primary") == 1 and 'form="settings" class="hb-btn hb-primary"' in text


def test_clearing_the_router_login_asks_first():
    text = (TEMPLATES / "settings.html.j2").read_text(encoding="utf-8")
    assert '<button type="submit" form="router-clear" class="hb-btn hb-danger" data-hb-ask="clear-ask">' in text
    dialog = text[text.index("{% block dialogs %}"):]
    assert '<div class="hb-modal-back" id="clear-ask" hidden>' in dialog
    assert 'role="dialog" aria-modal="true"' in dialog and 't("web.router_login_clear_ask")' in dialog
    assert '<button type="button" class="hb-btn" data-hb-close>{{ t("web.cancel") }}</button>' in dialog
    assert '<form method="post" action="settings/router" id="router-clear"><input type="hidden" name="csrf" value="{{ csrf }}"></form>' in dialog
    assert '<button type="submit" form="router-clear" class="hb-btn hb-danger">{{ t("web.delete") }}</button>' in dialog
    assert "<script" not in text


def test_dialogs_stand_beside_the_page_and_forms_guard_their_changes():
    base = (TEMPLATES / "base.html.j2").read_text(encoding="utf-8")
    assert base.index("</footer>") < base.index("{% block dialogs %}") < base.index("<script>{{ hb_js|safe }}</script>", base.index("</footer>"))
    assert 'discard: { title: {{ t("web.discard_title")|tojson }}' in base
    text = (TEMPLATES / "settings.html.j2").read_text(encoding="utf-8")
    # one form around every card that takes input, one save button for it in the action bar; test and delete always work
    assert text.count("<form ") == 2 and text.count(" data-hb-guard>") == 1
    form = text[text.index('<form method="post" action="settings" id="settings" autocomplete="off" data-hb-guard>'):text.index("</form>")]
    assert form.count('<details class="hb-card" name="settings" id="') == 6 and 'id="optionen"' not in form
    assert form.count('type="submit"') == 2 and "data-hb-save" not in form
    assert text.count("data-hb-save") == 1 and '<button type="submit" form="settings" class="hb-btn hb-primary" data-hb-save>' in text
    pages = "".join(path.read_text(encoding="utf-8") for path in TEMPLATES.glob("*.j2"))
    assert pages.count("data-hb-save") == 3

OLD_CLASSES = ('class="pcard', 'class="note', 'class="fold', 'class="buttons', 'class="button', 'class="primary"', 'class="check',
               'class="kv"', 'class="muted"', 'class="rows"', 'class="bar"', 'class="link"', 'class="tablewrap"', "<table>")


def _template(name: str) -> str:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    for old in OLD_CLASSES:
        assert old not in text, (name, old)
    return text


def test_overview_is_built_from_the_shared_components():
    text = _template("index.html.j2")
    # a running check shows as a dialog over the page; its buttons are free when the check has ended
    dialog = text[text.index("{% block dialogs %}"):]
    assert '<div class="hb-modal-back" id="progress" data-hb-wait hidden>' in dialog
    assert '<button type="button" class="hb-btn" id="progress-close" disabled>{{ t("web.close") }}</button>' in dialog
    assert '<button type="button" class="hb-btn hb-primary" id="progress-open" disabled>{{ t("web.open_report") }}</button>' in dialog
    assert "HabitronUI.openDialog(back);" in text and "close.disabled = false;" in text and "location.href = 'view/' + s.report_id;" in text
    assert '{% if status.state == "running" %}<div class="hb-note">{{ t("web.running") }}</div>{% endif %}' in text
    assert '<div class="hb-progress" id="fill" style="--hb-value: {{ status.percent }}%"><span></span></div>' in text
    assert "fill.style.setProperty('--hb-value', s.percent + '%');" in text
    # score shield and chips stay the page's own content inside the card
    assert '<section class="hb-card result" data-help="punktzahl">' in text and '<div class="hero" data-help="gesamtwert">' in text
    assert "total_" not in text and "total_" not in (APP / "smart_inspector" / "report" / "templates" / "report.html.j2").read_text(encoding="utf-8")
    assert '<details class="hb-card" data-help="umfang">' in text and '<dl class="hb-kv">' in text
    assert text.count("hb-primary") == 2  # the bar and the dialog of a check


def test_actions_that_take_time_wait_in_a_dialog():
    base = _template("base.html.j2")
    assert 'busy: { done: {{ t("web.wait_done")|tojson }}, failed: {{ t("web.wait_failed")|tojson }}, close: {{ t("web.close")|tojson }} } };' in base
    assert "data-si-wait" not in base and 'id="wait"' not in base  # the dialog is the one of the shared script
    marks = {
        "settings.html.j2": 'name="do" value="test" class="hb-btn" data-hb-busy="{{ t("web.router_test_title") }}" data-hb-busy-text="{{ t("web.router_test_run") }}" data-hb-busy-hash="router"',
        "view.html.j2": 'action="../router/{{ report_id }}" class="hb-buttons" data-hb-busy="{{ t("web.tr064") }}"',
        "rules.html.j2": 'action="rules" class="hb-buttons" data-hb-busy="{{ t("web.nav_rules") }}"',
        "fix.html.j2": 'form="fix" class="hb-btn hb-primary" data-hb-busy="{{ t("web.fix_title") }}"',
    }
    for name, mark in marks.items():
        text = _template(name)
        assert mark in text and text.count("data-hb-busy=") == 1, name
        # a field named action would hide the address of the form from the script
        assert 'name="action"' not in text, name
    # without a message in the address the page names what counts as the result
    assert '<div class="hb-note hb-bad" data-hb-result>{{ router_error }}' in _template("view.html.j2")


def test_rules_page_is_built_from_the_shared_components():
    text = _template("rules.html.j2")
    assert text.count('<section class="hb-card">') == 2 and text.count('<dl class="hb-kv">') == 2 and text.count('<dd class="hb-long">') == 2
    assert '<form method="post" action="rules" class="hb-buttons" data-hb-busy=' in text and '<button type="submit" class="hb-btn">' in text


def test_report_page_is_built_from_the_shared_components():
    text = _template("view.html.j2")
    assert '<details class="hb-card" id="router" data-help="router-zugang"' in text and '<p class="hb-sub">{{ t("web.tr064_text", host=router_host) }}</p>' in text
    assert '<form method="post" action="../router/{{ report_id }}" class="hb-buttons" data-hb-busy=' in text
    assert text.count("hb-primary") == 2  # either the query or the way to the settings
    # help topics inside the embedded report; the frame names the topic for everything else in it
    assert '<iframe class="report" id="report" data-help="bericht" src=' in text
    report = (APP / "smart_inspector" / "report" / "templates" / "report.html.j2").read_text(encoding="utf-8")
    assert re.findall(r'data-help="([^"]*)"', report) == ["bericht", "beheben", "punktzahl", "gesamtwert", "schweregrade", "schweregrade"]
    assert '<div class="verdict" data-help="gesamtwert">' in report
    # one line above the content; versions and scope stand with the method; ids use the shared cell
    assert report.count('class="hb-lead"') == 2 and "scanner_version" not in report[: report.index("<details")]
    assert report.count('<td class="hb-id">') == 6 and 'class="id"' not in report
    assert '<div class="hb-note hb-warn">{{ t("ui.fixed_note", n=fixed_count) }}</div>' in report


def test_archive_is_built_from_the_shared_components():
    text = _template("archive.html.j2")
    assert '<div class="hb-tablewrap">' in text and '<table class="hb-table hb-roomy" data-hb-open=".hb-open">' in text and '<span class="hb-dot{{' in text
    # deleting asks first: the button opens the dialog, the dialog's button sends the form of the row
    assert 'id="del-{{ loop.index }}"' in text and 'class="hb-btn hb-danger hb-sm" data-hb-ask="ask-{{ loop.index }}"' in text
    dialogs = text[text.index("{% block dialogs %}"):]
    assert '<div class="hb-modal-back" id="ask-{{ loop.index }}" hidden>' in dialogs and "data-hb-close" in dialogs
    assert '<button type="submit" form="del-{{ loop.index }}" class="hb-btn hb-danger">' in dialogs


def test_changes_stand_at_their_finding_and_report():
    assert not (TEMPLATES / "fixes.html.j2").exists() and '"changes"' not in _template("base.html.j2")
    text = _template("fix.html.j2")
    card = text[text.index("{% for e in changes %}"):text.index("</section>\n{% endfor %}")]
    assert '<section class="hb-card" data-help="aenderungen">' in card
    assert '<span class="hb-h2-end"><span class="hb-badge{{ states.get(e.state, "") }}">' in card
    assert '<table class="hb-table hb-roomy">' in card and card.count('class="hb-buttons"') == 2
    # taking a change back asks first
    assert 'id="undo-{{ loop.index }}" class="hb-buttons">' in card and 'class="hb-btn hb-danger" data-hb-ask="ask-{{ loop.index }}"' in card
    dialogs = text[text.index("{% block dialogs %}"):]
    assert '<button type="submit" form="undo-{{ loop.index }}" class="hb-btn hb-danger">' in dialogs and 't("web.fix_undo_ask")' in dialogs
    # the request to confirm stands between the table and its button
    assert card.index('<div class="hb-tablewrap">') < card.index('<div class="hb-note hb-warn">') < card.index('class="hb-btn hb-primary"')
    # the report lists its changes above itself, folded; the archive counts them
    view = _template("view.html.j2")
    assert '<details class="hb-card" id="changes" data-help="aenderungen"' in view and view.index('id="changes"') < view.index('<iframe class="report"')
    assert '<a class="hb-btn hb-sm hb-open" href="../fix/{{ report_id }}/{{ e.finding_id }}">' in view
    assert '<th>{{ t("web.fix_changes") }}</th>' in _template("archive.html.j2")


def test_app_stylesheet_holds_own_content_only():
    css = (TEMPLATES / "ui.css").read_text(encoding="utf-8")
    # no tokens of its own, no rules for bare elements or for the classes the shared stylesheet replaced
    assert ":root" not in css and "var(--hb-" in css and not re.search(r"var\(--(?!hb-)", css)
    for old in (".pcard", ".note", ".fold", ".form", ".buttons", ".button", ".rows", ".kv", ".dot", ".bar ", ".badge", ".card", "#"):
        assert old not in css, old
    assert not re.search(r"(?m)^\s*(?:button|select|input|table|h[1-6]|details|main|footer)\b", css)
    # every class of its own is used by a page
    pages = "".join(p.read_text(encoding="utf-8") for p in TEMPLATES.glob("*.j2"))
    for name in set(re.findall(r"\.(?!hb\b)([a-z][a-z-]*)", re.sub(r"/\*.*?\*/", "", css))):
        assert re.search(rf'[" ]{name}[" ]', pages), name
