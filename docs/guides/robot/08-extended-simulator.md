<!-- Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_) -->
<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
# 08. Extended simulator

*Robot guide: part 2, the electronics and the robot. No robot needed.*

> This is the **extended** version. The original simulators (web simulator, Emote
> Studio, PyBullet) are unchanged: see [guide 07](07-simulators.md).

Goal: develop and test the remote and the brain with no robot. A virtual Rocky
runs on your computer and answers on the same ports, with the same protocol
([protocol.md](../../protocol.md)), as the real one. A 3D page shows him in a
room, films what he sees, and replaces his gamepad.

It is the real robot program: gait, IK, modes, emotes, autonomy safeguards, web
pages and gamepad mapping are imported from `robot/` unchanged. Only the
hardware is simulated.

## Which simulator?

| You want to | Use | Start |
|---|---|---|
| Tune a pose or a gait | **Extended**, leg and gait studio, or the original web simulator | `python sim/run_extended.py`, page `/sim/studio`, or `python sim/server.py` |
| Create an emote | Original, Emote Studio | `python sim/server.py`, page `/emote` |
| Know if a pose holds with real gravity and servos | Original, PyBullet | `python sim/physics/run_pybullet.py` |
| Test the remote, the brain, the camera, autonomy | **Extended** | `python sim/run_extended.py` |

They use different ports and can run at the same time. An emote saved in the
Emote Studio lands in `robot/emotes/`, where the extended simulator reads it.

## Start it

Python 3.11 or later, on macOS, Linux or Windows. From the repo root:

```bash
python3 -m venv .venv-extended
source .venv-extended/bin/activate          # Windows: .venv-extended\Scripts\activate
pip install -r sim/requirements-extended.txt
python sim/run_extended.py
```

The 3D page opens: <http://localhost:8000/sim>. Press **Enter**: he stands up.

| Option | What |
|---|---|
| `--lan` | Reachable from your phone. Without it, only from this computer. There is no password: use it on a network you trust |
| `--tof` | Fits the optional distance sensor, which stops Rocky's forward walk |
| `--no-sound` | Does not play the voice sent to the robot |
| `--no-browser` | Does not open the 3D page |

The **Language** list switches the page between French and English, and saves the
choice for Rocky himself: `ROCKY_LANGUAGE` in `brain/settings.conf`, for a brain
that knows this setting, read when it starts.

**Name** gives Rocky another name, `ROCKY_NAME` in the same file: one word of 2 to
20 letters, a hyphen or an apostrophe allowed inside. Empty the field to call him
Rocky again. The pages use it at once, the brain the next time it starts, if it
knows this setting. Two or three distinct syllables are recognized best.

## Drive him

| Keys (positions of a US keyboard) | What |
|---|---|
| W A S D (Z Q S D on a French keyboard) | Left stick: walk |
| Arrows | Right stick: turn |
| Enter | Stand up / lie down |
| K | Hand control over to Rocky (L1 + B), or take it back |
| Space | STOP, while Rocky is in control (A) |
| Esc | Emergency stop, then re-arm |
| U I O P, held | Body height, tilt, rotation, shift, with the stick |

The other keys are written on the buttons. A gamepad plugged into or paired
with the computer works too: press one of its buttons with the page in front.
Buttons are read by position, with the Nintendo names of `pad_mapping.py`.

**Emotes.** Pick one in the list and press **Play**. The list is the content of
`robot/emotes/`: an emote saved in the Emote Studio shows up when you come back
to the page. As on the robot, he must stand still in the neutral pose, and the
emote is played once, starting from the pose he is in.

**The remote.** The robot's own page is at <http://localhost:8000/>. From a
phone, start with `--lan` and open the address printed in the terminal. That
page has no touch joysticks: on a phone, `/sim` held sideways has them.

**The brain.** In `brain/settings.conf`, set `ROBOT_HOST=localhost`, then start
the brain with `--robot`. When the page says "Brain: ready", press K.

## Leg and gait studio

Page <http://localhost:8000/sim/studio>, link in the status panel of `/sim`. Its
Rocky is a separate model: the simulated robot does not move, and nothing is
saved. All values are in mm and degrees.

**Legs.** Click a leg and pull the arrows at its foot, or use the sliders (the
green part is what the servos can do) or the exact position. Click the body to
raise or lower it: the feet stay where they are. A leg that cannot follow turns
red. Ctrl+Z (Cmd+Z on a Mac) undoes.

**Gait.** The five gaits, wave and ripple included. Pull the arrow on the ground
to choose the step and its direction; the other settings are sliders, green up to
what Rocky allows himself (`robot/config.py`). Dots show the path of the feet,
one per frame, red where a leg cannot follow; the time line shows those frames in
red too. Space plays or pauses, the left and right arrows go frame by frame. Back
on "Legs", the frame displayed becomes the pose.

**Copy or paste angles.** The 18 angles of the pose displayed, in the format of
the serial line (`S ...`). Paste one line to get a pose, several to play them.

**Balance** is the distance between his center of mass and the edge of the area
between his feet on the ground: at 0 he tips over. The masses are estimates. The
stair step is a visual reference, like in the original simulator.

Two differences with the original: gaits play at the real cadence (it plays them
at half speed), and their swing has the outward excursion that the robot adds
(`GAIT_RADIAL_AMPLITUDE_MM`).

## What he sees

The 3D page makes the images of the robot's camera (port 8080). **Keep it
open**: without it, clients get a waiting image.

- **Camera: 3D room**: the room, filmed from the camera window of the body.
- **Camera: Webcam**: your webcam instead, to test faces and gestures.
- **In the room**: a figure, or you (your webcam on a panel in the room: he can
  look for you and come to you). Double-click the floor to move the person.

The webcam only works on `localhost`: a browser rule.

## What is simulated, and what is not

| Real | Simulated |
|---|---|
| Everything in `robot/` that computes | ESP32: same text frames, same 200 Hz smoothing as the firmware |
| Web server, WebSocket, heartbeat, telemetry | Servos: exact, limited to 375 degrees/s, infinitely strong |
| Eye skins (`robot/display/`) | Round screen, camera, speaker, distance sensor, gamepad |

- **It is not a physics engine.** The body rests on the feet that carry it and
  tips over when it is out of balance, but there is no inertia and no servo
  torque: a pose that holds here can be too heavy for the real servos. Use
  `sim/physics/run_pybullet.py` for that ([guide 07](07-simulators.md)).
- "Foot slip" shows how much the feet on the ground slide. A few mm/s is normal.
- Walls, furniture and the person stop the body, not the legs.
- The lens has the brain's field of view (113 degrees) but no distortion.
- "Shut down the Pi" is ignored: it would turn your computer off.
- An emote saved from the pose builder goes to `robot/emotes/`, as on the robot.

## If something is wrong

- **Port not available**: another program uses 8000, 8080 or 8091. The message
  gives the command that finds it. `--port`, `--camera-port` and `--audio-port`
  change them, but the remote and the brain expect the standard ones.
- **The phone does not connect**: use `--lan`, the same wifi, and allow Python
  to accept incoming connections when macOS asks.
- **The page is black or slow**: it needs WebGL 2 (hardware acceleration on).

Tests: `python -m pytest tests/test_sim_extended.py tests/test_sim_studio.py`.
