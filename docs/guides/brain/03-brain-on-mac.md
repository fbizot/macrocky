<!-- Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_) -->
<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
# 03. The brain on a Mac (Apple Silicon)

*Added by the MacRocky fork. The Mac version of [guide 01](01-brain-on-pc.md).*

> **State:** written and tested on Linux (tests, voice, hearing and LLM on the
> CPU). The parts that use the Mac's GPU (Metal, MLX), its microphone and its
> camera have **not run on a real Mac yet**: start with `bench_mac.py`, below.

Target: a Mac with Apple Silicon, 16 GB of memory, macOS 15.1 or later.
About 10 GB of free disk space.

## What changes from the PC

The CPU and the GPU of a Mac share one memory, and there is no CUDA.

| | PC (NVIDIA) | Mac |
|---|---|---|
| LLM | Gemma 4 12B, llama.cpp CUDA, file from Ollama | llama.cpp Metal (Homebrew), which downloads the model itself; no Ollama |
| Voice | XTTS-v2 on CUDA | the same voice, PyTorch on the GPU (MPS); its decoder goes to the CPU if Metal refuses it |
| Hearing | faster-whisper on CUDA | the same Whisper size (small), on MLX |
| Voice detector, faces, your voice | CPU | CPU |
| Memory watch | `nvidia-smi` | free memory at launch, then macOS's memory pressure |

The LLM is picked from the memory of the Mac (`mac_llm` in `brain/accel.py`):

| Memory | Model | File |
|---|---|---|
| 16 GB | `ggml-org/gemma-4-E4B-it-GGUF:Q4_0` | 4.6 GB |
| 24 GB and more | `ggml-org/gemma-4-12B-it-GGUF:Q4_0` | 7.2 GB |

Both see images. The 12B is the model of the author's tests (it points at the
right side 32 times out of 32); the smaller one has not been through them.
To try the 12B on 16 GB, close everything and add
`--model ggml-org/gemma-4-12B-it-GGUF:Q4_0`.

## Install

1. Install [Homebrew](https://brew.sh) if you do not have it.
2. In the Terminal:

   ```bash
   git clone https://github.com/fbizot/macrocky
   cd macrocky/brain
   ./install_mac.sh
   ```

   It installs llama.cpp and Python 3.13 (Homebrew), the Python packages in
   `brain/.venv-tts`, and the face and voice recognition models.
3. With a robot: put its address in `settings.conf` (`ROBOT_HOST`).
   Photos go to `~/Movies/Rocky` (`VIDEOS_DIR`).

## Measure

```bash
.venv-tts/bin/python bench_mac.py
```

No microphone, speaker or robot needed. The first run downloads the models.
It gives the delay before the first sound, the speed of the voice (it must
stay above real time, about 1.3x, or there are gaps), the time to understand a
sentence, the speed of the LLM, and the memory left with everything loaded.
`--all-voices` compares the voice on the GPU and on the CPU. If another setting
wins, pass it to Rocky: `--tts-device cpu`, or `--xtts-fp32`.

## Launchers

Double-click them, or run them in the Terminal. Options go after the name.

| Launcher | What |
|---|---|
| `Rocky_dry_run.command` | Without the robot: webcam, microphone and speakers of the Mac; the movements are only printed |
| `Rocky.command` | On the robot |
| `Rocky_EN.command` | On the robot, always in English |

The first two speak French, unless `settings.conf` holds `ROCKY_LANGUAGE=en`
(the simulator's language selector writes it). It is read when Rocky starts.

Check first with `./Rocky_dry_run.command --check`: `OK` is good, `!!` needs an
eye, `KO` must be fixed.

macOS asks once for the microphone and the camera, on behalf of the Terminal.
If you refused: System Settings > Privacy & Security > Microphone, and Camera.

## If something is wrong

- **Rocky sees through your iPhone.** Continuity Camera can come first: try
  `--camera 1`, or turn it off on the iPhone (AirPlay & Continuity).
- **Rocky answers his own voice.** Lower the speakers, use headphones, or raise
  `--echo-guard 1.0`.
- **Gaps in the voice, everything slow.** The memory is full: close the browser
  and the big programs. The end-of-session report gives the lowest free memory.
- **The LLM does not start.** Read `brain/logs/llama_server.log`, and update
  llama.cpp: `brew upgrade llama.cpp`.
