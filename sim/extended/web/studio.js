// Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
//
// Leg and gait studio: a pose or a gait, set by hand on the 3D model. It does not
// touch the simulated robot. Python computes everything (sim/extended/studio.py,
// with the robot's own code); this page draws it.
// Frame: X = front, Y = left, Z = up. Meters in the scene, mm everywhere else.
import * as THREE from 'three';
import { OrbitControls } from '/sim/web/vendor/OrbitControls.js';
import { TransformControls } from '/sim/web/vendor/TransformControls.js';
import { $, startLanguage, t, toast } from '/sim/web/language.js';
import { bend, buildRobot, light, mat, mesh } from '/sim/web/rocky.js';

const TEXT = {
  en: { title: 'Leg and gait studio', back: '← Back to the simulation', language: 'Language', speaks: 'Rocky will speak English the next time the Brain starts.', unsaved: 'Language not saved for Rocky: ',
    balance: 'Balance', balance_help: 'How far his center of mass is from the edge of the area between his feet on the ground. At 0 he tips over.', tips: 'tips over', see_support: 'Support area', see_paths: 'Path of the feet', see_stair: 'Stair step (reference)', stair_h: 'Height', stair_d: 'Distance',
    tab_pose: 'Legs', tab_gait: 'Gait', pose_help: 'Click a leg, then pull the arrows at its foot. Click the body to raise or lower it.',
    L1: 'Front left', L2: 'Middle left', L3: 'Rear left', R1: 'Front right', R2: 'Middle right', R3: 'Rear right', coxa: 'Hip', femur: 'Thigh', tibia: 'Shin', limits_help: 'Degrees sent to the servos. Green: what they can do.',
    foot: 'Position of the foot (mm)', front: 'Front', left: 'Left', up: 'Up', height: 'Height', ground: 'Put on the ground', ground_help: 'Lowers or raises him until his lowest foot touches the ground', rest: 'Walking pose', rest_help: 'The pose he stands and walks in', neutral: 'Right angles', neutral_help: 'Thighs flat, shins vertical', undo: 'Undo',
    unreachable: 'out of reach: ', beyond: 'beyond the servo limits: ', below: 'below the ground: ',
    gait: 'Gait', tripod: 'Tripod', wave: 'Wave', ripple: 'Ripple', metachronal: 'Metachronal', tetrapod: 'Tetrapod', step: 'Step', direction: 'Direction', turn: 'Turn', lift: 'Lift', frames: 'Frames', gait_help: 'On the ground, pull the arrow to choose the step and its direction. Green: what Rocky allows himself when walking.',
    bad_frames: (n, all, legs) => `${n} of ${all} frames out of reach: ${legs}`, weakest: mm => `All within reach. Weakest balance: ${mm}\u00a0mm.`, falls: 'All within reach, but he tips over at some point.',
    angles: 'Copy or paste angles', angles_help: '18 values per line, one line per pose: L1, L2, L3, R1, R2, R3, each with hip, thigh, shin.', copy: 'Copy', apply: 'Apply', copied: 'Angles copied.', not_copied: 'The browser refused to copy: select the text and copy it.', wrong_line: (line, n) => `Line ${line}: 18 numbers are expected, there are ${n}.`, nothing: 'Paste at least one line of 18 angles.', too_many: n => `At most ${n} poses.`,
    previous: 'Previous frame (←)', play: 'Play or pause (Space)', next: 'Next frame (→)', speed: 'Speed', lost: 'The simulator is not answering. Is it still running in the terminal?' },
  fr: { title: 'Studio pattes et allures', back: '← Retour à la simulation', language: 'Langue', speaks: 'Rocky parlera français au prochain démarrage du Brain.', unsaved: 'Langue non enregistrée pour Rocky : ',
    balance: 'Équilibre', balance_help: 'Distance entre son centre de gravité et le bord de la zone formée par les pieds au sol. À 0, il bascule.', tips: 'il bascule', see_support: 'Zone d’appui', see_paths: 'Trajectoire des pieds', see_stair: 'Marche d’escalier (repère)', stair_h: 'Hauteur', stair_d: 'Distance',
    tab_pose: 'Pattes', tab_gait: 'Allure', pose_help: 'Clique sur une patte, puis tire les flèches de son pied. Clique sur le corps pour le monter ou le descendre.',
    L1: 'Avant gauche', L2: 'Milieu gauche', L3: 'Arrière gauche', R1: 'Avant droite', R2: 'Milieu droite', R3: 'Arrière droite', coxa: 'Hanche', femur: 'Cuisse', tibia: 'Tibia', limits_help: 'Degrés envoyés aux servos. En vert : ce qu’ils peuvent faire.',
    foot: 'Position du pied (mm)', front: 'Avant', left: 'Gauche', up: 'Haut', height: 'Hauteur', ground: 'Poser au sol', ground_help: 'Le descend ou le monte jusqu’à ce que son pied le plus bas touche le sol', rest: 'Pose de marche', rest_help: 'La pose dans laquelle il se tient et marche', neutral: 'Angles droits', neutral_help: 'Cuisses à plat, tibias verticaux', undo: 'Annuler',
    unreachable: 'hors de portée : ', beyond: 'au-delà des limites des servos : ', below: 'sous le sol : ',
    gait: 'Allure', tripod: 'Tripode', wave: 'Vague', ripple: 'Ondulation', metachronal: 'Métachronale', tetrapod: 'Tétrapode', step: 'Pas', direction: 'Direction', turn: 'Rotation', lift: 'Levée', frames: 'Images', gait_help: 'Au sol, tire la flèche pour choisir le pas et sa direction. En vert : ce que Rocky s’autorise en marchant.',
    bad_frames: (n, all, legs) => `${n} images sur ${all} hors de portée : ${legs}`, weakest: mm => `Tout est à portée. Équilibre le plus faible : ${mm}\u00a0mm.`, falls: 'Tout est à portée, mais il bascule à un moment.',
    angles: 'Copier ou coller des angles', angles_help: '18 valeurs par ligne, une ligne par pose : L1, L2, L3, R1, R2, R3, avec hanche, cuisse, tibia.', copy: 'Copier', apply: 'Appliquer', copied: 'Angles copiés.', not_copied: 'Le navigateur a refusé la copie : sélectionne le texte et copie-le.', wrong_line: (line, n) => `Ligne ${line} : il faut 18 nombres, il y en a ${n}.`, nothing: 'Colle au moins une ligne de 18 angles.', too_many: n => `${n} poses au plus.`,
    previous: 'Image précédente (←)', play: 'Lire ou mettre en pause (Espace)', next: 'Image suivante (→)', speed: 'Vitesse', lost: 'Le simulateur ne répond plus. Tourne-t-il encore dans le terminal ?' },
};
let cur;                            // pose displayed, as studio.py describes it
await startLanguage(TEXT, () => refresh());

const M = 0.001, JOINTS = ['coxa', 'femur', 'tibia'], GREEN = '#3f8f60', RED = '#7d3a33';
const getJson = async path => (await fetch(path)).json();
async function compute(what, data) {
  let r;
  try { r = await fetch(`/sim/studio/${what}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }); } catch (e) { throw new Error(t('lost')); }
  const answer = await r.json();
  if (!r.ok) throw new Error(answer.error);
  return answer;
}
const [info, meta] = await Promise.all([getJson('/sim/scene'), getJson('/sim/studio/meta')]);

// ------------------------------------------------------------------ scene
const scene = new THREE.Scene();
scene.background = new THREE.Color('#2b313b');
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
const camera = new THREE.PerspectiveCamera(40, 1, 0.02, 30);
camera.position.set(0.85, -0.85, 0.62);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.target.set(0, 0, 0.08);
orbit.maxPolarAngle = Math.PI / 2 - 0.02; orbit.minDistance = 0.2; orbit.maxDistance = 4; orbit.enableDamping = true; orbit.keys = {};
const sun = light(scene);
sun.position.set(0.8, -1.1, 2.6);
mesh(new THREE.CircleGeometry(3, 64), mat('#59616e'), 0, 0, -0.001, scene).castShadow = false;
const grid = new THREE.GridHelper(3, 60, '#8d97a6', '#6a7381');       // 5 cm
grid.rotation.x = Math.PI / 2; scene.add(grid);

const body = new THREE.Group();
scene.add(body);
const { joints, parts } = await buildRobot(info, body, new THREE.MeshBasicMaterial({ color: '#e8a33d' }));
parts.forEach((leg, i) => leg.forEach(m => { m.userData.leg = i; }));

// What he stands on: area between the feet on the ground, and his center of mass above it
const flat = (color, opacity) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide });
const support = new THREE.Mesh(new THREE.BufferGeometry(), flat(GREEN, 0.35)), edge = new THREE.LineLoop(new THREE.BufferGeometry(), new THREE.LineBasicMaterial());
const center = new THREE.Mesh(new THREE.RingGeometry(0.006, 0.011, 32), flat('#fff', 1));
for (const [g, n] of [[support, 6], [edge, 6]]) { g.geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.frustumCulled = false; }
support.geometry.setIndex([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5]);
center.position.z = 0.004;
const ground = new THREE.Group(); ground.add(support, edge, center); scene.add(ground);

const paths = new THREE.Group(); scene.add(paths);

// Stair step, 32 cm deep and 52 cm wide like in the original simulator
const stair = mesh(new THREE.BoxGeometry(0.32, 0.52, 1), new THREE.MeshStandardMaterial({ color: '#c88c46', transparent: true, opacity: 0.45 }), 0, 0, 0, scene);
stair.add(new THREE.LineSegments(new THREE.EdgesGeometry(stair.geometry), new THREE.LineBasicMaterial({ color: '#e8b273' })));
stair.castShadow = false; stair.visible = false;

// Step of the gait: an arrow on the ground, its tip can be pulled
const ARROW_FROM = 0.33, ARROW_SCALE = 1.5;
const arrow = new THREE.Group(), shaft = mesh(new THREE.PlaneGeometry(1, 0.012), flat('#e8a33d', 0.95), 0, 0, 0, arrow);
const tip = mesh(new THREE.ConeGeometry(0.022, 0.05, 24).rotateZ(-Math.PI / 2), mat('#e8a33d'), 0, 0, 0.012, arrow);
arrow.position.z = 0.004; arrow.visible = false; shaft.castShadow = false; scene.add(arrow);

// The handle: at the foot of the picked leg, or on the body (up and down only)
const handle = new THREE.Object3D(); scene.add(handle);
const pull = new TransformControls(camera, renderer.domElement);
pull.setSize(0.75); pull.attach(handle); scene.add(pull.getHelper());

// ------------------------------------------------------------------ state
let mode = 'pose', picked = 0;      // picked: leg 0 to 5, or 'body'
let film = null, at = 0, playing = false, last = 0;     // film: { frames, cycle_s }
const history = [];
const walk = { step: meta.step, direction: 0, turn: 0, lift: 0, height: meta.rest.height, frames: 60 };
const only = ({ angles, height }) => ({ angles, height });

function remember() {
  if (film) { film = null; playing = false; refreshPlayer(); }
  history.push(only(cur)); if (history.length > 200) history.shift();
  $('undo').disabled = false;
}
// One request at a time; while it is on its way, only the latest change is kept
const queue = {};
async function ask(what, data, use) {
  const q = queue[what] ||= { busy: false };
  q.next = [data, use];
  if (q.busy) return;
  q.busy = true;
  while (q.next) {
    const [make, then] = q.next; q.next = null;
    try { then(await compute(what, make())); } catch (e) { toast(e.message); }
  }
  q.busy = false;
}
const change = make => ask('pose', make, show);
function show(frame) { cur = frame; place(frame); refresh(); }

// ------------------------------------------------------------------ drawing a pose
function place(a, b = a, k = 0) {                       // k: from a to b
  const mix = (x, y) => x + (y - x) * k;
  body.position.z = mix(a.height, b.height) * M;
  bend(joints, j => mix(a.joints[j], b.joints[j]));
  if (!pull.dragging) handle.position.set(...(picked === 'body' ? [0, 0, a.height] : a.feet[picked]).map(v => v * M));
  parts.forEach((leg, i) => leg.forEach((m, j) => {
    const over = a.over.includes(i * 3 + j) || a.short.includes(i);
    m.material.emissive.set(over ? '#b3261a' : mode === 'pose' && picked === i ? '#8a5500' : '#000');
  }));
  const p = a.support, color = a.margin === null || a.margin < 0 ? '#ef6b5b' : a.margin < 20 ? '#e8a33d' : '#6cc58d';
  for (const g of [support, edge]) {
    p.forEach(([x, y], i) => g.geometry.attributes.position.setXYZ(i, x * M, y * M, 0.003));
    g.geometry.attributes.position.needsUpdate = true; g.material.color.set(color);
  }
  support.geometry.setDrawRange(0, Math.max(0, p.length - 2) * 3); edge.geometry.setDrawRange(0, p.length);
  center.position.x = a.com[0] * M; center.position.y = a.com[1] * M;
}
const legName = i => t(meta.labels[i]);
const tidy = v => (Math.round(v * 10) / 10 || 0);       // no -0

function refresh() {
  if (!cur) return;
  $('balance').textContent = cur.margin === null || cur.margin < 0 ? t('tips') : `${Math.round(cur.margin)} mm`;
  $('balance').className = cur.margin === null || cur.margin < 0 ? 'bad' : cur.margin < 20 ? 'warm' : 'ok';
  document.querySelectorAll('#legs button').forEach((b, i) => {
    b.classList.toggle('on', i === picked); b.setAttribute('aria-pressed', i === picked);
    b.classList.toggle('over', cur.short.includes(i) || cur.over.some(k => Math.floor(k / 3) === i));
  });
  const leg = picked === 'body' ? shownLeg : picked;
  shownLeg = leg;
  JOINTS.forEach((j, n) => jointRows[n].set(cur.angles[leg * 3 + n], cur.over.includes(leg * 3 + n)));
  $('foot').querySelectorAll('input').forEach((e, n) => { if (document.activeElement !== e) e.value = tidy(cur.feet[leg][n]); });
  bodyRow.set(cur.height);
  const names = list => [...new Set(list)].map(legName).join(', ');
  const notes = [];
  if (cur.short.length) notes.push(t('unreachable') + names(cur.short));
  if (cur.over.length) notes.push(t('beyond') + names(cur.over.map(k => Math.floor(k / 3))));
  const under = cur.feet.flatMap((f, i) => f[2] < -1 ? [i] : []);
  if (under.length) notes.push(t('below') + names(under));
  const note = notes.join('. ');
  $('pose-note').textContent = note && note[0].toUpperCase() + note.slice(1) + '.'; $('pose-note').className = 'note bad';
  if (document.activeElement !== $('angles')) $('angles').value = 'S ' + cur.angles.map(a => a.toFixed(1)).join(' ');
  refreshPlayer();
}

// ------------------------------------------------------------------ sliders
/** A name, a slider and a number for the same value. set(value, over) shows it. */
function row(parent, name, [min, max], step, { start = () => {}, input, allowed }) {
  const e = document.createElement('div'); e.className = 'value';
  e.innerHTML = '<span></span><input type="range"><input type="number">';
  const [label, range, number] = e.children;
  label.dataset.t = name; label.textContent = t(name);
  for (const i of [range, number]) { i.min = min; i.max = max; i.step = step; i.setAttribute('aria-label', name); }
  let moving = false;
  const go = v => { if (!Number.isFinite(v)) return; if (!moving) { moving = true; start(); } input(Math.max(min, Math.min(max, v))); };
  range.oninput = () => { number.value = range.value; go(+range.value); };
  range.onchange = () => { moving = false; };
  number.onchange = () => { go(number.valueAsNumber); moving = false; };
  parent.append(e);
  let zone;
  return {
    allow([lo, hi]) {
      zone = [lo, hi];
      const at = v => `${((Math.max(min, Math.min(max, v)) - min) / (max - min) * 100).toFixed(1)}%`;
      range.style.background = `linear-gradient(to right, ${RED} ${at(lo)}, ${GREEN} ${at(lo)} ${at(hi)}, ${RED} ${at(hi)})`;
    },
    set(v, over = zone && (v < zone[0] || v > zone[1])) {
      range.value = v; if (document.activeElement !== number) number.value = tidy(v);
      e.classList.toggle('over', !!over);
    },
  };
}

let shownLeg = 0, held;             // held: pose at the start of a move of the body, so that the feet come back exactly
// Hips, thighs and shins have the same kind of range on every leg; a bit more, to show the ends
const jointRows = JOINTS.map((j, n) => {
  const all = [0, 1, 2, 3, 4, 5].map(i => meta.limits[i * 3 + n]);
  return row($('joints'), j, [Math.min(...all.map(l => l[0])) - 15, Math.max(...all.map(l => l[1])) + 15], 0.5, {
    start: remember,
    input: v => { const k = shownLeg * 3 + n; change(() => ({ angles: cur.angles.map((a, i) => i === k ? v : a), height: cur.height })); },
  });
});
const bodyRow = row($('body'), 'height', meta.height_range, 1, { start: () => { remember(); held = only(cur); }, input: v => change(() => ({ ...held, lift_to: v })) });

for (const i of [0, 3, 1, 4, 2, 5]) {                   // like Rocky seen from above
  const b = document.createElement('button');
  b.dataset.t = meta.labels[i]; b.textContent = legName(i); b.onclick = () => pick(i);
  $('legs').append(b); b.style.order = i % 3 * 2 + (i > 2);
}
{ const all = [...$('legs').children]; [0, 2, 4, 1, 3, 5].forEach(k => $('legs').append(all[k])); }      // DOM order = leg order; `order` keeps the layout

function pick(what) {
  picked = what;
  pull.showX = pull.showY = what !== 'body';
  if (what !== 'body') jointRows.forEach((r, n) => r.allow(meta.limits[what * 3 + n]));
  if (cur) { place(cur); refresh(); }
}
$('foot').querySelectorAll('input').forEach(e => {
  e.onchange = () => {
    const to = [...$('foot').querySelectorAll('input')].map(i => i.valueAsNumber);
    if (to.some(v => !Number.isFinite(v))) return refresh();
    const leg = shownLeg; remember(); e.blur(); change(() => ({ ...only(cur), foot: { leg, to } }));
  };
});
const start = pose => { remember(); change(() => pose); };
$('rest').onclick = () => start(meta.rest);
$('neutral').onclick = () => start(meta.neutral);
$('ground').onclick = () => { remember(); change(() => ({ ...only(cur), ground: true })); };
function undo() {
  const pose = history.pop();
  $('undo').disabled = !history.length;
  if (pose) { film = null; playing = false; change(() => pose); }
}
$('undo').onclick = undo;

// ------------------------------------------------------------------ hands on the 3D model
pull.addEventListener('dragging-changed', e => {
  orbit.enabled = !e.value;
  if (e.value) { remember(); held = only(cur); } else if (cur) place(cur);      // back on the foot, if it could not follow
});
pull.addEventListener('objectChange', () => {
  const to = handle.position.toArray().map(v => v / M), leg = picked;
  if (leg === 'body') change(() => ({ ...held, lift_to: to[2] }));
  else change(() => ({ ...only(cur), foot: { leg, to } }));
});
const ray = new THREE.Raycaster(), floor = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);
function aim(e) { ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), camera); return ray; }
const view = $('view');
let pressed = null, steering = false;
const overTip = e => mode === 'gait' && aim(e).intersectObject(tip).length > 0;
// Before the camera controls, which listen to the canvas itself
document.addEventListener('pointerdown', e => {
  if (e.target !== view) return;
  if (document.activeElement) document.activeElement.blur();
  if (e.button === 0 && overTip(e)) { steering = true; view.setPointerCapture(e.pointerId); e.stopPropagation(); return; }
  pressed = [e.clientX, e.clientY, pull.axis];
}, true);
view.addEventListener('pointermove', e => {
  if (steering) {
    const p = aim(e).ray.intersectPlane(floor, new THREE.Vector3());
    if (!p) return;
    const step = Math.round((Math.hypot(p.x, p.y) - ARROW_FROM) / ARROW_SCALE / M / 5) * 5;
    walk.step = Math.max(0, Math.min(200, step));
    walk.direction = Math.round(-Math.atan2(p.y, p.x) * 180 / Math.PI / 5) * 5 || 0;
    makeGait();
  } else if (mode === 'gait' && !e.buttons) view.style.cursor = overTip(e) ? 'grab' : '';
});
for (const type of ['pointerup', 'pointercancel']) view.addEventListener(type, e => {
  if (steering) { steering = false; return; }
  const p = pressed; pressed = null;
  // A click, not a turn of the camera nor a pull on the handle
  if (type !== 'pointerup' || mode !== 'pose' || !p || p[2] || Math.hypot(e.clientX - p[0], e.clientY - p[1]) > 4) return;
  const hit = aim(e).intersectObject(body, true)[0];
  if (hit) pick(hit.object.userData.leg ?? 'body');
});

// ------------------------------------------------------------------ gaits
const walkRows = Object.fromEntries([['step', [0, 200], 5], ['direction', [-180, 180], 5], ['turn', [-45, 45], 1], ['lift', [0, 120], 1], ['height', [60, 220], 1], ['frames', [10, 240], 10]]
  .map(([name, range, step]) => [name, row($('walk'), name, range, step, { input: v => { walk[name] = v; makeGait(); } })]));
for (const name of meta.gait_names) { const o = document.createElement('option'); o.value = name; o.dataset.t = name; o.textContent = t(name); $('name').append(o); }
function allowGait() {
  const g = meta.gaits[$('name').value];
  walkRows.step.allow([0, g.step_max]); walkRows.turn.allow([-g.turn_max, g.turn_max]); walkRows.lift.allow([0, g.lift_max]);
  walk.lift = g.lift_max;
}
$('name').onchange = e => { allowGait(); makeGait(); e.target.blur(); };

function makeGait() {
  for (const [name, r] of Object.entries(walkRows)) r.set(walk[name]);
  const length = Math.max(0.02, walk.step * M * ARROW_SCALE);
  arrow.rotation.z = -walk.direction * Math.PI / 180;
  shaft.scale.x = length; shaft.position.x = ARROW_FROM + length / 2 - 0.02; tip.position.x = ARROW_FROM + walk.step * M * ARROW_SCALE;
  ask('gait', () => ({ name: $('name').value, ...walk }), r => { if (mode === 'gait') load(r); });
}
const trouble = f => f.short.length > 0 || f.over.length > 0;
function load(r) {
  const was = film ? at / film.frames.length : 0;
  if (!film) playing = true;
  film = r; at = was * r.frames.length;
  const n = r.frames.length, bad = r.frames.filter(trouble);
  $('scrub').max = n - 1;
  $('scrub').style.background = bad.length ? `linear-gradient(to right, ${r.frames.map((f, i) => `${trouble(f) ? '#ef6b5b' : '#4a5261'} ${(i / n * 100).toFixed(1)}% ${((i + 1) / n * 100).toFixed(1)}%`).join(', ')})` : '';
  drawPaths();
  setFrame(Math.floor(at), true);
}
function gaitNote() {
  if (!film || mode !== 'gait') return;
  const bad = film.frames.filter(trouble), weakest = Math.min(...film.frames.map(f => f.margin === null ? -1 : f.margin));
  const legs = [...new Set(bad.flatMap(f => [...f.short, ...f.over.map(k => Math.floor(k / 3))]))].sort().map(legName).join(', ');
  $('gait-note').textContent = bad.length ? t('bad_frames')(bad.length, film.frames.length, legs) : weakest < 0 ? t('falls') : t('weakest')(Math.round(weakest));
  $('gait-note').className = `note ${bad.length || weakest < 0 ? 'bad' : weakest < 20 ? 'warm' : 'ok'}`;
}
function drawPaths() {                                   // one dot per frame: far apart = fast
  for (const dots of paths.children) { dots.geometry.dispose(); dots.dispose(); }
  paths.clear();
  if (!film || mode !== 'gait') return;
  const n = film.frames.length, dots = new THREE.InstancedMesh(new THREE.SphereGeometry(0.0022, 10, 8), new THREE.MeshBasicMaterial(), n * 6);
  const ok = new THREE.Color('#7fd6ff'), no = new THREE.Color('#ff5a48'), where = new THREE.Matrix4();
  film.frames.forEach((f, k) => f.feet.forEach((foot, i) => {
    dots.setMatrixAt(k * 6 + i, where.makeTranslation(...foot.map(v => v * M)));
    dots.setColorAt(k * 6 + i, f.short.includes(i) || f.over.some(o => Math.floor(o / 3) === i) ? no : ok);
  }));
  paths.add(dots);
}

// ------------------------------------------------------------------ player
function setFrame(k, fresh = false) {
  const n = film.frames.length; k = (k % n + n) % n;
  if (!fresh && film.frames[k] === cur) return;
  cur = film.frames[k]; refresh();
  if (!playing) place(cur);
}
function refreshPlayer() {
  $('player').hidden = !film;
  if (!film) return;
  const k = film.frames.indexOf(cur);
  $('run').classList.toggle('on', playing);
  if (k >= 0) { $('scrub').value = k; $('count').textContent = `${k + 1} / ${film.frames.length}`; }
  gaitNote();
}
function run(on) { playing = on; at = Math.floor(at); if (!on) place(cur); refreshPlayer(); }
function jump(k) { const n = film.frames.length; playing = false; at = (k % n + n) % n; setFrame(at, true); }
$('run').onclick = () => run(!playing);
$('previous').onclick = () => jump(Math.floor(at) - 1);
$('next').onclick = () => jump(Math.floor(at) + 1);
$('scrub').oninput = () => jump(+$('scrub').value);
$('speed').onchange = e => e.target.blur();
addEventListener('keydown', e => {
  if (/TEXTAREA|SELECT/.test(e.target.tagName) || e.target.type === 'number') return;
  if ((e.metaKey || e.ctrlKey) && e.code === 'KeyZ' && !e.shiftKey && mode === 'pose') { e.preventDefault(); return undo(); }
  if (!film || e.metaKey || e.ctrlKey || e.altKey || e.target.type === 'range') return;
  if (e.code === 'Space') { if (e.target.tagName === 'BUTTON') e.target.blur(); run(!playing); }
  else if (e.code === 'ArrowLeft') jump(Math.floor(at) - 1);
  else if (e.code === 'ArrowRight') jump(Math.floor(at) + 1);
  else return;
  e.preventDefault();
});

// ------------------------------------------------------------------ angles as text
$('copy').onclick = async () => {
  $('angles').blur(); refresh();
  try { await navigator.clipboard.writeText($('angles').value); toast(t('copied')); } catch (e) { $('angles').select(); toast(t('not_copied')); }
};
$('apply').onclick = () => {
  const lines = $('angles').value.split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#')), frames = [];
  for (const [i, l] of lines.entries()) {
    const v = l.replace(/^S\s+/i, '').split(/[,;\s]+/).filter(Boolean).map(Number);
    if (v.length !== 18 || !v.every(Number.isFinite)) return toast(t('wrong_line')(i + 1, v.filter(Number.isFinite).length));
    frames.push(v);
  }
  if (!frames.length) return toast(t('nothing'));
  if (frames.length > meta.max_frames) return toast(t('too_many')(meta.max_frames));
  setMode('pose'); remember();
  if (frames.length === 1) change(() => ({ angles: frames[0], height: cur.height, ground: true }));
  else ask('poses', () => ({ frames }), r => load({ ...r, cycle_s: 2 }));      // 2 s for all of them, like the original simulator
};

// ------------------------------------------------------------------ what is shown
function setMode(m) {
  if (m === mode && cur) return;
  mode = m;
  $('pose').hidden = m !== 'pose'; $('gait').hidden = $('paths-row').hidden = m !== 'gait';
  for (const x of ['pose', 'gait']) $(`tab-${x}`).classList.toggle('on', x === m);
  arrow.visible = m === 'gait';
  pull.enabled = pull.getHelper().visible = m === 'pose';
  view.style.cursor = '';
  if (m === 'pose') { film = null; playing = false; drawPaths(); if (cur) { place(cur); refresh(); } }      // the frame displayed becomes the pose
  else { film = null; at = 0; makeGait(); }
}
$('tab-pose').onclick = () => setMode('pose');
$('tab-gait').onclick = () => setMode('gait');
const stairAt = { stair_h: 175, stair_d: 250 };
const stairRows = [['stair_h', [10, 300]], ['stair_d', [0, 600]]].map(([name, range]) => [name, row($('stair'), name, range, 5, { input: v => { stairAt[name] = v; moveStair(); } })]);
function moveStair() {
  for (const [name, r] of stairRows) r.set(stairAt[name]);
  stair.scale.z = stairAt.stair_h * M; stair.position.set(stairAt.stair_d * M + 0.16, 0, stairAt.stair_h * M / 2);
}
$('see-support').onchange = e => { ground.visible = e.target.checked; };
$('see-paths').onchange = e => { paths.visible = e.target.checked; };
$('see-stair').onchange = e => { stair.visible = e.target.checked; $('stair').hidden = !e.target.checked; };

function draw(now) {
  requestAnimationFrame(draw);
  const w = innerWidth, h = innerHeight, size = renderer.getSize(new THREE.Vector2());
  if (size.x !== w || size.y !== h) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (playing && film) {
    const n = film.frames.length;
    at = (at + dt * $('speed').value * n / film.cycle_s) % n;
    setFrame(Math.floor(at));
    place(cur, film.frames[(Math.floor(at) + 1) % n], at % 1);
  }
  orbit.update();
  renderer.render(scene, camera);
}

moveStair();
allowGait();
$('undo').disabled = true;
pick(0);
$('tab-pose').classList.add('on'); $('paths-row').hidden = true;
change(() => meta.rest);
requestAnimationFrame(draw);
