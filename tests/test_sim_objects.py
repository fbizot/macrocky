# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Objects of the room in the extended simulator (sim/extended/objects.py): they
have a mass, Rocky moves them, and they stop him when they cannot move away."""
import os
import re
from math import cos, hypot, radians, sin

import numpy as np
import pytest

from test_sim_extended import ROOT, drive, sim, stand  # noqa: F401 -- sim: a fixture; also sets sys.path

from extended import objects  # noqa: E402
from extended.world import BODY_RADIUS_M, OBSTACLES, ROOM_HALF_M  # noqa: E402

AT = {o["name"]: o for o in OBSTACLES}


@pytest.fixture
def bullet():
    return pytest.importorskip("pybullet")


def place(sim, name):
    return np.array(sim.world.objects.places[[o["name"] for o in sim.world.objects.start].index(name)])


def put(sim, name, x, y):
    o = sim.world.objects
    body = o.bodies[[s["name"] for s in o.start].index(name)]
    o.p.resetBasePositionAndOrientation(body, (x, y, objects.THINGS[name]["com"]), (0, 0, 0, 1), physicsClientId=o.client)
    o._read()


def walk_to(sim, x, y, heading, seconds, back=0.55):
    """He walks towards this place, from `back` meters before it."""
    w, a = sim.world, radians(heading)
    w.pos, w.yaw, w._prev = np.array([x - back * cos(a), y - back * sin(a)]), a, {}
    drive(sim, seconds, ly=-1.0)


def test_every_object_has_its_drawing_and_its_place():
    with open(os.path.join(ROOT, "sim", "extended", "web", "toys.js"), encoding="utf-8") as f:
        drawn = f.read().split("export const TOYS = {")[1]
    assert set(re.findall(r"(\w+)(?=,|: \(\)| \})", drawn)) >= set(objects.THINGS)
    assert set(objects.THINGS) == {o["name"] for o in OBSTACLES if o["kind"] == "cyl"}
    for i, a in enumerate(OBSTACLES):
        r = a.get("r", 0.4)
        assert hypot(a["x"], a["y"]) > r + 3 * BODY_RADIUS_M        # room to start
        assert max(abs(a["x"]), abs(a["y"])) + r < ROOM_HALF_M
        assert a["kind"] == "box" or a["h"] + 0.02 > max(at[2] + (s[2] if k == "box" else s[0] if k == "sphere" else s[1] / 2)
                                                          for k, s, at in objects.THINGS[a["name"]]["shapes"])


def test_nothing_moves_by_itself(sim, bullet):
    before = np.array(sim.world.objects.places)
    sim.advance(400)
    after = np.array(sim.world.objects.places)
    assert np.abs(after - before).max() < 0.002
    assert sim.world.objects.calm > objects.CALM_S               # and nothing is computed any more


@pytest.mark.parametrize("name, heading", [("vase", 90), ("teddy", 35), ("rabbit", 230), ("rings", 200), ("duck", 0), ("football", 60)])
def test_he_pushes_a_toy(sim, bullet, monkeypatch, name, heading):
    stand(sim, monkeypatch)
    before = place(sim, name)
    walk_to(sim, AT[name]["x"], AT[name]["y"], heading, 3.0)
    moved = place(sim, name)[:2] - before[:2]
    assert moved @ [cos(radians(heading)), sin(radians(heading))] > 0.1
    assert np.abs(np.array(sim.world.objects.places)[:, :2]).max() < ROOM_HALF_M


def test_a_paw_is_enough(sim, bullet):
    """Only one leg moves: its foot sends the football away."""
    o = sim.world.objects
    body, level = np.array([0.0, 0.0, 0.13]), np.eye(3)

    def pose(k):
        q = np.zeros(18)
        q[1::3], q[2::3] = 0.6, -1.4
        q[0] = -0.6 + min(k, 40) / 40 * 0.6                      # L1 swings
        return q

    def foot(k):
        centers, axes, _ = objects._parts(body, level, pose(k))
        return centers[3] + axes[3] * objects.RODS[2][0] / 2
    way = foot(40) - foot(0)
    x, y = (foot(20) + way / hypot(*way[:2]) * 0.1)[:2]
    put(sim, "football", x, y)
    o.pose = None
    for k in range(150):
        o.step(0.01, body, level, pose(k))
    assert (place(sim, "football")[:2] - [x, y]) @ way[:2] / hypot(*way[:2]) > 0.05


def test_the_blocks_fall_and_the_train_stays_in_one_piece(sim, bullet, monkeypatch):
    stand(sim, monkeypatch)
    walk_to(sim, AT["engine"]["x"], AT["engine"]["y"], 0, 4.0, back=0.9)
    pieces = [place(sim, n) for n in ("engine", "logs", "balls")]
    assert pieces[0][0] > AT["engine"]["x"] + 0.2
    for a, b in zip(pieces, pieces[1:]):
        assert hypot(*(a - b)[:2]) == pytest.approx(0.21, abs=0.03)
    o = sim.world.objects
    c = o.bodies[[s["name"] for s in o.start].index("block_c")]
    o.p.resetBaseVelocity(c, (0.9, 0, 0), physicsClientId=o.client)
    o.calm = 0.0
    sim.advance(200)
    assert place(sim, "block_c")[2] < 0.12 and hypot(*(place(sim, "block_c")[:2] - [AT["block_c"]["x"], AT["block_c"]["y"]])) > 0.08


def test_a_ball_against_the_wall_stops_him(sim, bullet, monkeypatch):
    stand(sim, monkeypatch)
    put(sim, "ball", ROOM_HALF_M - 0.17, 0.5)
    walk_to(sim, ROOM_HALF_M - 0.17, 0.5, 0, 6.0)
    ball = place(sim, "ball")
    assert abs(ball[0]) < ROOM_HALF_M and abs(ball[1]) < ROOM_HALF_M
    assert hypot(*(ball[:2] - sim.world.pos)) > 0.2              # beside him, never inside
    assert sim.world.height() == pytest.approx(0.130, abs=0.003)


def test_reset_puts_everything_back(sim, bullet, monkeypatch):
    before = np.array(sim.world.objects.places)
    stand(sim, monkeypatch)
    walk_to(sim, AT["duck"]["x"], AT["duck"]["y"], 0, 3.0)
    assert np.abs(np.array(sim.world.objects.places) - before).max() > 0.1
    sim.world.reset()
    sim.advance(100)
    assert np.abs(np.array(sim.world.objects.places) - before).max() < 0.002


def test_without_pybullet_they_are_furniture(sim, monkeypatch):
    monkeypatch.setattr(sim.world, "objects", None)
    stand(sim, monkeypatch)
    walk_to(sim, AT["vase"]["x"], AT["vase"]["y"], 90, 4.0)
    assert hypot(AT["vase"]["x"] - sim.world.pos[0], AT["vase"]["y"] - sim.world.pos[1]) >= AT["vase"]["r"] + BODY_RADIUS_M - 1e-6
    assert sim.world.state()["objects"] == {}
