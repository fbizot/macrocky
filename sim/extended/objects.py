# Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""
objects.py -- what weighs something in the room: Rocky pushes it, knocks it over,
makes it roll. PyBullet computes it (requirements-physics.txt); without it, every
object stays in its place, as furniture does. Masses are guesses for real toys.

Rocky's own moves stay those of world.py: here he is only a body and 18 rods,
put where he is at every step. An object that cannot move away
(against a wall, a heavy one) pushes him back.

Frame of the room, meters. The origin of an object is on the floor, under it.
"""
import weakref
from math import cos, hypot, radians, sin

import numpy as np

import config

try:
    import pybullet
except ImportError:
    pybullet = None

M = 1e-3
HIPS = np.array([[m[0] * M, m[1] * M, 0.0] for m in config.LEG_MOUNTS])
HIP_RAD = np.radians([m[2] for m in config.LEG_MOUNTS])
# His body, from the hips: wider than high, and longer under him than it is. A toy
# that lies down would slip under the belly and hold him there, on the tips of his feet
BODY_R, BODY_UP, BODY_DOWN = 0.125, 0.06, 0.09
RODS = [(config.COXA_LENGTH * M, 0.022), (config.FEMUR_LENGTH * M, 0.018), (config.TIBIA_LENGTH * M, config.FOOT_RADIUS_MM * M)]     # length, radius
FIXED, ROCKY, THING = 1, 2, 4   # what collides with what: the objects, with everything
STEP_S = 0.01
SUBSTEPS = 4
FRICTION = 0.5
NEAR_M = 0.45                # Rocky's reach, legs included: farther, he cannot touch
CALM_M_S, CALM_S = 0.004, 0.5   # nothing moves for that long: nothing to compute
PRESSED_M = 0.004            # an object that yields never enters him by more than this
MAX_M_S = 3.0
JUMP_M = 0.05


def ball(r, x, y, z):
    return ("sphere", (r,), (x, y, z))


def box(hx, hy, hz, x, y, z):
    return ("box", (hx, hy, hz), (x, y, z))


def rod(r, h, z):
    return ("cylinder", (r, h), (0, 0, z))


# name in world.py -> mass (kg), height of the center of mass, simple shapes that
# follow the drawing. rolls: "all" (a ball) or "x" (wheels: forward and back only)
WAGON = {"kg": 0.3, "com": 0.05, "rolls": "x", "shapes": [box(0.08, 0.055, 0.047, 0, 0, 0.047)]}
BLOCK = {"kg": 0.15, "com": 0.055, "shapes": [box(0.055, 0.055, 0.055, 0, 0, 0.055)]}
THINGS = {
    "vase": {"kg": 1.2, "com": 0.15, "shapes": [rod(0.1, 0.34, 0.17)]},
    "ball": {"kg": 0.3, "com": 0.16, "rolls": "all", "shapes": [ball(0.16, 0, 0, 0.16)]},
    "teddy": {"kg": 0.3, "com": 0.1, "shapes": [box(0.07, 0.1, 0.03, 0.05, 0, 0.03), ball(0.085, 0, 0, 0.09), ball(0.07, 0.01, 0, 0.235)]},
    "rabbit": {"kg": 0.2, "com": 0.1, "shapes": [box(0.06, 0.065, 0.025, 0.035, 0, 0.025), ball(0.07, 0, 0, 0.085), ball(0.06, 0.005, 0, 0.205),
                                                  box(0.01, 0.045, 0.075, 0, 0, 0.325)]},
    "engine": {"kg": 0.5, "com": 0.06, "rolls": "x", "shapes": [box(0.1, 0.055, 0.028, 0, 0, 0.028), box(0.045, 0.05, 0.057, -0.06, 0, 0.113),
                                                                box(0.06, 0.036, 0.036, 0.04, 0, 0.092)]},
    "logs": WAGON, "balls": WAGON,
    "rings": {"kg": 0.5, "com": 0.08, "shapes": [rod(0.098, 0.07, 0.035), rod(0.07, 0.09, 0.115), rod(0.04, 0.12, 0.2)]},
    "block_a": BLOCK, "block_b": BLOCK, "block_c": BLOCK,
    "car": {"kg": 0.4, "com": 0.045, "rolls": "x", "shapes": [box(0.13, 0.08, 0.0425, 0, 0, 0.0425), box(0.065, 0.058, 0.026, -0.015, 0, 0.111)]},
    "football": {"kg": 0.2, "com": 0.08, "rolls": "all", "shapes": [ball(0.08, 0, 0, 0.08)]},
    "duck": {"kg": 0.15, "com": 0.05, "shapes": [box(0.06, 0.05, 0.02, 0, 0, 0.02), ball(0.062, -0.01, 0, 0.066), ball(0.045, 0.045, 0, 0.145)]},
}
COUPLED = [("engine", "logs"), ("logs", "balls")]


class Objects:
    """The movable obstacles of the room. places: [x, y, z, qx, qy, qz, qw] of each."""

    def __init__(self, obstacles, room):
        self.p, self.client = pybullet, pybullet.connect(pybullet.DIRECT)
        self._close = weakref.finalize(self, pybullet.disconnect, self.client)
        self.start = [o for o in obstacles if o["name"] in THINGS]
        p, c = self.p, {"physicsClientId": self.client}
        p.setGravity(0, 0, -9.81, **c)
        p.setPhysicsEngineParameter(fixedTimeStep=STEP_S, numSubSteps=SUBSTEPS, **c)
        self._fixed(p.createCollisionShape(p.GEOM_PLANE, **c), (0, 0, 0))
        for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            self._fixed(p.createCollisionShape(p.GEOM_BOX, halfExtents=(0.5 if nx else 4, 0.5 if ny else 4, 2), **c), (nx * (room + 0.5), ny * (room + 0.5), 2))
        for o in obstacles:
            if o["name"] not in THINGS:
                self._fixed(p.createCollisionShape(p.GEOM_BOX, halfExtents=(o["hx"], o["hy"], o["h"] / 2), **c), (o["x"], o["y"], o["h"] / 2))
        self.person = self._fixed(p.createCollisionShape(p.GEOM_CYLINDER, radius=0.18, height=1.7, **c), (0, 0, -5))
        trunk = p.createCollisionShape(p.GEOM_CYLINDER, radius=BODY_R, height=BODY_UP + BODY_DOWN, **c)
        rods = [p.createCollisionShape(p.GEOM_CAPSULE, radius=r, height=length, **c) for length, r in RODS]
        self.rocky = [p.createMultiBody(1.0, shape, basePosition=(0, 0, 3), **c) for shape in [trunk, *rods * 6]]
        for body in self.rocky:
            p.changeDynamics(body, -1, lateralFriction=0.6, restitution=0.0, **c)
            p.setCollisionFilterGroupMask(body, -1, ROCKY, THING, **c)
        self.bodies = [self._thing(THINGS[o["name"]]) for o in self.start]
        self.couplings = []
        self.pose = None
        self.reset()

    def _fixed(self, shape, at):
        body = self.p.createMultiBody(0, shape, basePosition=at, physicsClientId=self.client)
        self.p.setCollisionFilterGroupMask(body, -1, FIXED, THING, physicsClientId=self.client)
        self.p.changeDynamics(body, -1, lateralFriction=1.0, rollingFriction=0.001, physicsClientId=self.client)
        return body

    def _thing(self, t):
        p, c = self.p, {"physicsClientId": self.client}
        kinds = {"sphere": p.GEOM_SPHERE, "box": p.GEOM_BOX, "cylinder": p.GEOM_CYLINDER}
        shapes = t["shapes"]
        shape = p.createCollisionShapeArray(
            shapeTypes=[kinds[k] for k, _, _ in shapes],
            radii=[s[0] if k != "box" else 0.0 for k, s, _ in shapes],
            halfExtents=[s if k == "box" else (0, 0, 0) for k, s, _ in shapes],
            lengths=[s[1] if k == "cylinder" else 0.0 for k, s, _ in shapes],
            collisionFramePositions=[at for _, _, at in shapes], **c)
        body = p.createMultiBody(t["kg"], shape, baseInertialFramePosition=(0, 0, t["com"]), **c)
        p.setCollisionFilterGroupMask(body, -1, THING, FIXED | ROCKY | THING, **c)
        rolls = t.get("rolls")
        more = {"rollingFriction": 0.0008, "spinningFriction": 0.0005} if rolls == "all" else {"spinningFriction": 0.002}
        if rolls == "x":
            more["anisotropicFriction"] = (0.06, 1.0, 1.0)
        p.changeDynamics(body, -1, lateralFriction=FRICTION, restitution=0.1, linearDamping=0.05, angularDamping=0.1, **more, **c)
        return body

    def reset(self):
        """Everything back in its place."""
        p, c = self.p, {"physicsClientId": self.client}
        for k in self.couplings:
            p.removeConstraint(k, **c)
        for o, body in zip(self.start, self.bodies):
            a = radians(o.get("yaw", 0)) / 2
            p.resetBasePositionAndOrientation(body, (o["x"], o["y"], o.get("z", 0.0) + THINGS[o["name"]]["com"]), (0, 0, sin(a), cos(a)), **c)
            p.resetBaseVelocity(body, (0, 0, 0), (0, 0, 0), **c)
        at = {o["name"]: (o, b) for o, b in zip(self.start, self.bodies)}
        self.couplings = []
        for front, back in COUPLED:
            (a, body_a), (b, body_b) = at[front], at[back]
            half = (a["x"] - b["x"]) / 2                        # the train starts along X
            z = 0.043
            self.couplings.append(p.createConstraint(body_a, -1, body_b, -1, p.JOINT_POINT2POINT, (0, 0, 0),
                                                     (-half, 0, z - THINGS[front]["com"]), (half, 0, z - THINGS[back]["com"]), **c))
        self.calm = 0.0
        self._read()

    def _read(self):
        p, c = self.p, {"physicsClientId": self.client}
        places, self.speed = [], 0.0
        for o, body in zip(self.start, self.bodies):
            com, q = p.getBasePositionAndOrientation(body, **c)
            at, _ = p.multiplyTransforms(com, q, (0, 0, -THINGS[o["name"]]["com"]), (0, 0, 0, 1))
            places.append([*at, *q])
            v, w = p.getBaseVelocity(body, **c)
            self.speed = max(self.speed, hypot(*v), hypot(*w) * 0.1)
            if hypot(*v) > MAX_M_S:                             # pinched hard between his leg and the floor
                k = MAX_M_S / hypot(*v)
                p.resetBaseVelocity(body, [s * k for s in v], w, **c)
        self.places = places                 # at once: other threads read it

    def obstacles(self):
        """Where they are now, as upright cylinders."""
        return [{"kind": "cyl", "x": a[0], "y": a[1], "r": o["r"], "h": o["h"] + o.get("z", 0.0), "name": o["name"]} for o, a in zip(self.start, self.places)]

    def place_person(self, person):
        at = (person["x"], person["y"], 0.85 if person["on"] else -5)
        if self.p.getBasePositionAndOrientation(self.person, physicsClientId=self.client)[0] != at:
            self.p.resetBasePositionAndOrientation(self.person, at, (0, 0, 0, 1), physicsClientId=self.client)
            self.calm = 0.0

    def step(self, dt, pos, rotation, joints):
        """Rocky goes to this pose in dt. Returns the way he is pushed back, [x, y]."""
        p, c = self.p, {"physicsClientId": self.client}
        last, self.pose = self.pose, _parts(np.asarray(pos, float), rotation, joints)
        moved = np.inf if last is None else np.abs(self.pose[0] - last[0]).max()
        near = any(hypot(a[0] - pos[0], a[1] - pos[1]) < NEAR_M + o["r"] for o, a in zip(self.start, self.places))
        self.calm = self.calm + dt if self.speed < CALM_M_S else 0.0
        if self.calm > CALM_S and (moved < 1e-5 or not near):
            return np.zeros(2)
        if moved > JUMP_M:                   # put elsewhere: not a push
            last = self.pose
        centers, axes, turns = last
        speeds = (self.pose[0] - centers) / dt
        spins = np.cross(axes, self.pose[1]) / dt
        spins[0] = [0.0, 0.0, wrap(self.pose[2][1] - turns[1]) / dt]
        for k, body in enumerate(self.rocky):
            q = _quaternion(turns[0]) if k == 0 else _along(axes[k])
            p.resetBasePositionAndOrientation(body, centers[k].tolist(), q, **c)
            p.resetBaseVelocity(body, speeds[k].tolist(), spins[k].tolist(), **c)
        p.stepSimulation(**c)
        self._read()
        back, deepest = np.zeros(2), PRESSED_M
        for k in p.getContactPoints(**c):
            if k[1] in self.rocky or k[2] in self.rocky:
                n = np.array(k[7][:2]) * (1 if k[1] in self.rocky else -1)
                if -k[8] > deepest and hypot(*n) > 0.5:
                    back, deepest = n / hypot(*n) * (-k[8] - PRESSED_M), -k[8]
        return back


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def _parts(pos, r, joints):
    """Centers and axes of the body and of the 18 rods, in the room."""
    q = np.asarray(joints, float).reshape(6, 3)
    a = HIP_RAD + q[:, 0]
    out = np.stack([np.cos(a), np.sin(a), np.zeros(6)], axis=1)
    points, axes, at = [], [], HIPS
    for (length, _), up in zip(RODS, (np.zeros(6), q[:, 1], q[:, 1] + q[:, 2])):
        axis = out * np.cos(up)[:, None] + np.array([0.0, 0.0, 1.0]) * np.sin(up)[:, None]
        points.append(at + axis * length / 2)
        axes.append(axis)
        at = at + axis * length
    points = np.stack(points, axis=1).reshape(18, 3) @ r.T + pos
    axes = np.stack(axes, axis=1).reshape(18, 3) @ r.T
    return np.vstack([pos + r[:, 2] * (BODY_UP - BODY_DOWN) / 2, points]), np.vstack([r[:, 2], axes]), (r, np.arctan2(r[1, 0], r[0, 0]))


def _along(axis):
    """Quaternion that brings Z along this axis."""
    x, y, z = axis
    if z < -0.99999:
        return (1.0, 0.0, 0.0, 0.0)
    n = (2.0 * (1.0 + z)) ** 0.5
    return (-y / n, x / n, 0.0, n / 2)


def _quaternion(r):
    """Of a rotation matrix whose angle stays away from half a turn in tilt."""
    w = 0.5 * max(0.0, 1.0 + r[0, 0] + r[1, 1] + r[2, 2]) ** 0.5
    if w > 0.05:
        return ((r[2, 1] - r[1, 2]) / (4 * w), (r[0, 2] - r[2, 0]) / (4 * w), (r[1, 0] - r[0, 1]) / (4 * w), w)
    z = 0.5 * max(0.0, 1.0 - r[0, 0] - r[1, 1] + r[2, 2]) ** 0.5
    return ((r[0, 2] + r[2, 0]) / (4 * z), (r[1, 2] + r[2, 1]) / (4 * z), z, (r[1, 0] - r[0, 1]) / (4 * z))
