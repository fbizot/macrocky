// Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
//
// French or English, for the pages of the extended simulator and for Rocky.
// data-t: text of an element, data-title: its tooltip.
export const $ = id => document.getElementById(id);
export let lang = navigator.language.startsWith('fr') ? 'fr' : 'en';
let texts, changed = () => {};
export const t = k => texts[lang][k];

export function applyLanguage() {
  document.documentElement.lang = $('lang').value = lang;
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t); });
  document.querySelectorAll('[data-title]').forEach(e => { e.title = t(e.dataset.title); });
  document.title = t('title');
  changed();
}

/** all: { en, fr }. onChange: the texts that the page writes itself. */
export async function startLanguage(all, onChange) {
  texts = all; changed = onChange;
  try { lang = (await (await fetch('/sim/language')).json()).language || lang; } catch (e) { /* the browser's language, then */ }
  applyLanguage();
  // The pages, and Rocky himself: the brain reads this choice when it starts
  $('lang').onchange = async e => {
    lang = e.target.value; applyLanguage(); e.target.blur();
    try {
      const r = await fetch('/sim/language', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ language: lang }) });
      toast(r.ok ? t('speaks') : t('unsaved') + (await r.json()).error);
    } catch (err) { toast(t('unsaved') + err.message); }
  };
}

let toastTimer;
export function toast(text) {
  $('toast').textContent = text; $('toast').style.display = 'block';
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { $('toast').style.display = 'none'; }, 5000);
}
