# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# macOS port by fbizot, https://github.com/fbizot/macrocky
"""
piper_voice.py -- Rocky's light voice, "Pierre" (--light-voice): Piper, on the
processor. The GPU is left to the LLM, and XTTS-v2 is not loaded. It is not
Rocky's usual voice, and cannot clone one.

It answers to the same calls as the XTTS model (inference_stream, inference),
so that brain/voice_core.py does not know the difference. The voices (75 MB
each) download on the first start.

Voices: rhasspy/piper-voices on Hugging Face. Pierre comes from the UPMC
recordings (CC BY-SA 4.0). It only speaks French: Ryan speaks for him in English.
"""
import types

import numpy as np
import torch

REPO = "rhasspy/piper-voices"
# language -> (file, speaker number in a file that holds several, speed when Rocky's is 0.9)
VOICES = {"fr": ("fr/fr_FR/upmc/medium/fr_FR-upmc-medium.onnx", 1, 1.12),
          "en": ("en/en_US/ryan/medium/en_US-ryan-medium.onnx", None, 1.0)}
ROCKY_SPEED = 0.9   # (as in rocky_voice.py)
RATE = 24000        # voice_core.TTS_RATE


def fetch(language):
    """Path of the voice, downloaded if needed."""
    from huggingface_hub import hf_hub_download
    path = VOICES[language][0]
    paths = []
    for name in (path, path + ".json"):
        try:
            paths.append(hf_hub_download(REPO, name, local_files_only=True))
        except Exception:  # noqa: BLE001 -- not there yet
            print(f"[init] downloading the light voice ({name.rsplit('/', 1)[1]})...")
            paths.append(hf_hub_download(REPO, name))
    return paths[0]


def resample(audio, rate, to=RATE):
    from math import gcd
    from scipy.signal import resample_poly
    if rate == to or not len(audio):
        return audio.astype(np.float32)
    g = gcd(rate, to)
    return resample_poly(audio, to // g, rate // g).astype(np.float32)


class PiperTTS:
    light = True   # nothing invented after the text: no check of the end (see rocky_voice.py)
    device = "cpu"
    # what voice_core.tts_settings reads; Piper has no use for them
    config = types.SimpleNamespace(length_penalty=1.0, repetition_penalty=1.0, top_k=0, top_p=1.0)

    def __init__(self):
        self.voices = {}

    def _voice(self, language):
        if language not in self.voices:
            from piper import PiperVoice
            self.voices[language] = PiperVoice.load(fetch(language))
        return self.voices[language]

    def inference_stream(self, text, language, gpt=None, spk=None, speed=ROCKY_SPEED, **_):
        """The sound, sentence by sentence."""
        from piper import SynthesisConfig
        language = language if language in VOICES else "en"
        _, speaker, usual = VOICES[language]
        config = SynthesisConfig(speaker_id=speaker, length_scale=ROCKY_SPEED / (usual * max(speed, 0.1)))
        for chunk in self._voice(language).synthesize(text, syn_config=config):
            yield torch.from_numpy(np.clip(resample(chunk.audio_float_array, chunk.sample_rate), -1.0, 1.0))

    def inference(self, text, language, gpt=None, spk=None, **settings):
        parts = list(self.inference_stream(text, language, **settings))
        return {"wav": torch.cat(parts) if parts else torch.zeros(0)}
