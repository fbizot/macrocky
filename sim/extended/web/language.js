// Rocky hexapod -- by DeadPohl (https://www.instagram.com/_deadpohl_)
// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
//
// French or English, and the name Rocky was given, for the pages of the extended
// simulator and for Rocky himself: the brain reads both when it starts.
// data-t: text of an element, data-title: its tooltip.
export const $ = id => document.getElementById(id);
export let lang = navigator.language.startsWith('fr') ? 'fr' : 'en';
let texts, changed = () => {}, name = 'Rocky';
export const t = k => { const x = texts[lang][k]; return typeof x === 'string' ? x.replaceAll('Rocky', name) : x; };

export function applyLanguage() {
  document.documentElement.lang = $('lang').value = lang;
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t); });
  document.querySelectorAll('[data-title]').forEach(e => { e.title = t(e.dataset.title); });
  document.title = t('title');
  changed();
}

const read = async key => (await (await fetch(`/sim/${key}`)).json())[key];
const save = (key, value) => fetch(`/sim/${key}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ [key]: value }) });

/** all: { en, fr }. onChange: the texts that the page writes itself. A page with
 *  a field #name-field also lets the person rename Rocky. */
export async function startLanguage(all, onChange) {
  texts = all; changed = onChange;
  try { [lang, name] = await Promise.all([read('language').then(l => l || lang), read('name')]); } catch (e) { /* the browser's language and Rocky, then */ }
  applyLanguage();
  $('lang').onchange = async e => {
    lang = e.target.value; applyLanguage(); e.target.blur();
    try {
      const r = await save('language', lang);
      toast(r.ok ? t('speaks') : t('unsaved') + (await r.json()).error);
    } catch (err) { toast(t('unsaved') + err.message); }
  };
  const field = $('name-field');
  const show = () => { if (field && document.activeElement !== field) field.value = name; };
  show();
  if (field) {
    field.onkeydown = e => { if (e.key === 'Enter') field.blur(); else if (e.key === 'Escape') { field.value = name; field.blur(); } };
    field.onchange = async () => {
      try {
        const r = await save('name', field.value), answer = await r.json();
        if (r.ok) { name = answer.name; applyLanguage(); }
        toast(r.ok ? t('renamed') : r.status === 400 ? t('bad_name') : t('name_unsaved') + answer.error);
      } catch (err) { toast(t('name_unsaved') + err.message); }
      field.value = name;
    };
  }
  // He can also be renamed elsewhere, by voice for example
  addEventListener('focus', async () => {
    try { const n = await read('name'); if (n !== name) { name = n; applyLanguage(); show(); } } catch (e) { /* the page says it when the simulator is gone */ }
  });
}

let toastTimer;
export function toast(text) {
  $('toast').textContent = text; $('toast').style.display = 'block';
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { $('toast').style.display = 'none'; }, 5000);
}
