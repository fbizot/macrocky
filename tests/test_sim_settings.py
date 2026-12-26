# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Language and name picked in the extended simulator: what the brain will read, and both languages complete."""
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "sim")


@pytest.fixture
def settings(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(SIM)
    from extended import settings as module
    monkeypatch.setattr(module, "PATH", str(tmp_path / "settings.conf"))
    return module


def test_nothing_picked(settings):
    assert settings.language() is None


def test_choice_keeps_the_other_settings(settings):
    with open(settings.PATH, "w", encoding="utf-8") as f:
        f.write("# my robot\nROBOT_HOST=localhost\nROCKY_LANGUAGE=en\nVIDEOS_DIR=\n")
    settings.set_language("fr")
    assert settings.language() == "fr"
    with open(settings.PATH, encoding="utf-8") as f:
        assert f.read() == "# my robot\nROBOT_HOST=localhost\nVIDEOS_DIR=\nROCKY_LANGUAGE=fr\n"


def test_unknown_language_is_refused(settings):
    with pytest.raises(ValueError):
        settings.set_language("fr\nROBOT_HOST=elsewhere")
    assert settings.language() is None


def test_brain_reads_the_same_file(settings, monkeypatch, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("brain_settings_for_test", os.path.join(ROOT, "brain", "brain_settings.py"))
    brain = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brain)
    monkeypatch.undo()
    assert brain.PATH == settings.PATH
    monkeypatch.setattr(settings, "PATH", str(tmp_path / "settings.conf"))
    settings.set_language("fr")
    settings.set_name("l'Étoile")
    assert brain.load(settings.PATH) == {"ROCKY_LANGUAGE": "fr", "ROCKY_NAME": "L'Étoile"}


def test_rename_and_back(settings):
    assert settings.name() == "Rocky"
    settings.set_language("fr")
    settings.set_name(" nova ")
    assert settings.name() == "Nova" and settings.language() == "fr"
    settings.set_name("")
    with open(settings.PATH, encoding="utf-8") as f:
        assert f.read() == "ROCKY_LANGUAGE=fr\n"
    settings.set_name("Zoé")
    settings.set_name("Rocky")
    assert settings.name() == "Rocky"


@pytest.mark.parametrize("name", ["A", "R2D2", "Jean Paul", "Nova-", "a" * 21, "No\nROBOT_HOST=x", "Nova#", None, 3])
def test_wrong_names_are_refused(settings, name):
    settings.set_name("Zoé")
    with pytest.raises(ValueError):
        settings.set_name(name)
    assert settings.name() == "Zoé"


@pytest.mark.parametrize("page", ["index.html", "studio.html", "emotes.html"])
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
