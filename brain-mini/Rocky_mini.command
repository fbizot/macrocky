#!/bin/bash
# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# The mini brain without the robot: microphone and speakers of this computer,
# movements only printed. Options go after the name, e.g.: ./Rocky_mini.command --text
cd "$(dirname "$0")" || exit 1
keep_awake=$(command -v caffeinate || true)
exec ${keep_awake:+"$keep_awake" -i} .venv/bin/python rocky_mini.py "$@"
