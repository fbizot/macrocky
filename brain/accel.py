# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# macOS port: MacRocky fork.
"""
accel.py -- Everything that depends on the computer running the brain:
Windows + NVIDIA (the author's setup, unchanged) or a Mac with Apple Silicon.

On a Mac the CPU and the GPU share the same memory, so there is no "VRAM" to
watch: what counts is the memory left on the whole machine. Who runs where:

    LLM      llama.cpp, Metal (Homebrew's llama-server)
    voice    XTTS-v2, PyTorch on the GPU (MPS)
    hearing  Whisper, MLX on the GPU
    the rest (VAD, faces, voice recognition) on the CPU, as on Windows

No torch at import time: light scripts can use this module.
"""
import concurrent.futures
import importlib.util
import os
import subprocess
import sys
import time
import types

IS_MAC = sys.platform == "darwin"
IS_WINDOWS = os.name == "nt"

if IS_MAC:
    # An operation missing from PyTorch's Metal backend runs on the CPU
    # instead of stopping Rocky. Must be set before torch is imported.
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

# LLM by memory size. 16 GB: the E4B model (4.6 GB) leaves room for the voice,
# Whisper and macOS. The 12B (7.2 GB), the model of the author's tests, would
# fill a 16 GB Mac to the brim: from 24 GB up only. Both see images. "owner/repo:quant" names are
# downloaded by llama-server itself (no Ollama needed).
MAC_LLM_SMALL = "ggml-org/gemma-4-E4B-it-GGUF:Q4_0"
MAC_LLM_BIG = "ggml-org/gemma-4-12B-it-GGUF:Q4_0"
MAC_BIG_FROM_GB = 20
# Free memory wanted at launch, in MB (estimates: LLM file + image module +
# context, and ~3 GB for Python, XTTS and Whisper).
MAC_NEEDED_MB = {MAC_LLM_SMALL: 8500, MAC_LLM_BIG: 11500}

# Whisper size -> weights converted for MLX
MLX_WHISPER = {"tiny": "mlx-community/whisper-tiny-mlx", "base": "mlx-community/whisper-base-mlx",
               "small": "mlx-community/whisper-small-mlx", "medium": "mlx-community/whisper-medium-mlx-8bit",
               "large-v3": "mlx-community/whisper-large-v3-mlx",
               "large-v3-turbo": "mlx-community/whisper-large-v3-turbo", "turbo": "mlx-community/whisper-turbo"}


# ------------------------------------------------------------------- memory

def ram_mb():
    """(available, total) memory in MB, through psutil, or None."""
    try:
        import psutil
        m = psutil.virtual_memory()
        return m.available // 2 ** 20, m.total // 2 ** 20
    except Exception:  # noqa: BLE001
        return None


def memory_pressure():
    """macOS's own verdict: 1 normal, 2 tight, 4 critical (it is swapping);
    None elsewhere. Better than free memory, which macOS always keeps low."""
    if not IS_MAC:
        return None
    try:
        return int(subprocess.run(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                                  capture_output=True, text=True, timeout=5).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def mac_llm(total_mb=None):
    """Default LLM for this Mac (see MAC_LLM_*)."""
    if total_mb is None:
        total_mb = (ram_mb() or (0, 0))[1]
    return MAC_LLM_BIG if total_mb >= MAC_BIG_FROM_GB * 1024 else MAC_LLM_SMALL


# -------------------------------------------------------------------- torch

def torch_device(wanted="auto"):
    """"cuda", "mps" or "cpu"."""
    import torch
    if wanted != "auto":
        return wanted
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def empty_cache():
    """Gives back the GPU memory PyTorch keeps in reserve."""
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    elif torch.backends.mps.is_available():
        torch.mps.empty_cache()


# ------------------------------------------------------------------ hearing

class MlxWhisper:
    """Whisper on the Mac's GPU (MLX), with the part of faster-whisper's
    interface the brain uses: transcribe() -> (segments, info).

    All calls go through one thread: MLX ties its GPU queue to the thread
    that created it, while the brain transcribes from several (early
    transcription, keepwarm, end-of-voice check)."""

    def __init__(self, name="small"):
        self.repo = MLX_WHISPER.get(name, name)
        self._pool = concurrent.futures.ThreadPoolExecutor(1, thread_name_prefix="mlx-whisper")

    def transcribe(self, audio, language=None, condition_on_previous_text=False, word_timestamps=False,
                   hotwords=None, beam_size=1, **_):
        # beam_size: MLX's Whisper only decodes with beam_size=1, the brain's setting.
        # hotwords: faster-whisper puts them where an initial prompt goes.
        return self._pool.submit(self._run, audio, language, condition_on_previous_text, word_timestamps,
                                 hotwords).result()

    def _run(self, audio, language, condition, words, hotwords):
        import mlx.core as mx
        import mlx_whisper
        # MLX keeps freed buffers for itself: capped, the memory is shared with the LLM
        mx.set_cache_limit(256 * 2 ** 20)
        r = mlx_whisper.transcribe(audio, path_or_hf_repo=self.repo, language=language, verbose=None,
                                   condition_on_previous_text=condition, word_timestamps=words,
                                   initial_prompt=hotwords)
        segments = [types.SimpleNamespace(
            text=s["text"], start=s["start"], end=s["end"],
            words=[types.SimpleNamespace(word=w["word"], start=w["start"], end=w["end"]) for w in s.get("words", [])])
            for s in r["segments"]]
        return segments, types.SimpleNamespace(language=r.get("language"))


def load_whisper(name, compute_type):
    """Whisper on the best device: NVIDIA, Mac GPU (MLX), else the CPU."""
    if IS_MAC and importlib.util.find_spec("mlx_whisper"):
        return MlxWhisper(name)
    from faster_whisper import WhisperModel
    import torch
    if torch.cuda.is_available():
        return WhisperModel(name, device="cuda", compute_type=compute_type)
    print("[init] no GPU for whisper: on the CPU (slower)")
    return WhisperModel(name, device="cpu", compute_type="int8")


def vad_session():
    """The Silero VAD shipped with faster-whisper. On a Mac its file is opened
    directly: importing faster-whisper would load a second OpenMP library next
    to PyTorch's, which can abort the program."""
    if not IS_MAC:
        from faster_whisper.vad import get_vad_model
        return get_vad_model().session
    import onnxruntime
    root = os.path.dirname(importlib.util.find_spec("faster_whisper").origin)
    opts = onnxruntime.SessionOptions()
    opts.inter_op_num_threads = opts.intra_op_num_threads = 1
    opts.enable_cpu_mem_arena = False
    opts.log_severity_level = 4
    return onnxruntime.InferenceSession(os.path.join(root, "assets", "silero_vad_v6.onnx"),
                                        providers=["CPUExecutionProvider"], sess_options=opts)


# ------------------------------------------------------------ camera, keys

def open_webcam(index):
    """cv2.VideoCapture on a webcam, with the system's own backend."""
    import cv2
    backend = cv2.CAP_DSHOW if IS_WINDOWS else cv2.CAP_AVFOUNDATION if IS_MAC else cv2.CAP_ANY
    return cv2.VideoCapture(int(index), backend)


def getwch():
    """One key, without Enter (msvcrt.getwch, on every system)."""
    if IS_WINDOWS:
        import msvcrt
        return msvcrt.getwch()
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)   # Ctrl+C still works
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def enter_pressed(seconds):
    """Waits `seconds`; True if Enter was pressed (macOS, Linux)."""
    import select
    if not sys.stdin or not sys.stdin.isatty():
        time.sleep(seconds)
        return False
    if select.select([sys.stdin], [], [], seconds)[0]:
        sys.stdin.readline()
        return True
    return False


# ---------------------------------------------------------------- processes

def stop_with_parent(proc):
    """macOS, Linux: a tiny shell watches this process and stops `proc` once
    it is gone, however it died (window closed, kill -9). The equivalent of
    llm.kill_with_parent on Windows."""
    script = 'while kill -0 "$1" 2>/dev/null && kill -0 "$2" 2>/dev/null; do sleep 1; done; kill "$2" 2>/dev/null'
    return subprocess.Popen(["/bin/sh", "-c", script, "sh", str(os.getpid()), str(proc.pid)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
