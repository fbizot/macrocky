# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
ears.py -- What you say, written down while you speak.

A voice detector (Silero, 2 MB) says when someone talks. Kroko (streaming Zipformer,
70 MB, through sherpa-onnx) writes down the words as they come: when you stop, only the
last one is left. While Rocky speaks the microphone is ignored, or he would answer
himself.
"""
import collections
import os
import queue
import tempfile
import threading
import time

import numpy as np

RATE = 16000
BLOCK_S = 0.1
# Silence that ends a sentence. Shorter cuts you off when you look for a word.
END_SILENCE_S = 0.6
BEFORE_S = 0.4        # sound kept from before the detector noticed you
AFTER_S = 0.8         # silence added after it, without waiting for it
MAX_SENTENCE_S = 20.0
# His name is a rare word: without this push, "Rocky" became "Croquis" or "Roquet"
NAME_PUSH = 2.5


def recognizer(folder, name="Rocky", threads=1):
    import sherpa_onnx
    f = {k: os.path.join(folder, k + ".onnx") for k in ("encoder", "decoder", "joiner")}
    tokens = os.path.join(folder, "tokens.txt")
    # The pushed words are cut like the model's own: it wants its vocabulary with scores
    with open(tokens, encoding="utf-8") as t:
        pieces = [line.rsplit(" ", 1)[0] for line in t.read().split("\n") if line]
    work = tempfile.mkdtemp(prefix="rocky_ears_")
    vocabulary, words = os.path.join(work, "bpe.vocab"), os.path.join(work, "words.txt")
    with open(vocabulary, "w", encoding="utf-8") as t:
        t.writelines(f"{p}\t{-i}\n" for i, p in enumerate(pieces))
    with open(words, "w", encoding="utf-8") as t:
        t.write("\n".join(dict.fromkeys((name, "Rocky"))) + "\n")
    return sherpa_onnx.OnlineRecognizer.from_transducer(
        tokens=tokens, **f, num_threads=threads, sample_rate=RATE, feature_dim=80, decoding_method="modified_beam_search",
        max_active_paths=4, hotwords_file=words, hotwords_score=NAME_PUSH, modeling_unit="bpe", bpe_vocab=vocabulary)


def voice_detector(path, end_silence=END_SILENCE_S):
    import sherpa_onnx
    c = sherpa_onnx.VadModelConfig()
    c.silero_vad.model = path
    c.silero_vad.threshold = 0.5
    c.silero_vad.min_silence_duration = end_silence
    c.silero_vad.min_speech_duration = 0.15
    c.silero_vad.max_speech_duration = MAX_SENTENCE_S
    c.sample_rate = RATE
    return sherpa_onnx.VoiceActivityDetector(c, buffer_size_in_seconds=60)


class Microphone:
    """The microphone, in blocks of BLOCK_S at 16 kHz."""

    def __init__(self, device=None):
        import sounddevice as sd
        self.blocks = queue.Queue()
        self.stream = sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=int(RATE * BLOCK_S),
                                     device=device, callback=lambda data, *_: self.blocks.put(data[:, 0].copy()))
        self.stream.start()

    def read(self):
        """The next block, or None if there is none for now."""
        try:
            return self.blocks.get(timeout=0.5)
        except queue.Empty:
            return None

    def close(self):
        self.stream.stop()
        self.stream.close()


class WavMicrophone:
    """A recording instead of the microphone, at the pace of real time (tests)."""

    def __init__(self, path, tail_s=2.0):
        import soundfile as sf
        audio, rate = sf.read(path, dtype="float32", always_2d=True)
        audio = audio[:, 0]
        if rate != RATE:
            t = np.arange(int(len(audio) * RATE / rate)) * rate / RATE
            audio = np.interp(t, np.arange(len(audio)), audio).astype(np.float32)
        self.audio = np.concatenate([audio, np.zeros(int(tail_s * RATE), np.float32)])
        self.pos, self.t0 = 0, time.time()

    def read(self):
        if self.pos >= len(self.audio):
            time.sleep(BLOCK_S)
            return None
        self.pos += int(RATE * BLOCK_S)
        time.sleep(max(0.0, self.t0 + self.pos / RATE - time.time()))
        return self.audio[self.pos - int(RATE * BLOCK_S):self.pos]

    @property
    def finished(self):
        return self.pos >= len(self.audio)

    def close(self):
        pass


class Ears:
    """Sentences, one by one: on_sentence(text), called from the listening thread.
    deaf(): True while Rocky speaks. on_start(): someone begins to talk."""

    def __init__(self, recog, detector, mic, on_sentence, deaf=lambda: False, on_start=None):
        self.recog, self.detector, self.mic = recog, detector, mic
        self.on_sentence, self.deaf, self.on_start = on_sentence, deaf, on_start
        self.running = True
        self.stream = None
        self.before = collections.deque(maxlen=round(BEFORE_S / BLOCK_S))
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def start(self):
        self.thread.start()

    def _read(self, audio):
        if len(audio):
            self.stream.accept_waveform(RATE, audio)
        while self.recog.is_ready(self.stream):
            self.recog.decode_stream(self.stream)

    def _forget(self):
        self.stream = None
        self.before.clear()
        self.detector.reset()
        while not self.detector.empty():
            self.detector.pop()

    def feed(self, block):
        """One block of sound. Returns the sentence that just ended, or None."""
        self.detector.accept_waveform(block)
        talking = self.detector.is_speech_detected()
        if self.stream is None:
            self.before.append(block)
            if talking:
                self.stream = self.recog.create_stream()
                self._read(np.concatenate(self.before))
                if self.on_start:
                    self.on_start()
            return None
        self._read(block)
        if talking:
            return None
        self._read(np.zeros(int(RATE * AFTER_S), np.float32))   # pushes the last words out
        self.stream.input_finished()
        self._read(np.zeros(0, np.float32))
        text = self.recog.get_result(self.stream).strip()
        self._forget()
        return text or None

    def _loop(self):
        was_deaf = False
        while self.running:
            block = self.mic.read()
            if self.deaf():
                was_deaf = True
            elif block is not None:
                if was_deaf:   # his own voice was in there: start afresh
                    self._forget()
                    was_deaf = False
                text = self.feed(block)
                if text:
                    self.on_sentence(text)

    def stop(self):
        self.running = False
        self.thread.join(timeout=2)
        self.mic.close()
