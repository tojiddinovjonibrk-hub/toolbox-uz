'use strict';
const $ = id => document.getElementById(id);
const T = window.T || {};
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
};

$('theme').onclick = () => {
  const d = document.documentElement;
  d.dataset.theme = d.dataset.theme === 'dark' ? 'light' : 'dark';
  store.set('pt-theme', d.dataset.theme);
};
$('menu').onclick = () => $('menu').setAttribute('aria-expanded', document.querySelector('.nav').classList.toggle('open'));

addEventListener('keydown', e => {
  const nav = document.querySelector('.nav');
  if (e.key === 'Escape' && nav.classList.contains('open')) { nav.classList.remove('open'); $('menu').setAttribute('aria-expanded', 'false'); $('menu').focus(); }
});
document.querySelectorAll('.langs a').forEach(a => a.addEventListener('click', () => store.set('pt-lang', a.lang)));
function msg(id, text, type) { const el = $(id); el.textContent = text || ''; el.className = 'msg ' + (type || ''); }
function size(b) { return b < 1024 ? b + ' B' : b < 1048576 ? (b / 1024).toFixed(1) + ' KB' : (b / 1048576).toFixed(2) + ' MB'; }
function download(blob, name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
async function copy(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (e) { return false; }
}
/* File picker: click, drag and drop, paste */
function dropzone(onFiles) {
  const zone = $('drop'), input = $('file');
  input.onchange = () => { onFiles([...input.files]); input.value = ''; };
  zone.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } };
  ['dragenter', 'dragover'].forEach(n => zone.addEventListener(n, e => { e.preventDefault(); zone.classList.add('over'); }));
  ['dragleave', 'drop'].forEach(n => zone.addEventListener(n, e => { e.preventDefault(); zone.classList.remove('over'); }));
  zone.addEventListener('drop', e => onFiles([...e.dataTransfer.files]));
  addEventListener('paste', e => { const f = [...e.clipboardData.files]; if (f.length) onFiles(f); });
  ['dragover', 'drop'].forEach(n => addEventListener(n, e => e.preventDefault()));
}
if ('serviceWorker' in navigator) navigator.serviceWorker.register(window.ROOT + 'sw.js').catch(() => {});
