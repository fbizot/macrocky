# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Microphone of the extended simulator (sim/extended/microphone.py)."""
import os
import socket
import sys
import time
import wave

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, "sim"))      # after robot/: both have a server.py

from extended import microphone  # noqa: E402
from extended.microphone import BEFORE_BLOCKS, BLOCK, HOLD_BLOCKS, Gate, Microphone  # noqa: E402


def block(level):
    return (np.sin(np.arange(BLOCK) * 0.3) * level * 1.414 * 32767).astype(np.int16)


def test_gate_sends_the_sentence_and_what_surrounds_it():
    gate = Gate()
    sent = [len(gate.pass_through(block(v))) // (BLOCK * 2) for v in [0.002] * 40 + [0.1] * 20 + [0.002] * 60]
    assert sum(sent[:40]) == 0
    assert sent[40] == BEFORE_BLOCKS + 1
    assert sum(sent) == BEFORE_BLOCKS + 20 + HOLD_BLOCKS - 1
    assert sent[-1] == 0


def test_gate_gets_used_to_a_steady_noise_but_not_to_a_sentence():
    gate = Gate()
    noise = [bool(gate.pass_through(block(0.02))) for _ in range(1200)]     # a fan, one minute
    assert not any(noise[-100:])
    assert gate.pass_through(block(0.15))
    gate = Gate()
    assert all(gate.pass_through(block(0.1)) for _ in range(300))           # 15 s without a pause


def test_brain_receives_the_sound_then_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(microphone, "RATE", 16000 * 20)     # 20 times faster
    path = str(tmp_path / "voice.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000 * 20)
        w.writeframes(b"".join(block(v).tobytes() for v in [0.001] * 10 + [0.1] * 20 + [0.001] * 40))
    mic = Microphone(path)
    srv = mic.serve("127.0.0.1", 0)
    with socket.create_connection(srv.getsockname(), timeout=1.0) as s:
        got = 0
        with pytest.raises(TimeoutError):
            while True:
                got += len(s.recv(65536))
        assert got == (BEFORE_BLOCKS + 20 + HOLD_BLOCKS - 1) * BLOCK * 2
        assert mic.connected
    for _ in range(100):                                    # noticed without having anything to send
        if not mic.connected:
            break
        time.sleep(0.02)
    assert not mic.connected
    srv.close()
