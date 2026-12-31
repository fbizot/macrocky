# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
eye_process.py -- the round screen, simulated. A separate process, as on the Pi.

Runs the real robot/display/display_main.py with a fake gc9a01 module: the
images meant for the SPI screen are written to stdout: a length, the drawing as
JSON (see watch(), empty for the other skins), then the raw 240x240 RGB image.
Started by screen.py, not by hand.
"""
import json
import os
import struct
import sys
import time
import types

import numpy as np

W = H = 240
_out = os.fdopen(os.dup(1), "wb", buffering=0)
sys.stdout = sys.stderr            # the prints of the skins must not mix with the images
_drawn = {}                        # what the "rocky" skin drew since the last image


def watch(skin):
    """Notes the shapes the "rocky" skin draws, so that a phone can draw the very
    same eyes, sharp at its own size. In pixels of the 240x240 screen:
    eyes: [x, y, width, height, radius, cut, top_cut, brow, inner, tilt], see _eye;
    stars: [x, y, size]; color: RGB; eq: [strength, levels, peaks], see _eq."""
    def note(name, key):
        real = getattr(skin, name)

        def noted(self, *args):
            _drawn.setdefault(key, []).append([round(float(v), 3) for v in args])
            return real(self, *args)
        setattr(skin, name, noted)

    note("_eye", "eyes")
    note("_star", "stars")
    real_tint, real_eq = skin._tint, skin._eq

    def tint(self, s):
        color = real_tint(self, s)
        _drawn["color"] = [round(float(v)) for v in color]
        return color

    def eq(self, *args):
        img = real_eq(self, *args)
        levels = self._eq_levels(time.time())
        _drawn["eq"] = [round(min(1.0, float(self._shape["eq"])), 3), [round(v, 3) for v in levels],
                        [round(float(v), 3) for v in self._eq_peaks]]
        return img
    skin._tint, skin._eq = tint, eq


class GC9A01:
    def __init__(self, *_a, **_k):
        self.on = True

    def _send(self, img):
        drawing = json.dumps(_drawn, separators=(",", ":")).encode() if self.on and "eyes" in _drawn else b""
        _drawn.clear()
        data = memoryview(struct.pack(">I", len(drawing)) + drawing + (img if self.on else np.zeros_like(img)).tobytes())
        try:
            while data:
                data = data[_out.write(data):]
        except BrokenPipeError:    # the simulator stopped
            os._exit(0)

    def backlight(self, on):
        self.on = bool(on)

    def blit(self, rgb):
        self._send(np.ascontiguousarray(rgb, dtype=np.uint8))

    def blit565(self, buf):
        v = buf.astype(np.uint16)
        self._send(np.stack([(v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3], axis=-1).astype(np.uint8))

    def fill(self, color=(0, 0, 0)):
        img = np.empty((H, W, 3), np.uint8)
        img[:] = color
        self._send(img)

    def close(self):
        self.fill()


def main():
    fake = types.ModuleType("gc9a01")
    fake.GC9A01, fake.WIDTH, fake.HEIGHT = GC9A01, W, H
    sys.modules["gc9a01"] = fake
    robot = sys.argv[1]
    sys.path[:0] = [os.path.join(robot, "display"), robot]
    sys.argv = ["display_main.py"]
    import display_main
    import skin_state
    import skins
    watch(skins._TwinEyesRenderer)
    # 20 images/s: enough for the 3D view, and light on the CPU
    sys.argv += [skin_state.read_skin_name(), "20"]
    display_main.main()


if __name__ == "__main__":
    main()
