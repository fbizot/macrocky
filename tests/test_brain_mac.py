# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
The Mac side of the brain (accel.py, llm.py): choices and plumbing, checked
on any system, without a GPU, a model or a Mac.
"""
import os
import subprocess
import sys
import threading
import time
import types

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brain"))

import accel  # noqa: E402
import llm  # noqa: E402


def test_llm_fits_the_memory():
    assert accel.mac_llm(16 * 1024) == accel.MAC_LLM_SMALL
    assert accel.mac_llm(24 * 1024) == accel.MAC_LLM_BIG
    for model in (accel.MAC_LLM_SMALL, accel.MAC_LLM_BIG):
        assert llm.is_hf(model) and llm.thinks(model) and model in accel.MAC_NEEDED_MB


def test_thinking_models():
    assert llm.thinks("gemma4-12b-nodraft") and llm.thinks("qwen3-vl:8b-instruct")
    assert not llm.thinks("gemma3:4b")
    assert not llm.is_hf("gemma4-12b-nodraft")


@pytest.mark.parametrize("mac", [True, False])
def test_server_command(monkeypatch, tmp_path, mac):
    """Mac: model downloaded by llama-server, mapped, small prompt cache."""
    monkeypatch.setattr(accel, "IS_MAC", mac)
    monkeypatch.setattr(llm, "find_server", lambda: "llama-server")
    monkeypatch.setattr(llm, "ollama_files", lambda m: ("model.gguf", "mmproj.gguf"))
    monkeypatch.setattr(llm.subprocess, "run", lambda *a, **k: None)
    monkeypatch.setattr(llm.LlamaServer, "_start", lambda self: None)
    monkeypatch.setattr(llm, "__file__", str(tmp_path / "llm.py"))
    monkeypatch.setattr(llm, "SERVER", None)
    cmd = llm.LlamaServer(accel.MAC_LLM_SMALL if mac else "gemma4-12b-nodraft").cmd
    if mac:
        assert cmd[1:3] == ["-hf", accel.MAC_LLM_SMALL]
        assert "--load-mode" not in cmd and cmd[cmd.index("--cache-ram") + 1] == "256"
    else:
        assert cmd[1:3] == ["-m", "model.gguf"] and cmd[-2:] == ["--mmproj", "mmproj.gguf"]
        assert cmd[cmd.index("--load-mode") + 1] == "none" and "--cache-ram" not in cmd


def test_mlx_whisper_single_thread(monkeypatch):
    """Whatever thread asks, MLX always runs on the same one; the result looks
    like faster-whisper's."""
    seen = []

    def transcribe(audio, **kw):
        seen.append((threading.get_ident(), kw))
        return {"language": "fr", "segments": [{"text": " Rocky.", "start": 0.0, "end": 0.5,
                                                 "words": [{"word": " Rocky.", "start": 0.0, "end": 0.5}]}]}
    core = types.ModuleType("mlx.core")
    core.set_cache_limit = lambda n: None
    mlx = types.ModuleType("mlx")
    mlx.core = core
    whisper = types.ModuleType("mlx_whisper")
    whisper.transcribe = transcribe
    for name, mod in (("mlx", mlx), ("mlx.core", core), ("mlx_whisper", whisper)):
        monkeypatch.setitem(sys.modules, name, mod)
    w = accel.MlxWhisper("small")
    results = []
    threads = [threading.Thread(target=lambda: results.append(w.transcribe(
        np.zeros(16000, np.float32), language="fr", beam_size=1, hotwords="Rocky", word_timestamps=True)))
        for _ in range(3)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len({ident for ident, _ in seen}) == 1
    assert seen[0][1]["initial_prompt"] == "Rocky" and seen[0][1]["path_or_hf_repo"].endswith("whisper-small-mlx")
    segments, info = results[0]
    assert segments[0].text.strip() == "Rocky." and segments[0].words[0].end == 0.5 and info.language == "fr"


@pytest.mark.skipif(os.name == "nt", reason="Windows uses a job object")
def test_server_dies_with_rocky(tmp_path):
    """Rocky killed outright: the model server does not stay behind."""
    code = (f"import sys, subprocess, os, time; sys.path.insert(0, {os.path.dirname(accel.__file__)!r}); import accel\n"
            "p = subprocess.Popen(['sleep', '60'], start_new_session=True, stdout=subprocess.DEVNULL); accel.stop_with_parent(p)\n"
            "print(p.pid, flush=True); time.sleep(0.5); os.kill(os.getpid(), 9)")
    out = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, timeout=20).stdout
    pid = int(out)
    end = time.time() + 5
    while time.time() < end:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        if subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.startswith("Z"):
            return   # dead, not reaped yet
        time.sleep(0.2)
    os.kill(pid, 9)
    pytest.fail("the server is still running")


def test_memory_warning(monkeypatch):
    """On a Mac, macOS's own verdict decides, not the free memory."""
    pytest.importorskip("sounddevice")
    pytest.importorskip("TTS")
    import preflight
    monkeypatch.setattr(accel, "memory_pressure", lambda: 1)
    assert not preflight.ram_low(500, 3000)
    monkeypatch.setattr(accel, "memory_pressure", lambda: 2)
    assert preflight.ram_low(9000, 3000)
    monkeypatch.setattr(accel, "memory_pressure", lambda: None)
    assert preflight.ram_low(500, 3000) and not preflight.ram_low(9000, 3000)


def test_decoder_falls_back_to_cpu(monkeypatch, capsys):
    """Metal refuses XTTS's decoder: it runs on the CPU, the rest stays put."""
    pytest.importorskip("TTS")
    torch = pytest.importorskip("torch")
    import voice_core as vc
    calls = []

    class Decoder:
        def forward(self, latents, g=None):
            calls.append((latents.dtype, latents.device.type))
            if len(calls) == 1:
                raise NotImplementedError("Output channels > 65536 not supported at the MPS device.")
            return latents.sum() + g.sum()

        def cpu(self):
            calls.append("cpu")
    model = types.SimpleNamespace(hifigan_decoder=Decoder(), device="cpu",
                                  args=types.SimpleNamespace(d_vector_dim=512),
                                  gpt=types.SimpleNamespace(text_embedding=torch.nn.Embedding(4, 1024)))
    vc._place_decoder(model)
    assert calls[-1] == "cpu" and "decoder on the CPU" in capsys.readouterr().out
    model.hifigan_decoder.forward(torch.ones(1, 2, 1024, dtype=torch.float16), g=torch.ones(1, 512, 1))
    assert calls[-1] == (torch.float32, "cpu")


def test_language_setting(monkeypatch, tmp_path):
    """ROCKY_LANGUAGE (simulator's selector): below the command line, above the launcher."""
    import brain_settings as bs
    conf = tmp_path / "settings.conf"
    monkeypatch.setattr(bs.load, "__defaults__", (str(conf),))
    assert bs.language_mode() == "mix" and bs.language_mode(fallback="fr") == "fr"
    conf.write_text("ROBOT_HOST=x\nROCKY_LANGUAGE=en\n", encoding="utf-8")
    assert bs.language_mode() == bs.language_mode(fallback="fr") == "en"
    assert bs.language_mode(mode="fr") == "fr" and bs.language_mode(language="fr") == "mix"
    conf.write_text("ROCKY_LANGUAGE=de\n", encoding="utf-8")
    assert bs.language_mode(fallback="fr") == "fr"
