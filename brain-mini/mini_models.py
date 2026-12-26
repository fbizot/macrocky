# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Mini brain by fbizot, https://github.com/fbizot/macrocky
"""
mini_models.py -- Downloads what the mini brain needs, in brain-mini/models. Can be run
again: only what is missing downloads.

    .venv/bin/python mini_models.py            # French (about 3.1 GB)
    .venv/bin/python mini_models.py en         # English
    .venv/bin/python mini_models.py --list     # what is there
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")

LLM = ("ggml-org/gemma-4-E2B-it-GGUF", "gemma-4-E2B-it-Q4_0.gguf", 2.84)
_EARS = ("tokens.txt", "encoder.onnx", "decoder.onnx", "joiner.onnx")
EARS = {"fr": "csukuangfj/sherpa-onnx-streaming-zipformer-fr-kroko-2025-08-06",
        "en": "csukuangfj/sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06"}
DETECTOR = ("csukuangfj/vad", "silero_vad.onnx")
VOICES_REPO = "rhasspy/piper-voices"
# name -> (file in VOICES_REPO, number of the speaker in a file that holds several,
# speed, pitch)
VOICES = {"pierre": ("fr/fr_FR/upmc/medium/fr_FR-upmc-medium.onnx", 1, 1.12, 1.0),
          "pierre-high": ("fr/fr_FR/upmc/medium/fr_FR-upmc-medium.onnx", 1, 1.18, 1.25),
          "gilles": ("fr/fr_FR/gilles/medium/fr_FR-gilles-medium.onnx", None, 1.12, 1.5),
          "siwis": ("fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx", None, 1.05, 1.0),
          "ryan": ("en/en_US/ryan/medium/en_US-ryan-medium.onnx", None, 1.0, 1.0)}
DEFAULT_VOICE = {"fr": "pierre", "en": "ryan"}


def llm_path():
    return os.path.join(MODELS, "llm", LLM[1])


def ears_path(language):
    return os.path.join(MODELS, f"ears-{language}")


def detector_path():
    return os.path.join(MODELS, "detector", DETECTOR[1])


def voice_path(name):
    return os.path.join(MODELS, "voices", VOICES[name][0])


def _wanted(ears, voice):
    """[(what, size in GB, repo, files, folder)]"""
    return [("thinking (Gemma 4 E2B)", LLM[2], LLM[0], [LLM[1]], os.path.join(MODELS, "llm")),
            (f"hearing (Kroko, {ears})", 0.07, EARS[ears], list(_EARS), ears_path(ears)),
            ("voice detector (Silero)", 0.002, DETECTOR[0], [DETECTOR[1]], os.path.join(MODELS, "detector")),
            (f"voice ({voice})", 0.07, VOICES_REPO, [VOICES[voice][0], VOICES[voice][0] + ".json"], os.path.join(MODELS, "voices"))]


def missing(ears, voice):
    return [w for w in _wanted(ears, voice) if not all(os.path.exists(os.path.join(w[4], f)) for f in w[3])]


def fetch(ears, voice):
    from huggingface_hub import hf_hub_download
    for what, size, repo, files, folder in missing(ears, voice):
        print(f"\nDownloading: {what}, {size:g} GB")
        for f in files:   # (written under another name until it is complete)
            hf_hub_download(repo, f, local_dir=folder)


def main():
    words = sys.argv[1:]
    unknown = [w for w in words if w not in (*EARS, *VOICES, "--list")]
    if unknown:
        sys.exit(f"Unknown: {', '.join(unknown)} (fr, en, a voice: {', '.join(VOICES)}, or --list)")
    language = "en" if "en" in words else "fr"
    voice = next((w for w in words if w in VOICES), DEFAULT_VOICE[language])
    left = missing(language, voice)
    if "--list" in words:
        for w in _wanted(language, voice):
            print(f"  {'missing' if w in left else 'OK     '}  {w[0]}, {w[1]:g} GB")
        return
    fetch(language, voice)
    print("Models ready.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nInterrupted: run it again to go on.")
