# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
body.py -- The movements Rocky can make without seeing: turns, a few steps, dance,
gestures, postures. All go through brain/hexapod_link.py, so the safeguards of the
robot apply (docs/protocol.md): nothing moves until you hand over control (L1 + B).
"""
import threading
import time

import rocky_moves as moves

# About 38 degrees per second when turning, two steps per second (rocky_moves.py)
MOVES = {
    "turn_left": lambda link: link.turn("left", 1.6, 1.0),
    "turn_right": lambda link: link.turn("right", 1.6, 1.0),
    "turn_around": lambda link: link.turn("left", 4.7, 1.0),
    "step_forward": lambda link: link.walk(1.5, 0.6),
    "step_back": lambda link: link.walk(1.5, 0.6, backward=True),
}
EMOTES = {"hello": "wave", "stamp": "foot_stomp", "strong": "aggressive_stance"}
LOOKS = {"look_up": 1.0, "look_down": 0.0}
DANCE_S = 12.0
FACE_EVERY_S = 0.4   # the eye forgets him after 1.5 s without news (robot/rocky_face.py)


class Body:
    def __init__(self, link, voice_level=lambda: 0.0):
        self.link, self.voice_level = link, voice_level
        self.state = "standby"      # standby, listening, thinking, speaking
        self.expression = (None, 0.0)
        self.moving = None
        self.lock = threading.Lock()
        threading.Thread(target=self._face, daemon=True).start()

    def why_not(self):
        """What keeps him from moving: "control", "lying", or None."""
        if not self.link.autonomous:
            return "control"
        if not (self.link.status() or {}).get("standing"):
            return "lying"
        return None

    def do(self, kind):
        """Starts the movement and returns at once. A new one replaces the old one."""
        self.stop()
        t = threading.Thread(target=self._run, args=(kind,), daemon=True)
        with self.lock:
            self.moving = t
        t.start()

    def _run(self, kind):
        try:
            if kind in MOVES:
                MOVES[kind](self.link)
            elif kind in EMOTES:
                self.link.wait_still()
                self.link.send("rocky_emote", name=EMOTES[kind])
            elif kind in LOOKS:
                self.link.look_tilt(LOOKS[kind])
            elif kind == "dance":
                self._dance()
        finally:
            with self.lock:
                if self.moving is threading.current_thread():
                    self.moving = None

    def _dance(self):
        self.link.wait_still()
        halt, me = self.link.halt_seq, threading.current_thread()
        self.link.send("rocky_dance", style="hula", period=2.0, amp=1.0)
        end = time.time() + DANCE_S
        while time.time() < end and self.moving is me and self.link.autonomous and not self.link.halted_since(halt):
            time.sleep(0.05)
        if self.moving is me:   # else stop(), or the next movement, already ended it
            self.link.send("rocky_dance")

    def stop(self):
        with self.lock:
            was, self.moving = self.moving, None
        if was is not None:
            self.link.abort()
            self.link.send("rocky_dance", quiet=True)
            was.join(timeout=1.0)
        return was is not None

    def express(self, text, seconds=3.0):
        name = moves.expression_from_line(text)
        if name:
            self.expression = (name, time.time() + seconds)

    def _face(self):
        last, t_last = None, 0.0
        while True:
            now = time.time()
            expr = self.expression[0] if now < self.expression[1] else None
            face = (self.state, expr)
            if face != last or self.state == "speaking" or now - t_last > FACE_EVERY_S:
                self.link.send("rocky_face", quiet=True, state=self.state, level=round(self.voice_level(), 2),
                               look=None if self.state == "standby" else "ahead", expr=expr)
                last, t_last = face, now
            time.sleep(1 / 15)
