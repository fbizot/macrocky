// Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
//
// The toys on the floor of the extended simulator. Their places and the room
// they take are in ../world.py (OBSTACLES). Each one stands on z = 0 and looks
// along +X. Frank colors and simple shapes: he sees them small, from 15 cm high.
import * as THREE from 'three';
import { mat, mesh } from '/sim/web/rocky.js';

const WOOD = '#d8b07a', RED = '#c93a2e', BLUE = '#2f62b0', GREEN = '#3f8f4f', YELLOW = '#edb91f', BLACK = '#22201f', CREAM = '#f0dfc0';

/** Shorthands to put parts in a group: sizes and places in meters. */
function kit() {
  const g = new THREE.Group(), mats = {};
  const paint = (c, more) => more ? mat(c, more) : mats[c] ||= mat(c);
  return {
    g, paint,
    /** An egg: half sizes [x, y, z]. */
    egg(c, [a, b, h], x, y, z) { const m = mesh(new THREE.SphereGeometry(1, 24, 16), paint(c), x, y, z, g); m.scale.set(a, b, h); return m; },
    box(c, [a, b, h], x, y, z) { return mesh(new THREE.BoxGeometry(a, b, h), paint(c), x, y, z, g); },
    /** A cylinder along 'x', 'y' or 'z'; r2: radius at its other end. */
    rod(c, axis, r, len, x, y, z, r2 = r) {
      const geo = new THREE.CylinderGeometry(r2, r, len, 24);
      if (axis === 'z') geo.rotateX(Math.PI / 2);
      if (axis === 'x') geo.rotateZ(-Math.PI / 2);
      return mesh(geo, paint(c), x, y, z, g);
    },
    ring(c, r, tube, x, y, z) { return mesh(new THREE.TorusGeometry(r, tube, 14, 32), paint(c), x, y, z, g); },
  };
}

function teddy() {
  const k = kit(), fur = '#6b3f22';
  k.egg(fur, [0.075, 0.085, 0.095], 0, 0, 0.09);
  k.egg(CREAM, [0.03, 0.055, 0.065], 0.053, 0, 0.09);                        // belly
  k.egg(fur, [0.068, 0.075, 0.068], 0.01, 0, 0.235);
  k.egg(CREAM, [0.032, 0.036, 0.027], 0.068, 0, 0.218);
  k.egg(BLACK, [0.01, 0.014, 0.01], 0.098, 0, 0.23);
  for (const s of [-1, 1]) {
    k.egg(BLACK, [0.008, 0.009, 0.01], 0.07, s * 0.03, 0.255);
    k.egg(fur, [0.018, 0.03, 0.03], 0, s * 0.06, 0.295);
    k.egg(CREAM, [0.008, 0.018, 0.018], 0.014, s * 0.06, 0.295);
    k.egg(fur, [0.034, 0.03, 0.06], 0.035, s * 0.088, 0.12).rotation.set(s * -0.35, -0.5, 0);
    k.egg(fur, [0.07, 0.036, 0.036], 0.07, s * 0.06, 0.036).rotation.z = s * 0.35;
    k.egg(CREAM, [0.008, 0.026, 0.027], 0.132, s * 0.083, 0.038).rotation.z = s * 0.35;
    k.egg(RED, [0.012, 0.03, 0.02], 0.066, s * 0.028, 0.172);                // bow tie
  }
  k.egg(RED, [0.012, 0.012, 0.012], 0.074, 0, 0.172);
  return k.g;
}

function rabbit() {
  const k = kit(), fur = '#efecea', pink = '#e79aa9';
  k.egg('#4f8fc0', [0.062, 0.07, 0.085], 0, 0, 0.085);                       // jumper
  k.egg(fur, [0.056, 0.062, 0.06], 0.005, 0, 0.205);
  k.egg(pink, [0.008, 0.01, 0.007], 0.061, 0, 0.205);
  k.egg(fur, [0.022, 0.022, 0.022], -0.066, 0, 0.05);
  for (const s of [-1, 1]) {
    k.egg(BLACK, [0.007, 0.008, 0.01], 0.052, s * 0.026, 0.22);
    k.egg(fur, [0.014, 0.022, 0.085], -0.005, s * 0.034, 0.325).rotation.x = s * -0.14;
    k.egg(pink, [0.006, 0.012, 0.065], 0.008, s * 0.034, 0.325).rotation.x = s * -0.14;
    k.egg(fur, [0.024, 0.021, 0.05], 0.03, s * 0.072, 0.1).rotation.set(s * -0.3, -0.5, 0);
    k.egg(fur, [0.06, 0.028, 0.027], 0.055, s * 0.042, 0.027).rotation.z = s * 0.25;
  }
  return k.g;
}

function train() {
  const k = kit();
  const wheels = (xs, r) => xs.forEach(x => [-1, 1].forEach(s => {
    k.rod(BLACK, 'y', r, 0.014, x, s * 0.052, r); k.rod(YELLOW, 'y', r * 0.4, 0.018, x, s * 0.053, r);
  }));
  // Engine: boiler, chimney, cab with its windows
  k.box(WOOD, [0.2, 0.09, 0.022], 0.22, 0, 0.045);
  k.rod(RED, 'x', 0.036, 0.12, 0.255, 0, 0.092); k.rod(YELLOW, 'x', 0.038, 0.012, 0.318, 0, 0.092);
  k.rod(BLACK, 'z', 0.012, 0.05, 0.29, 0, 0.148, 0.02); k.egg(YELLOW, [0.014, 0.014, 0.014], 0.24, 0, 0.13);
  k.box(RED, [0.07, 0.085, 0.1], 0.16, 0, 0.106); k.box(BLUE, [0.09, 0.1, 0.014], 0.16, 0, 0.163);
  k.box(CREAM, [0.036, 0.088, 0.034], 0.16, 0, 0.128);
  wheels([0.155, 0.22, 0.285], 0.026);
  // Two wagons: one with logs, one with colored balls
  for (const [x, color] of [[0.01, BLUE], [-0.2, GREEN]]) {
    k.box(WOOD, [0.16, 0.09, 0.018], x, 0, 0.043);
    for (const s of [-1, 1]) { k.box(color, [0.16, 0.01, 0.045], x, s * 0.042, 0.072); k.box(color, [0.01, 0.09, 0.045], x + s * 0.075, 0, 0.072); }
    wheels([x - 0.05, x + 0.05], 0.022);
    k.rod(BLACK, 'x', 0.005, 0.06, x + 0.1, 0, 0.043);
  }
  for (const [y, z] of [[-0.022, 0.075], [0.022, 0.075], [0, 0.108]]) k.rod(WOOD, 'x', 0.021, 0.13, 0.01, y, z);
  [RED, YELLOW, BLUE].forEach((c, i) => k.egg(c, [0.025, 0.025, 0.025], -0.248 + i * 0.048, 0, 0.09));
  return k.g;
}

function rings() {
  const k = kit();
  k.rod(WOOD, 'z', 0.1, 0.02, 0, 0, 0.01); k.rod(WOOD, 'z', 0.012, 0.23, 0, 0, 0.13);
  [BLUE, GREEN, YELLOW, '#e8792b', RED].forEach((c, i) => k.ring(c, 0.074 - i * 0.01, 0.024 - i * 0.001, 0, 0, 0.043 + i * 0.042));
  k.egg(RED, [0.022, 0.022, 0.022], 0, 0, 0.258);
  return k.g;
}

/** A wooden block with a letter on each side. */
function block(k, letter, color, x, y, z, turn) {
  const size = 0.11, c = document.createElement('canvas');
  c.width = c.height = 128;
  const d = c.getContext('2d');
  d.fillStyle = color; d.fillRect(0, 0, 128, 128);
  d.fillStyle = CREAM; d.fillRect(12, 12, 104, 104);
  d.fillStyle = color; d.font = 'bold 92px sans-serif'; d.textAlign = 'center'; d.textBaseline = 'middle'; d.fillText(letter, 64, 70);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4;
  // three.js boxes have upright pictures when Y is up: here Z is
  const m = mesh(new THREE.BoxGeometry(size, size, size).rotateX(Math.PI / 2), k.paint('#fff', { map }), x, y, z + size / 2, k.g);
  m.rotation.z = turn;
}
function blocks() {
  const k = kit();
  block(k, 'A', RED, 0.02, 0.068, 0, 0.15); block(k, 'B', BLUE, 0.01, -0.068, 0, -0.2); block(k, 'C', GREEN, 0.01, 0.005, 0.11, 0.35);
  return k.g;
}

function car() {
  const k = kit(), body = '#e8792b';
  k.box(body, [0.26, 0.13, 0.05], 0, 0, 0.06);
  k.box(body, [0.13, 0.115, 0.055], -0.015, 0, 0.11); k.box('#bfe0ee', [0.134, 0.09, 0.034], -0.015, 0, 0.112); k.box('#bfe0ee', [0.095, 0.119, 0.034], -0.015, 0, 0.112);
  for (const s of [-1, 1]) {
    k.egg(CREAM, [0.008, 0.015, 0.015], 0.13, s * 0.042, 0.066);
    for (const x of [-0.08, 0.08]) { k.rod(BLACK, 'y', 0.034, 0.026, x, s * 0.066, 0.034); k.rod(CREAM, 'y', 0.015, 0.03, x, s * 0.067, 0.034); }
  }
  k.box(CREAM, [0.012, 0.12, 0.014], 0.132, 0, 0.042);
  return k.g;
}

/** name in world.py -> what draws it */
export const TOYS = { teddy, rabbit, train, rings, blocks, car };
