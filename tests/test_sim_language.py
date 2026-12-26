# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Language list of the extended simulator: what the brain will read, and both languages complete."""
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "sim")


@pytest.fixture
def language(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(SIM)
    from extended import language as module
    monkeypatch.setattr(module, "PATH", str(tmp_path / "settings.conf"))
    return module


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


@pytest.mark.parametrize("page", ["index.html", "studio.html"])
def test_extended_pages_have_both_languages(page):
    web = os.path.join(SIM, "extended", "web")
    with open(os.path.join(web, page), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(web, re.search(r'src="/sim/web/(\w+\.js)"', html)[1]), encoding="utf-8") as f:
        text = f.read().split("const TEXT = {")[1].split("\n};")[0]
    en, fr = text.split("\n  fr: {")
    keys = [set(re.findall(r"(?:^|[{,])\s*(\w+): (?:['\"]|\(?[\w, ]+\)? =>)", part)) for part in (en.replace("  en: {", ""), fr)]
    assert keys[0] == keys[1]
    assert set(re.findall(r'data-(?:t|title)="(\w+)"', html)) <= keys[0]
