# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Language list of the simulators: what the brain will read, and no text left in English."""
import json
import os
import re
from html.parser import HTMLParser

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "sim")


@pytest.fixture
def language(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(SIM)
    import rocky_language
    monkeypatch.setattr(rocky_language, "PATH", str(tmp_path / "settings.conf"))
    return rocky_language


def test_nothing_picked(language):
    assert language.read() is None


def test_choice_keeps_the_other_settings(language):
    with open(language.PATH, "w", encoding="utf-8") as f:
        f.write("# my robot\nROBOT_HOST=localhost\nROCKY_LANGUAGE=en\nVIDEOS_DIR=\n")
    language.write("fr")
    assert language.read() == "fr"
    with open(language.PATH, encoding="utf-8") as f:
        assert f.read() == "# my robot\nROBOT_HOST=localhost\nVIDEOS_DIR=\nROCKY_LANGUAGE=fr\n"


def test_unknown_language_is_refused(language):
    with pytest.raises(ValueError):
        language.write("fr\nROBOT_HOST=elsewhere")
    assert language.read() is None


def test_brain_reads_the_same_file(language, monkeypatch, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("brain_settings_for_test", os.path.join(ROOT, "brain", "brain_settings.py"))
    brain = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brain)
    monkeypatch.undo()
    assert brain.PATH == language.PATH
    monkeypatch.setattr(language, "PATH", str(tmp_path / "settings.conf"))
    language.write("fr")
    assert brain.load(language.PATH)["ROCKY_LANGUAGE"] == "fr"


# ---------------------------------------------------------------- translations
def french():
    with open(os.path.join(SIM, "i18n.js"), encoding="utf-8") as f:
        table = f.read().split("const FR = {")[1].split("\n};")[0]
    strings = re.findall(r'"(?:[^"\\]|\\.)*"(?=\s*:)', table)
    return {json.loads(s) for s in strings}


class Texts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip, self.found = 0, []

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")
        self.found += [v for k, v in attrs if k in ("title", "placeholder")]

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style")

    def handle_data(self, data):
        if not self.skip:
            self.found.append(data)


@pytest.mark.parametrize("page", ["index.html", "emote.html"])
def test_every_text_has_a_french_version(page):
    with open(os.path.join(SIM, page), encoding="utf-8") as f:
        html = f.read()
    known = french()
    sentences = " ".join(re.sub(r"</?\w+>", "", k) for k in known)     # <b> and <code> cut a sentence in pieces
    parser = Texts()
    parser.feed(html)
    texts = [" ".join(t.split()) for t in parser.found]
    missing = [t for t in texts if re.search(r"[A-Za-z]{3}", t) and t not in known and t not in sentences]
    assert missing == []
    calls = [json.loads(s) for s in re.findall(r'\bT\(("(?:[^"\\]|\\.)*")[,)]', html)]
    assert len(calls) > 5
    assert [c for c in calls if c not in known] == []


def test_extended_page_has_both_languages():
    with open(os.path.join(SIM, "extended", "web", "app.js"), encoding="utf-8") as f:
        text = f.read().split("const TEXT = {")[1].split("\n};")[0]
    en, fr = text.split("\n  fr: {")
    keys = [set(re.findall(r"(?:^|[{,])\s*(\w+): ['\"]", part)) for part in (en.replace("  en: {", ""), fr)]
    assert keys[0] == keys[1] and "language" in keys[0]
