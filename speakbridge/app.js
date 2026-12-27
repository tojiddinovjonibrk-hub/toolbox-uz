'use strict';
const $ = id => document.getElementById(id);
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('tj-' + k)) ?? d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('tj-' + k, JSON.stringify(v)); } catch (e) {} }
};
const device = (navigator.language || 'en').split('-')[0];
let ui = store.get('ui', UI[device] ? device : 'en'), history_ = store.get('history', []), rec = null, job = 0, last = 'A';
const t = k => UI[ui][k];
const status = k => $('status').textContent = k ? t(k) : '';
const other = s => s === 'A' ? 'B' : 'A';
const lang = s => $('lang' + s).value;

const one = (loc, code) => {
  try {
    if (!Intl.DisplayNames.supportedLocalesOf([loc]).length) return null;
    const n = new Intl.DisplayNames([loc], { type: 'language', fallback: 'none' }).of(code);
    return n ? n[0].toUpperCase() + n.slice(1) : null;
  } catch (e) { return null; }
};
function langName(code) {
  return one(ui, code) || one('en', code) || code;
}
const mine = CODES.includes(navigator.language) ? navigator.language : CODES.includes(device) ? device : 'en';
function paint() {
  document.documentElement.lang = ui;
  $('ui').textContent = ui.toUpperCase();
  for (const s of ['A', 'B']) {
    const el = $('lang' + s), val = el.value || store.get('lang' + s, s === 'A' ? mine : mine === 'en' ? 'es' : 'en');
    el.replaceChildren(...CODES.map(c => new Option(c, c)));
    el.value = val;
  }
  $('text').placeholder = t('type'); $('openBook').innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6c-2-2-5-2-8-1v13c3-1 6-1 8 1 2-2 5-2 8-1V5c-3-1-6-1-8 1zm0 0v13"/></svg>'; $('openBook').setAttribute('aria-label', t('book').slice(3));
  $('openHist').innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7v5l3 2M4 12a8 8 0 1 0 2.5-5.8L4 8M4 4v4h4"/></svg>'; $('openHist').setAttribute('aria-label', t('hist').slice(3));
  $('find').placeholder = t('find'); names();
  $('net').textContent = navigator.onLine ? '' : t('offline');
  status();
}

function names() { for (const s of ['A', 'B']) $('pick' + s).textContent = (one(ui, lang(s)) || one('en', lang(s)) || lang(s)); }
let picking = 'A';
function drawLangs() {
  const q = $('find').value.trim().toLowerCase(), label = c => one(ui, c) || one('en', c);
  const all = CODES.filter(label).filter(c => !q || [c, label(c), one('en', c), one(c, c)].some(n => n && n.toLowerCase().includes(q)));
  const item = c => {
    const own = one(c, c);
    const b = row(label(c), own && own !== label(c) ? own : '', () => {
      store.set('recent', [c, ...store.get('recent', []).filter(x => x !== c)].slice(0, 5));
      $('lang' + picking).value = c; $('lang' + picking).onchange(); $('langs').close();
    });
    if (c === lang(picking)) b.classList.add('sel');
    return b;
  };
  const head = k => Object.assign(document.createElement('h3'), { textContent: t(k) });
  const recent = q ? [] : store.get('recent', []).filter(c => CODES.includes(c));
  $('langList').replaceChildren(...(recent.length ? [head('recent'), ...recent.map(item), head('all')] : []), ...all.map(item));
}
for (const s of ['A', 'B']) $('pick' + s).onclick = () => { stopMic(); picking = s; $('find').value = ''; drawLangs(); $('langs').showModal(); $('find').blur(); $('langs').scrollTop = 0; };
$('find').oninput = drawLangs;
$('langClose').onclick = () => $('langs').close();
/* smaller type for long texts */
for (const id of ['outA', 'outB']) new MutationObserver(() => $(id).classList.toggle('long', $(id).textContent.length > 70)).observe($(id), { childList: true, characterData: true, subtree: true });

/* MyMemory accepts at most 500 bytes per request */
function chunks(text) {
  const enc = new TextEncoder(), out = [];
  let cur = '';
  for (const word of text.split(/(?<=\s)/)) {
    for (const piece of enc.encode(word).length > 450 ? word.match(/[\s\S]{1,100}/g) : [word]) {
      if (cur && enc.encode(cur + piece).length > 450) { out.push(cur); cur = ''; }
      cur += piece;
    }
  }
  if (cur) out.push(cur);
  return out;
}
const norm = s => s.toLowerCase().replace(/['’‘ʻʼ`]/g, '').replace(/[.!?,…;:]+/g, ' ').replace(/\s+/g, ' ').trim();
function offlineHit(text, from, to) {
  const n = norm(text);
  const phrase = BOOK.find(p => p[from] && p[to] && norm(p[from]) === n);
  if (phrase) return phrase[to];
  const old = history_.find(h => h.from === from && h.to === to && norm(h.src) === n);
  return old ? old.dst : null;
}
async function translate(text, from, to) {
  if (from === to) return text;
  const known = offlineHit(text, from, to);
  if (known) return known;
  if (!navigator.onLine) throw new Error('needNet');
  const parts = [];
  for (const q of chunks(text)) {
    let data;
    try {
      const r = await fetch(`https://api.mymemory.translated.net/get?q=${encodeURIComponent(q)}&langpair=${from}|${to}`, { signal: AbortSignal.timeout(15000) });
      if (r.status === 429) throw new Error('limit');
      data = await r.json();
    } catch (e) { throw new Error(e.message === 'limit' ? 'limit' : 'fail'); }
    const out = data.responseData && data.responseData.translatedText;
    if (data.quotaFinished || data.responseStatus == 429 || /MYMEMORY WARNING/i.test(out)) throw new Error('limit');
    if (data.responseStatus != 200 || !out) throw new Error('fail');
    parts.push(new DOMParser().parseFromString(out, 'text/html').documentElement.textContent);
  }
  return parts.join(' ');
}

function speak(text, code) {
  if (!text || !window.speechSynthesis) return status('noVoice');
  const voices = speechSynthesis.getVoices(), base = code.split('-')[0];
  const norm_ = v => v.lang.replace('_', '-').toLowerCase();
  const voice = voices.find(v => norm_(v) === code.toLowerCase()) || voices.find(v => norm_(v).split('-')[0] === base);
  if (voices.length && !voice) return status('noVoice');
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = voice ? voice.lang : code; if (voice) u.voice = voice;
  speechSynthesis.speak(u);
}
/* side = the person who said it; the translation appears on the other side */
async function handle(text, side) {
  const id = ++job, to = other(side), from = lang(side), target = lang(to);
  last = side;
  $('out' + side).textContent = text; $('out' + to).textContent = '…';
  status('wait');
  try {
    const result = await translate(text, from, target);
    if (id !== job) return;
    $('out' + to).textContent = result;
    history_ = [{ from, to: target, src: text, dst: result }, ...history_.filter(h => !(h.src === text && h.from === from && h.to === target))].slice(0, 500);
    store.set('history', history_);
    if (!rec) { status(); speak(result, target); } /* never talk into an open mic */
  } catch (e) {
    if (id !== job) return;
    $('out' + to).textContent = ''; if (!rec) status(e.message);
  }
}

const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
const SPEECH = { es: 'es-ES', fr: 'fr-FR', de: 'de-DE', it: 'it-IT', pt: 'pt-BR', hi: 'hi-IN', ja: 'ja-JP', ko: 'ko-KR', uz: 'uz-UZ', ru: 'ru-RU', en: 'en-US', tr: 'tr-TR', ar: 'ar-SA', kk: 'kk-KZ', 'zh-CN': 'zh-CN', 'zh-TW': 'zh-TW' };
function listen(side) {
  if (rec) { const same = rec.side === side; rec.stop(); if (same) return; rec.abort(); }
  if (!Rec) { status('noRec'); $('text').focus(); return; }
  if (!navigator.onLine) status('needNet');
  window.speechSynthesis?.cancel();
  const r = rec = new Rec(), btn = $('mic' + side);
  r.side = side; r.lang = SPEECH[lang(side)] || lang(side); r.interimResults = true;
  let said = '', failed = false;
  r.onresult = e => { said = [...e.results].map(x => x[0].transcript).join(''); $('out' + side).textContent = said; };
  r.onerror = e => { failed = true; if (e.error !== 'aborted') status({ 'not-allowed': 'mic', 'service-not-allowed': 'mic', 'no-speech': 'noSpeech', 'language-not-supported': 'langNo', network: 'needNet' }[e.error] || 'fail'); };
  r.onend = () => { btn.classList.remove('on'); if (rec === r) { rec = null; if (said.trim() && !failed) handle(said.trim(), side); else if (!failed) status(); } };
  try { r.start(); btn.classList.add('on'); status('listening'); } catch (e) { rec = null; status('fail'); }
}

function stopMic() {
  if (!rec) return;
  const r = rec; rec = null; r.abort(); $('mic' + r.side).classList.remove('on'); status();
}
function sheet(title, rows) {
  $('sheetTitle').textContent = title;
  $('sheetBody').replaceChildren(...rows);
  if (!$('sheet').open) $('sheet').showModal();
}
function row(main, sub, click) {
  const b = document.createElement('button'); b.type = 'button'; b.className = 'row'; b.textContent = main;
  if (sub) { const s = document.createElement('small'); s.textContent = sub; b.append(s); }
  b.onclick = click; return b;
}
function show(src, dst, code) {
  stopMic(); job++; $('sheet').close(); $('outA').textContent = src; $('outB').textContent = dst; status(); speak(dst, code);
}
$('openBook').onclick = () => {
  /* the phrasebook has four languages; anything else falls back to Uzbek -> English */
  const from = BOOK[0][lang('A')] ? lang('A') : 'en', to = BOOK[0][lang('B')] && lang('B') !== from ? lang('B') : from === 'en' ? 'ru' : 'en';
  sheet(`${t('book')}: ${langName(from)} → ${langName(to)}`, BOOK.map(p => row(p[from], p[to], () => { $('langA').value = from; $('langB').value = to; show(p[from], p[to], to); })));
};
$('openHist').onclick = () => {
  const rows = history_.map(h => row(h.src, h.dst, () => { $('langA').value = h.from; $('langB').value = h.to; show(h.src, h.dst, h.to); }));
  if (rows.length) rows.push(row(t('clear'), '', () => { history_ = []; store.set('history', []); $('openHist').onclick(); }));
  sheet(t('hist'), rows.length ? rows : [row(t('empty'), '', () => $('sheet').close())]);
};
$('close').onclick = () => $('sheet').close();
$('micA').onclick = () => listen('A');
$('micB').onclick = () => listen('B');
$('form').onsubmit = e => { e.preventDefault(); const v = $('text').value.trim(); if (v) { handle(v, 'A'); $('text').value = ''; } };
for (const s of ['A', 'B']) $('lang' + s).onchange = () => { stopMic(); job++; store.set('lang' + s, lang(s)); names(); $('outA').textContent = $('outB').textContent = ''; status(); };
$('swap').onclick = () => { const a = lang('A'); $('langA').value = lang('B'); $('langB').value = a; $('langA').onchange(); $('langB').onchange(); };
$('flip').onclick = () => $('sideB').classList.toggle('flipped');
$('ui').onclick = () => { const all = Object.keys(UI); ui = all[(all.indexOf(ui) + 1) % all.length]; store.set('ui', ui); paint(); };
document.querySelectorAll('[data-say]').forEach(b => b.onclick = () => speak($('out' + b.dataset.say).textContent, lang(b.dataset.say)));
document.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { try { await navigator.clipboard.writeText($('out' + b.dataset.copy).textContent); status('copied'); } catch (e) { status('fail'); } });
addEventListener('online', paint); addEventListener('offline', paint);
window.speechSynthesis?.getVoices();
paint();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
