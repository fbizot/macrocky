// Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
//
// Pages of sim/server.py in French or English. The pages are written in
// English; the English text is the key. A text that is missing here stays in
// English (tests/test_sim_language.py checks the static ones).
"use strict";
const FR = {
  // Both pages
  "Hexapod -- 3D Simulator": "Hexapode -- Simulateur 3D",
  "Hexapod -- Emote Studio": "Hexapode -- Studio d’émotes",
  "Language": "Langue",
  "Body": "Corps",
  "Step reference": "Repère de marche d’escalier",
  "(visual only, no collision)": "(visuel seulement, sans collision)",
  "Show": "Afficher",
  "height": "hauteur",
  "distance": "distance",
  "Selected leg": "Patte sélectionnée",
  "FRONT": "AVANT",
  "coxa": "coxa", "femur": "fémur", "tibia": "tibia",
  "wire": "servo", "foot": "pied", "world": "monde", "/body": "/corps",
  "Load": "Charger",
  "Error: ": "Erreur : ",
  "Error: server unreachable.": "Erreur : le serveur ne répond pas.",
  "Rocky will speak English the next time the Brain starts.": "Rocky parlera français au prochain démarrage du Brain.",
  "Language not saved for Rocky: ": "Langue non enregistrée pour Rocky : ",

  // Simulator
  "Height": "Hauteur",
  "Ground clearance:": "Garde au sol :",
  "  (foot/feet below the ground!)": "  (pied sous le sol !)",
  "Neutral (femur flat / tibia vertical)": "Neutre (fémur à plat / tibia vertical)",
  "IK rest (0°)": "Repos IK (0°)",
  "Joints (wire degrees, S-frame order)": "Articulations (degrés servo, ordre de la trame S)",
  "Green zone on the slider = measured limits. Click a leg to select it.":
    "Zone verte du curseur = limites mesurées. Clique sur une patte pour la sélectionner.",
  "Gait": "Allure",
  "tripod": "tripode", "tetrapod": "tétrapode", "metachronal": "métachronale", "wave": "vague", "ripple": "ondulation",
  "step": "pas", "lift": "levée", "direction°": "direction°", "rotation": "rotation", "frames": "images",
  "Generate + play": "Générer + jouer",
  "Sequence playback": "Lecture de la séquence",
  "Export the displayed pose": "Exporter la pose affichée",
  "Generate export": "Générer l’export",
  "Send to PyBullet (physics)": "Envoyer à PyBullet (physique)",
  "S frame + config.py suggestion": "Trame S + suggestion pour config.py",
  "Paste angles (1 line = 18 angles = 1 frame)": "Coller des angles (1 ligne = 18 angles = 1 image)",
  "e.g.: -6.0 -5.2 7.1 6.0 -1.2 8.1 ... (18 values, order L1,L2,L3,R1,R2,R3 x coxa,femur,tibia)":
    "ex. : -6.0 -5.2 7.1 6.0 -1.2 8.1 ... (18 valeurs, ordre L1,L2,L3,R1,R2,R3 x coxa,fémur,tibia)",
  "⚠ {n}/{total} frames clamped/out of reach": "⚠ {n}/{total} images bridées ou hors de portée",
  "# S frame (wire degrees, order L1,L2,L3,R1,R2,R3 × coxa,femur,tibia)":
    "# Trame S (degrés servo, ordre L1,L2,L3,R1,R2,R3 × coxa,fémur,tibia)",
  "Launching…": "Lancement…",
  "PyBullet window launched: this pose, in real physics.": "Fenêtre PyBullet lancée : cette pose, en physique réelle.",
  "line {line}: {n} values (18 expected)": "ligne {line} : {n} valeurs (18 attendues)",

  // Emote Studio
  "drag to resize": "glisser pour redimensionner",
  "Emote Studio": "Studio d’émotes",
  "← simulator": "← simulateur",
  "Poses and animations in wire degrees, playable on the real robot (emote_player.py).":
    "Poses et animations en degrés servo, jouables sur le vrai robot (emote_player.py).",
  "Column width": "Largeur des colonnes",
  "↶ Undo": "↶ Annuler",
  "Undo (Ctrl+Z)": "Annuler (Ctrl+Z, ou Cmd+Z sur Mac)",
  "Reference height": "Hauteur de référence",
  "This height alone does NOT make the robot stand up or crouch (at rest, the IK always gives the same angles whatever the height, because of the geometry). For a real height move, use \"up/down\" in Body posture (feet kept on the ground). This setting is the reference for the posture and for individual legs.":
    "Cette hauteur seule ne fait NI lever NI accroupir le robot (au repos, l’IK donne toujours les mêmes angles quelle que soit la hauteur, à cause de la géométrie). Pour un vrai mouvement en hauteur, utilise « haut/bas » dans Posture du corps (les pieds restent au sol). Ce réglage sert de référence à la posture et aux pattes prises une par une.",
  "Rest (0°)": "Repos (0°)",
  "Stability (static)": "Stabilité (statique)",
  "show the support polygon + center": "afficher le polygone d’appui + le centre",
  "Green = the body center projects INSIDE the polygon of the grounded feet (statically stable). Red = outside (the robot would tip over). Approximation: geometric body center ≈ center of gravity. For the physical truth (dynamics, inertia), use the PyBullet test.":
    "Vert = le centre du corps se projette DANS le polygone des pieds au sol (stable à l’arrêt). Rouge = dehors (le robot basculerait). Approximation : centre géométrique du corps ≈ centre de gravité. Pour la vérité physique (dynamique, inertie), utilise le test PyBullet.",
  "Body posture (6DOF)": "Posture du corps (6 axes)",
  "The feet stay PLANTED on the ground (fixed position): the body (rectangle in the 3D view) tilts/shifts relative to them, as on the real robot. Set the global posture FIRST, adjust a single leg AFTER (e.g. raise it to wave): the leg setting combines with the current posture without overwriting it.":
    "Les pieds restent PLANTÉS au sol (position fixe) : le corps (rectangle dans la vue 3D) s’incline et se décale par rapport à eux, comme sur le vrai robot. Règle D’ABORD la posture globale, ENSUITE une patte seule (par ex. la lever pour saluer) : le réglage de la patte s’ajoute à la posture sans l’écraser.",
  "Reset the posture (0)": "Remettre la posture à zéro",
  "fwd/back": "av./arr.", "up/down": "haut/bas", "left/right": "g./dr.", "roll": "roulis", "pitch": "tangage", "yaw": "lacet",
  "Joints (wire degrees)": "Articulations (degrés servo)",
  "Layout = robot seen from above (front at the top). The → ← arrows between each pair copy ONE leg to its twin (local mirror). Green zone on the slider = measured limits. Click a leg to select it.":
    "Disposition = robot vu de dessus (avant en haut). Les flèches → ← entre deux pattes copient UNE patte sur sa jumelle (miroir local). Zone verte du curseur = limites mesurées. Clique sur une patte pour la sélectionner.",
  "Left/right symmetry": "Symétrie gauche (L) / droite (R)",
  "Copy L→R": "Copier L→R", "Copy R→L": "Copier R→L", "Swap L↔R": "Échanger L↔R",
  "Mirror computed on the foot positions (sagittal plane): set one side, copy it to the other for a symmetric pose. \"Swap\" moves an asymmetric pose to the other side (e.g. a wave of the left leg → right leg). These buttons act on the <b>3 pairs at once</b>; for a single leg, use the → ← arrows in \"Joints\".":
    "Miroir calculé sur la position des pieds (plan sagittal) : règle un côté, copie-le sur l’autre pour une pose symétrique. « Échanger » passe une pose asymétrique de l’autre côté (par ex. un salut de la patte gauche → patte droite). Ces boutons agissent sur les <b>3 paires à la fois</b> ; pour une seule patte, utilise les flèches → ← dans « Articulations ».",
  "Keyframes": "Images clés",
  "onion-skin": "pelure d’oignon",
  "shows the previous (cyan) and next (orange) keyframes as ghosts in the 3D view, to see where the move comes from and goes to":
    "montre en transparence dans la vue 3D l’image clé précédente (cyan) et la suivante (orange), pour voir d’où vient le mouvement et où il va",
  "Deselect": "Désélectionner",
  "<b>transition</b> = time to go from the previous pose to this one (= speed of the move: longer = slower). <b>hold</b> = time frozen on the pose once reached. 1st keyframe: its transition is only used for the return if \"loop\" is checked.":
    "<b>transition</b> = temps pour passer de la pose précédente à celle-ci (= vitesse du mouvement : plus long = plus lent). <b>pause</b> = temps figé sur la pose une fois atteinte. 1<sup>re</sup> image clé : sa transition ne sert qu’au retour, si « boucle » est coché.",
  "loop (back to kf0 at the end of the cycle)": "boucle (retour à l’image clé 0 en fin de cycle)",
  "lift height": "hauteur de levée",
  "\"lift\" box PER keyframe (in each block below): check it for the transition that brings the robot into position (the feet move in an arc, without scraping); uncheck it for the following transitions once in place (fine moves that do not need a lift, lifting anyway makes them move oddly). The arc height is shared by all the transitions with \"lift\" checked.":
    "Case « levée » PAR image clé (dans chaque bloc ci-dessous) : coche-la pour la transition qui met le robot en position (les pieds bougent en arc, sans frotter) ; décoche-la pour les transitions suivantes une fois en place (mouvements fins qui n’ont pas besoin de levée : lever quand même les rend étranges). La hauteur de l’arc est commune à toutes les transitions où « levée » est coché.",
  "+ Capture the current pose": "+ Capturer la pose actuelle",
  "Preview / Playback": "Aperçu / Lecture",
  "Preview": "Aperçu",
  "This editor is pure kinematics: it does NOT know whether a pose stands up (no gravity, no center of gravity). Test it in real physics:":
    "Cet éditeur est purement cinématique : il ne sait PAS si une pose tient debout (ni gravité, ni centre de gravité). Teste-la en physique réelle :",
  "🪲 Test the ANIMATION in PyBullet": "🪲 Tester l’ANIMATION dans PyBullet",
  "Pose only": "Pose seule",
  "⚠️ Drives the REAL robot servos over SSH: check that the robot is standing, clear of obstacles, and that <code>hexapod-controller.service</code> (gamepad) is not running (same serial port) before clicking:":
    "⚠️ Commande les VRAIS servos du robot par SSH : avant de cliquer, vérifie que le robot est debout, sans obstacle autour, et que <code>hexapod-controller.service</code> (manette) ne tourne pas (même port série) :",
  "🤖 Play on the ROBOT (SSH)": "🤖 Jouer sur le ROBOT (SSH)",
  "Save / Load": "Enregistrer / Charger",
  "emote_name (letters/digits/_/-)": "nom_emote (lettres/chiffres/_/-)",
  "Save": "Enregistrer",
  "New": "Nouvelle",
  "description (optional)": "description (facultative)",
  "JSON (debug/copy)": "JSON (débogage/copie)",
  "Show / refresh": "Afficher / actualiser",
  "copies ONLY {leg} from another keyframe into the current pose (if a keyframe is selected, overwrites it live like any other leg change)":
    "copie SEULEMENT {leg} d’une autre image clé dans la pose actuelle (si une image clé est sélectionnée, elle est modifiée en direct, comme pour tout autre changement de patte)",
  "copy {leg} from": "copier {leg} de",
  "↙ paste": "↙ coller",
  "paste the copied leg here": "coller ici la patte copiée",
  "Copy {a} → {b}": "Copier {a} → {b}",
  "⚠ only {n} foot/feet on the ground: no support polygon (unstable).": "⚠ seulement {n} pied(s) au sol : pas de polygone d’appui (instable).",
  "✅ Stable, margin {mm} mm ({n} feet on the ground)": "✅ Stable, marge {mm} mm ({n} pieds au sol)",
  "❌ UNSTABLE: center outside the support polygon ({n} feet on the ground)": "❌ INSTABLE : centre hors du polygone d’appui ({n} pieds au sol)",
  "⚠ {n}/6 legs out of reach": "⚠ {n}/6 pattes hors de portée",
  "⚠ {n} leg(s) out of reach": "⚠ {n} patte(s) hors de portée",
  "⚠ {n}/{total} frames out of reach": "⚠ {n}/{total} images hors de portée",
  "✏️ Editing keyframe #{n} live (any pose/posture/height change overwrites it)":
    "✏️ Image clé n° {n} en cours de modification (tout changement de pose, de posture ou de hauteur la remplace)",
  "○ No keyframe selected: the pose composed above affects nothing until you click \"Capture\"":
    "○ Aucune image clé sélectionnée : la pose composée ne change rien tant que tu ne cliques pas sur « Capturer »",
  "No keyframe. Set a pose above then \"Capture the current pose\".": "Aucune image clé. Règle une pose, puis « Capturer la pose actuelle ».",
  "drag to reorder": "glisser pour réordonner",
  "click = select · drag ⠿ = reorder": "clic = sélectionner · glisser ⠿ = réordonner",
  "time to go from the previous pose to this one (= transition speed)": "temps pour passer de la pose précédente à celle-ci (= vitesse de la transition)",
  "transition": "transition",
  "transition time from the previous pose (ms), larger = slower move": "durée de la transition depuis la pose précédente (ms), plus grand = plus lent",
  "time frozen on the pose once reached": "temps figé sur la pose une fois atteinte",
  "hold": "pause",
  "time the robot holds the pose (ms)": "temps pendant lequel le robot tient la pose (ms)",
  "(#0: transition only used when looping back)": "(n° 0 : transition utilisée seulement au retour de boucle)",
  "easing": "courbe",
  "linear": "linéaire", "ease_in": "départ doux", "ease_out": "arrivée douce", "ease_in_out": "départ et arrivée doux",
  "this transition lifts the moving feet (no scraping)": "cette transition lève les pieds qui bougent (sans frotter)",
  "Replace with current pose": "Remplacer par la pose actuelle",
  "Duplicate": "Dupliquer",
  "No keyframe to preview.": "Aucune image clé à prévisualiser.",
  "No keyframe to play.": "Aucune image clé à jouer.",
  "No keyframe to save.": "Aucune image clé à enregistrer.",
  "Launching PyBullet…": "Lancement de PyBullet…",
  "Launching the animation in PyBullet…": "Lancement de l’animation dans PyBullet…",
  "PyBullet window launched: this pose under real gravity (watch whether the robot holds or tips over).":
    "Fenêtre PyBullet lancée : cette pose avec la vraie gravité (regarde si le robot tient ou bascule).",
  "PyBullet window launched: the animation under real gravity (replay button in the window to restart).":
    "Fenêtre PyBullet lancée : l’animation avec la vraie gravité (bouton replay dans la fenêtre pour la relancer).",
  "Play this animation on the REAL robot now?\n\nCheck that the robot is standing, clear of obstacles, and that the gamepad controller is not running at the same time (same serial port).":
    "Jouer cette animation sur le VRAI robot maintenant ?\n\nVérifie que le robot est debout, sans obstacle autour, et que le programme de la manette ne tourne pas en même temps (même port série).",
  "Sending to the robot (SSH)…": "Envoi au robot (SSH)…",
  "✅ Played on the robot.": "✅ Jouée sur le robot.",
  "failed": "échec",
  "Give the emote a name first.": "Donne d’abord un nom à l’émote.",
  "Saved: emotes/{name}.json": "Enregistrée : emotes/{name}.json",
  "Loaded: {name}": "Chargée : {name}",
  "New emote (legs at rest).": "Nouvelle émote (pattes au repos).",
  // Errors of the server
  "invalid emote name (letters/digits/_/- only)": "nom d’émote invalide (lettres/chiffres/_/- seulement)",
  "Transfer failed (pscp)": "échec du transfert (pscp)",
  "SSH timeout (Pi unreachable, or playback took too long)": "délai SSH dépassé (Pi injoignable, ou lecture trop longue)",
};

const I18N = { lang: "en" };
const clean = s => s.replace(/\s+/g, " ").trim();

// Translates an English text; {name} parts are filled in from vars.
function T(text, vars = {}) {
  const s = I18N.lang === "fr" && FR[text] !== undefined ? FR[text] : text;
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
}

// Translates the texts, tooltips and placeholders inside root. The English
// text is kept on the node, to come back to it.
I18N.apply = function (root) {
  const swap = (holder, key, now, set) => {
    const memo = holder._i18n || (holder._i18n = {});
    // A script wrote something else there since the last time: start again from it
    if (!memo[key] || memo[key].shown !== now) memo[key] = { source: now, shown: now };
    const m = memo[key], fr = FR[clean(m.source)];
    if (fr === undefined) return false;
    const next = I18N.lang === "fr" ? m.source.match(/^\s*/)[0] + fr + m.source.match(/\s*$/)[0] : m.source;
    if (next !== now) set(next);
    m.shown = next;
    return true;
  };
  (function walk(el) {
    if (/^(SCRIPT|STYLE|CANVAS)$/.test(el.tagName)) return;
    for (const a of ["title", "placeholder"])
      if (el.hasAttribute(a)) swap(el, a, el.getAttribute(a), v => el.setAttribute(a, v));
    if (el.tagName === "TEXTAREA" || el.dataset.i18n === "off") return;
    // A sentence with tags in it (<b>, <code>) is one text
    if (el.childElementCount && [...el.children].every(c => /^(B|CODE|SUP)$/.test(c.tagName))
        && swap(el, "html", el.innerHTML, v => { el.innerHTML = v; })) return;
    for (const c of [...el.childNodes]) {
      if (c.nodeType === 3) { if (c.data.trim()) swap(c, "text", c.data, v => { c.data = v; }); }
      else if (c.nodeType === 1) walk(c);
    }
  })(root);
};

// Language list at the top of the panel. onChange: redraws what the page
// writes itself. Returns once the page is in the right language.
I18N.start = async function (onChange) {
  const box = document.getElementById("language");
  box.innerHTML = `<label for="lang">Language</label>
    <select id="lang" data-i18n="off"><option value="fr">🇫🇷 Français</option><option value="en">🇬🇧 English</option></select>
    <span class="hint" id="langMsg"></span>`;
  const select = document.getElementById("lang"), msg = document.getElementById("langMsg");
  const show = lang => {
    I18N.lang = select.value = document.documentElement.lang = lang;
    I18N.apply(document.documentElement);
  };
  let saved = null;
  try { saved = (await (await fetch("/language")).json()).language; } catch (e) { /* the browser's language, then */ }
  show(saved || (navigator.language.startsWith("fr") ? "fr" : "en"));
  select.onchange = async () => {
    msg.textContent = "";
    show(select.value);
    onChange();
    let error = "";
    try {
      const r = await fetch("/language", { method: "POST", headers: { "Content-Type": "application/json" },
                                           body: JSON.stringify({ language: select.value }) });
      if (!r.ok) error = (await r.json()).error;
    } catch (e) { error = e.message; }
    msg.textContent = error ? T("Language not saved for Rocky: ") + error
                            : T("Rocky will speak English the next time the Brain starts.");
  };
};
