#!/bin/bash
# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Installs the mini brain: llama.cpp, the Python packages in brain-mini/.venv, then
# the models (about 3 GB). Can be run again: it only does what is missing.
#   ./install.sh          French
#   ./install.sh en       English
# macOS (Apple Silicon, with Homebrew), or 64-bit Raspberry Pi OS / Debian / Ubuntu.
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(uname -s)" = "Darwin" ]; then
  brew=$(command -v brew || true)
  [ -n "$brew" ] || { [ -x /opt/homebrew/bin/brew ] && brew=/opt/homebrew/bin/brew; }
  [ -n "$brew" ] || { echo "Homebrew is missing: install it from https://brew.sh, then run this script again."; exit 1; }
  prefix=$("$brew" --prefix)
  [ -x "$prefix/bin/llama-server" ] || "$brew" install llama.cpp
  [ -x "$prefix/bin/python3.13" ] || "$brew" install python@3.13
  python="$prefix/bin/python3.13"
else
  [ "$(getconf LONG_BIT)" = "64" ] || { echo "A 64-bit system is needed."; exit 1; }
  sudo apt-get update
  sudo apt-get install -y python3-venv libportaudio2 git cmake g++
  python=python3
  "$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "Python 3.11 or later is needed."; exit 1; }
  tools=../tools/llama.cpp   # where brain/llm.py looks for it
  if [ ! -x "$tools/llama-server" ] && ! command -v llama-server >/dev/null; then
    echo "Building llama.cpp for this processor: 10 to 20 minutes on a small board."
    [ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
    cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DLLAMA_BUILD_TESTS=OFF
    cmake --build llama.cpp/build --target llama-server -j 3
    mkdir -p "$tools"
    cp llama.cpp/build/bin/llama-server "$tools/"
  fi
fi

[ -x .venv/bin/python ] || "$python" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
[ -f ../brain/settings.conf ] || cp ../brain/settings.example.conf ../brain/settings.conf
chmod +x ./*.command
.venv/bin/python mini_models.py "$@"

echo
echo "Installed. Next:"
echo "  ./Rocky_mini.command              talk to him without the robot"
echo "  ./Rocky_mini_simulator.command    in the extended simulator, started first"
