# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
microphone.py -- the robot's microphone, simulated: TCP 8092, 16-bit mono PCM
at 16 kHz, sent only while there is something to hear (docs/protocol.md).

The sound comes from this computer's microphone, opened only while a brain
listens, or from a WAV file (16-bit mono, 16 kHz) for tests.
"""
import select
import socket
import threading
import time
import wave
from collections import deque

import numpy as np

RATE = 16000
BLOCK = 800                 # 50 ms
BEFORE_BLOCKS = 6           # sent ahead of the sound: the start of a word is quiet
HOLD_BLOCKS = 24            # kept open after the sound: a sentence has pauses
MIN_LEVEL = 0.008           # RMS, 0..1
OVER_NOISE = 3.0


class Gate:
    """Lets the sound through only when it stands out from the noise of the room."""

    def __init__(self):
        self.noise, self.hold = 0.003, 0
        self.before = deque(maxlen=BEFORE_BLOCKS)

    def pass_through(self, pcm):
        """One block (int16) -> the bytes to send, empty in silence."""
        level = float(np.sqrt(np.mean((pcm / 32768.0) ** 2)))
        if level > max(MIN_LEVEL, OVER_NOISE * self.noise):
            opening, self.hold = self.hold == 0, HOLD_BLOCKS
        else:
            opening, self.hold = False, max(0, self.hold - 1)
        # The noise is learned fast when it drops, slowly when it rises (more slowly during a sentence)
        self.noise = max(1e-4, min(level, self.noise * (1.003 if self.hold else 1.02)) if level > self.noise
                         else self.noise + 0.2 * (level - self.noise))
        if not self.hold:
            self.before.append(pcm.tobytes())
            return b""
        ahead = b"".join(self.before) if opening else b""
        self.before.clear()
        return ahead + pcm.tobytes()


class Microphone:
    def __init__(self, wav=None):
        self.wav, self.connected = wav, False
        self.sd = None
        if not wav:
            try:
                import sounddevice
                self.sd = sounddevice
            except (ImportError, OSError) as e:
                print(f"[MIC] No microphone ({e}): pip install sounddevice to let him hear you.")

    def serve(self, host, port):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((host, port))
        srv.listen(1)
        threading.Thread(target=self._loop, args=(srv,), daemon=True).start()
        return srv

    def _loop(self, srv):
        while True:
            conn, _ = srv.accept()
            conn.settimeout(5.0)
            self.connected = True
            print("[MIC] The brain is listening.")
            try:
                self._listen(conn)
            except Exception as e:  # noqa: BLE001 -- unplugged, refused, brain gone: wait for the next one
                print(f"[MIC] Stopped ({e})")
            finally:
                conn.close()
                self.connected = False
                print("[MIC] Closed.")

    def _blocks(self):
        if self.wav:
            with wave.open(self.wav) as w:
                if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
                    raise ValueError("the WAV file must be 16-bit mono at 16 kHz")
                while data := w.readframes(BLOCK):
                    yield np.frombuffer(data.ljust(BLOCK * 2, b"\0"), np.int16)
                    time.sleep(BLOCK / RATE)
            while True:
                yield np.zeros(BLOCK, np.int16)
                time.sleep(BLOCK / RATE)
        if not self.sd:
            raise RuntimeError("no microphone")
        with self.sd.RawInputStream(samplerate=RATE, blocksize=BLOCK, channels=1, dtype="int16") as stream:
            silent = 0
            while True:
                pcm = np.frombuffer(bytes(stream.read(BLOCK)[0]), np.int16)
                silent = 0 if pcm.any() else silent + 1
                if silent == 60:
                    print("[MIC] Only zeros: allow the terminal to use the microphone in the system's privacy settings.")
                yield pcm

    def _listen(self, conn):
        gate = Gate()
        for pcm in self._blocks():
            # He sends nothing: something to read means that he left
            if select.select([conn], [], [], 0)[0] and not conn.recv(64):
                return
            data = gate.pass_through(pcm)
            if data:
                conn.sendall(data)
