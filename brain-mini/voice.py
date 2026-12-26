# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
voice.py -- Rocky's voice: Piper (about 75 MB, processor only), played here or by the
robot.

A sentence is synthesized while the previous one plays. Where the sound goes:
- Speaker: the sound card of this computer;
- RobotSpeaker: the robot's audio port (robot/rocky_audio_sink.py), also the one of
  the extended simulator;
- Mute: nowhere, but takes the same time (tests).
"""
import collections
import queue
import re
import socket
import threading
import time

import numpy as np

RATE = 24000   # the robot's audio port expects this one
BLOCK_S = 0.02


def resample(audio, rate, to=RATE):
    if rate == to or not len(audio):
        return audio.astype(np.float32)
    t = np.arange(int(len(audio) * to / rate)) * rate / to
    return np.interp(t, np.arange(len(audio)), audio).astype(np.float32)


class _Output:
    """A queue of sound, read in blocks. level: how loud he is now, 0 to 1."""
    latency = 0.0

    def __init__(self):
        self.lock = threading.Lock()
        self.chunks = collections.deque()
        self.level = 0.0
        self.t_end = 0.0     # end of the last sound, as heard

    def push(self, audio):
        with self.lock:
            self.chunks.append(audio)

    def clear(self):
        with self.lock:
            self.chunks.clear()

    def busy(self):
        with self.lock:
            return bool(self.chunks)

    def take(self, n):
        out, filled = np.zeros(n, np.float32), 0
        with self.lock:
            while filled < n and self.chunks:
                c = self.chunks[0]
                k = min(n - filled, len(c))
                out[filled:filled + k] = c[:k]
                filled += k
                if k == len(c):
                    self.chunks.popleft()
                else:
                    self.chunks[0] = c[k:]
        self.level = min(1.0, 4.0 * float(np.sqrt(np.mean(out * out)))) if filled else 0.0
        if filled:
            self.t_end = time.time() + self.latency
        return out

    def close(self):
        pass


class Speaker(_Output):
    def __init__(self, device=None):
        super().__init__()
        import sounddevice as sd
        self.stream = sd.OutputStream(samplerate=RATE, channels=1, dtype="float32", device=device, latency=0.1,
                                      callback=self._callback)
        self.latency = self.stream.latency
        self.stream.start()

    def _callback(self, out, frames, *_):
        out[:, 0] = self.take(frames)

    def close(self):
        self.stream.stop()
        self.stream.close()


class Mute(_Output):
    def __init__(self):
        super().__init__()
        self.running = True
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        n, t = int(RATE * BLOCK_S), time.time()
        while self.running:
            t += BLOCK_S
            wait = t - time.time()
            if wait > 0:
                time.sleep(wait)
            elif wait < -0.2:
                t = time.time()   # late: no burst to catch up
            self.send(self.take(n))

    def send(self, block):
        pass

    def close(self):
        self.running = False


class RobotSpeaker(Mute):
    """The robot's speaker, silences included: the Bluetooth one falls asleep
    without them. Reconnects by itself."""
    latency = 0.4

    def __init__(self, host, port=8091):
        self.address, self.t_try = (host, port), 0.0
        self.sock = socket.create_connection(self.address, timeout=2.0)
        super().__init__()

    def send(self, block):
        if self.sock is None:
            if time.time() - self.t_try < 2.0:
                return
            self.t_try = time.time()
            try:
                self.sock = socket.create_connection(self.address, timeout=1.0)
            except OSError:
                return
        try:
            self.sock.sendall((np.clip(block, -1, 1) * 32767).astype("<i2").tobytes())
        except OSError:
            self.sock = None

    def close(self):
        super().close()
        if self.sock:
            self.sock.close()


class Voice:
    """say(text) queues a sentence; hush() silences him at once."""
    STEPS = {"louder": ("gain", 1.4), "softer": ("gain", 1 / 1.4), "faster": ("speed", 1.15), "slower": ("speed", 1 / 1.15)}
    BOUNDS = {"gain": (0.35, 2.0), "speed": (0.7, 1.5)}

    def __init__(self, model, output, speaker_id=None, speed=1.0, pitch=1.0):
        from piper import PiperVoice
        self.piper = PiperVoice.load(model)
        self.output, self.speaker_id, self.pitch = output, speaker_id, pitch
        self.gain, self.speed, self.base_speed = 1.0, speed, speed
        self.queue = queue.Queue()
        self.turn = 0          # changes at each hush(): what was waiting is dropped
        self.pending = 0
        self.lock = threading.Lock()
        self.t_first = None    # when the first sound of this reply was ready
        threading.Thread(target=self._loop, daemon=True).start()

    def change(self, how):
        if how == "normal":
            self.gain, self.speed = 1.0, self.base_speed
            return
        what, factor = self.STEPS[how]
        low, high = self.BOUNDS[what]
        setattr(self, what, min(high, max(low, getattr(self, what) * factor)))

    def render(self, text):
        """The sound of this text, at RATE. pitch: 1.2 = 20 % higher,
        same speed (spoken slower, then read faster; costs nothing)."""
        from piper import SynthesisConfig
        config = SynthesisConfig(speaker_id=self.speaker_id, length_scale=self.pitch / self.speed)
        parts = [resample(c.audio_float_array, c.sample_rate * self.pitch) for c in self.piper.synthesize(text, syn_config=config)]
        return np.concatenate(parts) if parts else np.zeros(0, np.float32)

    def say(self, text):
        if re.search(r"\w", text):
            with self.lock:
                self.pending += 1
            self.queue.put((self.turn, text))

    def _loop(self):
        while True:
            turn, text = self.queue.get()
            try:
                if turn == self.turn:
                    audio = np.clip(self.render(text) * self.gain, -1, 1)
                    if turn == self.turn:
                        self.t_first = self.t_first or time.time()
                        self.output.push(audio)
                        self.output.push(np.zeros(int(RATE * 0.15), np.float32))
            except Exception as e:  # noqa: BLE001 -- a sentence he cannot say must not leave him mute
                print(f"[voice] sentence skipped: {e}")
            finally:
                with self.lock:
                    self.pending -= 1

    def hush(self):
        self.turn += 1
        self.output.clear()

    def speaking(self, tail=0.0):
        """Is there sound now, or was there less than `tail` seconds ago?"""
        with self.lock:
            waiting = self.pending > 0
        return waiting or self.output.busy() or time.time() < self.output.t_end + tail

    def wait(self):
        while self.speaking():
            time.sleep(0.02)
