# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""The simulated round screen, and what a phone needs to show the same eye (/sim/eye)."""
import importlib
import json
import os
import sys
import time

import pytest

pytest.importorskip("PIL")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "sim"))      # after robot/: both have a server.py

import rocky_face  # noqa: E402
import robot_state  # noqa: E402
import skin_state  # noqa: E402
from extended.screen import Eye  # noqa: E402


def wait(eye, wanted, seconds=8.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        _, picture = eye.latest
        if picture and wanted(picture):
            return picture
        time.sleep(0.02)
    raise AssertionError(f"not seen: {eye.latest[0]} images")


def test_the_drawing_follows_the_eye():
    """The screen process reads its state files in robot/: what was there is put back."""
    importlib.reload(rocky_face)     # another test may have left its own FACE_PATH there
    paths = [p for p in (robot_state.STATE_PATH, skin_state.STATE_PATH, rocky_face.FACE_PATH)]
    before = {p: open(p, "rb").read() if os.path.exists(p) else None for p in paths}
    eye = None
    try:
        robot_state.write_state(True)
        skin_state.write_skin_name("rocky")
        eye = Eye(os.path.join(ROOT, "robot"))
        d = json.loads(wait(eye, lambda p: isinstance(p, str) and json.loads(p)["eyes"][0][3] > 60))
        left, right = d["eyes"]
        assert len(left) == len(right) == 10 and 50 < left[0] < right[0] < 190
        assert min(d["color"]) > 230

        shown = [0.0]

        def seen(test):
            def check(p):
                # Kept alive as the brain does, not at each look
                if time.monotonic() - shown[0] > 0.5:
                    shown[0] = time.monotonic()
                    rocky_face.write_face("standby", look="ahead", expr=expr)
                return isinstance(p, str) and test(json.loads(p))
            return check
        expr = "happy"
        wait(eye, seen(lambda d: d["eyes"][0][5] > 0.9))            # smiling eyes
        expr, shown[0] = "amazed", 0.0
        wait(eye, seen(lambda d: len(d.get("stars", [])) == 2))
        expr, shown[0] = "dj", 0.0
        wait(eye, seen(lambda d: d.get("eq", [0])[0] > 0.9 and len(d["eq"][1]) == 4))
        skin_state.write_skin_name("hal")                           # no drawing: the image itself
        assert wait(eye, lambda p: isinstance(p, bytes))[:2] == b"\xff\xd8"
    finally:
        if eye:
            eye.close()
        for p, data in before.items():
            if data is None:
                if os.path.exists(p):
                    os.remove(p)
            else:
                with open(p, "wb") as f:
                    f.write(data)
