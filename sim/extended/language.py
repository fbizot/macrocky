# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Language picked in the extended simulator (French or English): its page, and Rocky himself.

Kept as ROCKY_LANGUAGE in brain/settings.conf, where the brain reads its local
settings. No such line: nobody picked, the brain keeps its own default.
"""
import os

LANGUAGES = ("en", "fr")
KEY = "ROCKY_LANGUAGE"
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "brain", "settings.conf")


def _lines():
    try:
        with open(PATH, encoding="utf-8") as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return []


def _is_key(line):
    return line.split("=", 1)[0].strip() == KEY and "=" in line


def read():
    """'en', 'fr', or None when nobody picked."""
    values = [line.split("=", 1)[1].strip().strip("\"'") for line in _lines() if _is_key(line)]
    return values[-1] if values and values[-1] in LANGUAGES else None


def write(language):
    """Keeps every other line of the file."""
    if language not in LANGUAGES:
        raise ValueError(f"unknown language: {language!r}")
    lines = [line for line in _lines() if not _is_key(line)] + [f"{KEY}={language}"]
    with open(PATH + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(PATH + ".tmp", PATH)
