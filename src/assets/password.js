'use strict';
function rand(max) {
  const a = new Uint32Array(1), limit = Math.floor(4294967296 / max) * max;
  do crypto.getRandomValues(a); while (a[0] >= limit);
  return a[0] % max;
}
const SETS = { upper: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', lower: 'abcdefghijklmnopqrstuvwxyz', numbers: '0123456789', symbols: '!@#$%^&*()_+-=[]{};:,.?' };
function generate() {
  const length = Number($('length').value);
  $('lv').textContent = length;
  const sets = Object.keys(SETS).filter(k => $(k).checked).map(k => $('similar').checked ? SETS[k].replace(/[0O1lI|]/g, '') : SETS[k]);
  msg('status');
  if (!sets.length) { $('out').value = ''; $('meter').value = 0; $('strength').textContent = ''; return msg('status', T.choose, 'err'); }
  const all = sets.join('');
  let p;
  /* Rejection sampling keeps every valid password equally likely */
  do p = Array.from({ length }, () => all[rand(all.length)]).join('');
  while (!sets.every(s => [...p].some(c => s.includes(c))));
  $('out').value = p;
  const bits = Math.round(length * Math.log2(all.length));
  $('meter').value = Math.min(bits, 128);
  $('strength').textContent = `${bits < 50 ? T.weak : bits < 75 ? T.medium : bits < 100 ? T.strong : T.excellent} · ≈${bits} ${T.bits}`;
}
['length', 'upper', 'lower', 'numbers', 'symbols', 'similar'].forEach(id => $(id).oninput = generate);
$('gen').onclick = generate;
$('copy').onclick = async () => {
  if (!$('out').value) return;
  if (await copy($('out').value)) msg('status', T.copied, 'ok');
  else { $('out').select(); msg('status', T.copyFail, 'err'); }
};
generate();
