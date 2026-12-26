#!/bin/bash
# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Rocky in the extended simulator (start it first: python sim/extended/run.py):
# simulated camera and body, Mac microphone and speakers. When the page says
# "Brain: ready", press K. The robot address of settings.conf is not used.
cd "$(dirname "$0")" || exit 1
# caffeinate: the Mac does not go to sleep while Rocky is awake
exec caffeinate -i .venv/bin/python ../brain/rocky_voice.py --robot ws://localhost:8000/ws \
  --camera http://localhost:8080/stream --default-mode fr --voice-out pc "$@"
