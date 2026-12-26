<!-- Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_) -->
<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
# The mini brain (for a small board inside the robot)

*Added by the MacRocky fork.* A separate, much lighter brain, meant to run one day
**inside** Rocky, with no computer and no internet. He listens, answers and speaks
in French (or English), with a young audience in mind.

> **State: experimental.** Tested on a Linux server and a MacBook Pro M1 Pro, with typed
> sentences and synthetic voices, and in the extended simulator. Never run on a Raspberry Pi, never with the robot, never with a
> child's voice. How fast it is on a Pi 5 is therefore unknown.

Target: a Raspberry Pi 5 with 8 GB of memory, 64-bit system. He took up to 4.8 GB on a
Mac: 4 GB may be too little, and nobody has tried.
It also runs on a Mac, to try it before buying anything. About 3 GB to download.

## Install and try

On a Mac with Apple Silicon and [Homebrew](https://brew.sh), or on 64-bit Raspberry Pi OS:

```bash
git clone -b full-test https://github.com/fbizot/macrocky
cd macrocky/brain-mini
./install.sh                    # packages and models; add "en" for English
./Rocky_mini.command            # talk to him, without the robot
```

Start each sentence with his name, "Rocky, pourquoi le ciel est bleu ?". For a few
seconds after his answer, the name is not needed. While he moves, "stop" is enough.

| To | Command |
|---|---|
| type instead of talking | `./Rocky_mini.command --text` |
| see him move | start the [extended simulator](../docs/guides/robot/08-extended-simulator.md), then `./Rocky_mini_simulator.command`; on the page, Enter (he stands up), then K (he takes control) |
| choose another voice | `--voice siwis` (listed below); `--pitch 1.2` for a higher one, `--speed 1.0` for a slower one |
| speak English | `--mode en` |
| choose the microphone | `--devices`, then `--mic NAME` |
| everything else | `--help` |

On a Mac he thinks on 3 processor cores only, on purpose, to stay close to a small
board. `--gpu` lifts that limit.

## What he can do

- **Talk**, in up to four short sentences, and remember first names and "retiens que...".
- **Obey clear orders**: turn, step, dance, wave, look up or down, stop, speak louder or slower.
- **Timers**: "rappelle-moi dans dix minutes de sortir le gâteau".
- **Not see**: there is no camera here. "Viens ici" or "suis-moi" get an honest answer.

Orders are recognized by rules (`orders.py`), not by the language model: they are
immediate, and a conversation cannot make him move. The model only talks.

His instructions (`prompt_fr.txt`, `prompt_en.txt`) ask for simple words, and send
dangerous or serious subjects to an adult. **A small model can still say something
wrong or unsuitable: stay nearby with a young audience.**

## What is inside

| Part | Choice | Size |
|---|---|---|
| Hearing | Kroko streaming (French or English), with sherpa-onnx | 69 MB |
| End of sentence | Silero voice detector | 2 MB |
| Thinking | Gemma 4 E2B Q4_0, with llama.cpp | 2.8 GB |
| Voice | Piper | 30 to 80 MB |

| Voice (`--voice`) | Language | License of the voice, by its model card |
|---|---|---|
| `pierre` (default), `pierre-high` (higher) | French | CC BY-SA 4.0 (UPMC) |
| `gilles` | French | CC0 |
| `siwis` | French, feminine | CC BY 4.0 (SIWIS) |
| `ryan` | English | see its [model card](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ryan) |

| File | What |
|---|---|
| `rocky_mini.py` | the conversation loop |
| `ears.py`, `mind.py`, `voice.py`, `body.py` | hearing, thinking, speaking, moving |
| `orders.py` | the orders, in French and English |
| `mini_models.py` | downloads the models, says which ones are there |

Name, memory and robot connection come from [`brain/`](../brain/), whose settings
file is shared.

## What was measured

On a 3-core Linux server, without graphics card, one short run each:

- 47 orders and ordinary sentences out of 47 understood (written by us, in text).
- In the extended simulator: turn, two steps, a sum, a dance, and "stop" during the
  dance all worked. First sound 0.1 s after an order was understood, 2.6 s for the sum.
- Weak points: his name alone and one-word orders ("Recule !") are often missed.
  "Rocky, recule de deux pas" works better. "Sept" is often misheard.

On a MacBook Pro M1 Pro, 3 processor cores, 8 typed sentences: first sound after 0.6 s
(median), 1.1 s (worst); with `--gpu`, 0.4 s and 0.5 s. Two sentences read by a synthetic
voice from a file: both understood, 1.0 s for the longest. Up to 4.8 GB of memory (4.5 for
llama.cpp, part of it the model file, which the system can drop and read again).

Tests: `python -m pytest tests/test_brain_mini.py` (no model needed).
