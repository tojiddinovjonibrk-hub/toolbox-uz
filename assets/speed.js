'use strict';
/* Parallel streams over a fixed time window, measured against Cloudflare's test servers */
const BASE = 'https://speed.cloudflare.com', STREAMS = 4, SECONDS = 8, WARMUP = 1.5;
let stop = null;
const show = v => v >= 100 ? v.toFixed(0) : v.toFixed(1);

async function latency(signal) {
  const t = [];
  for (let i = 0; i < 9; i++) {
    const s = performance.now();
    const r = await fetch(`${BASE}/__down?bytes=0&r=${Math.random()}`, { cache: 'no-store', signal });
    if (!r.ok) throw new Error('ping');
    await r.arrayBuffer();
    if (i) t.push(performance.now() - s); /* the first request pays for the handshake */
  }
  const jitter = t.slice(1).reduce((a, v, i) => a + Math.abs(v - t[i]), 0) / (t.length - 1);
  const sorted = [...t].sort((a, b) => a - b);
  return { ping: (sorted[3] + sorted[4]) / 2, jitter };
}
/* worker(count, signal) moves data and reports bytes through count() */
async function throughput(worker, signal) {
  const ctl = new AbortController(), abort = () => ctl.abort();
  signal.addEventListener('abort', abort);
  let bytes = 0, base = 0, baseAt = 0, lastAt = 0, failure = null;
  const start = performance.now();
  /* measured up to the last byte counted, so unfinished requests do not drag the figure down */
  const speed = () => !bytes ? 0 : baseAt && lastAt > baseAt && bytes > base ? (bytes - base) * 8 / (lastAt - baseAt) / 1000 : bytes * 8 / (lastAt - start) / 1000;
  const timer = setInterval(() => {
    const el = (performance.now() - start) / 1000;
    if (!baseAt && el >= WARMUP) { base = bytes; baseAt = performance.now(); }
    if (bytes) $('big').textContent = show(speed());
    $('progress').value = el / SECONDS;
  }, 200);
  const end = setTimeout(abort, SECONDS * 1000);
  await Promise.all(Array.from({ length: STREAMS }, async () => {
    try { while (!ctl.signal.aborted) await worker(n => { bytes += n; lastAt = performance.now(); }, ctl.signal); }
    catch (e) { if (!ctl.signal.aborted) failure = e; }
  }));
  const result = speed();
  clearInterval(timer); clearTimeout(end); signal.removeEventListener('abort', abort);
  if (signal.aborted) throw new Error('stopped');
  if (!result) throw failure || new Error('no data');
  return result;
}
const down = async (count, signal) => {
  const r = await fetch(`${BASE}/__down?bytes=10000000&r=${Math.random()}`, { cache: 'no-store', signal });
  if (!r.ok) throw new Error('down');
  const reader = r.body.getReader();
  for (;;) { const { done, value } = await reader.read(); if (done) break; count(value.length); }
};
const payload = new Uint8Array(4194304);
for (let i = 0; i < payload.length; i += 65536) crypto.getRandomValues(payload.subarray(i, i + 65536));
/* Request size grows on fast links and stays small on slow ones */
let chunk = 65536;
const up = async (count, signal) => {
  const n = chunk, started = performance.now();
  const r = await fetch(`${BASE}/__up?r=${Math.random()}`, { method: 'POST', body: payload.subarray(0, n), cache: 'no-store', signal });
  if (!r.ok) throw new Error('up');
  await r.arrayBuffer(); count(n);
  if (performance.now() - started < 700) chunk = Math.min(payload.length, n * 2);
};
function history() {
  let h = [];
  try { h = JSON.parse(store.get('pt-speed')) || []; } catch (e) {}
  return Array.isArray(h) ? h : [];
}
function drawHistory() {
  const h = history();
  $('historyBox').hidden = !h.length;
  $('history').replaceChildren(...h.map(x => {
    const row = document.createElement('div'); row.className = 'item';
    row.textContent = `${new Date(x.at).toLocaleString(document.documentElement.lang)} · ↓ ${show(x.d)} · ↑ ${show(x.u)} Mbps · ${Math.round(x.p)} ms`;
    return row;
  }));
}
$('start').onclick = async () => {
  if (stop) return stop.abort();
  stop = new AbortController();
  chunk = 65536;
  $('start').textContent = T.stop;
  ['ping', 'jitter', 'down', 'up', 'big'].forEach(id => $(id).textContent = '—');
  try {
    msg('status', T.ping);
    const l = await latency(stop.signal);
    $('ping').textContent = l.ping.toFixed(0); $('jitter').textContent = l.jitter.toFixed(1);
    msg('status', T.down);
    const d = await throughput(down, stop.signal);
    $('down').textContent = show(d);
    msg('status', T.up);
    const u = await throughput(up, stop.signal);
    $('up').textContent = show(u); $('big').textContent = show(d);
    msg('status', T.done, 'ok');
    store.set('pt-speed', JSON.stringify([{ at: Date.now(), d, u, p: l.ping }, ...history()].slice(0, 5)));
    drawHistory();
  } catch (e) {
    msg('status', stop.signal.aborted ? T.stopped : T.failed, stop.signal.aborted ? '' : 'err');
  }
  stop = null; $('progress').value = 0; $('start').textContent = T.start;
};
$('clear').onclick = () => { store.set('pt-speed', '[]'); drawHistory(); };
drawHistory();
