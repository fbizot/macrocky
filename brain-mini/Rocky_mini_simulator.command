#!/bin/bash
# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# The mini brain in the extended simulator (start it first, see README.md): its body,
# the microphone and speakers of this computer. When the page says "Brain: ready",
# press Enter (he stands up), then K (he takes control).
cd "$(dirname "$0")" || exit 1
exec ./Rocky_mini.command --robot ws://localhost:8000/ws "$@"
