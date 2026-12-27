'use strict';
/* Shared image processing for the converter and the compressor. Everything stays on the device. */
const MAX_BYTES = 30 * 1048576, MAX_FILES = 30, MAX_PIXELS = 50e6;
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'application/pdf': 'pdf' };

function loadImage(file) {
  return new Promise((ok, fail) => {
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = () => { URL.revokeObjectURL(url); ok(img); };
    img.onerror = () => { URL.revokeObjectURL(url); fail(new Error(T.badFile)); };
    img.src = url;
  });
}
async function render(file, type, quality, maxSide) {
  const img = await loadImage(file);
  if (img.naturalWidth * img.naturalHeight > MAX_PIXELS) throw new Error(T.tooBig);
  const k = maxSide ? Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight)) : 1;
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(img.naturalWidth * k));
  c.height = Math.max(1, Math.round(img.naturalHeight * k));
  const x = c.getContext('2d');
  if (type === 'image/jpeg') { x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); }
  x.imageSmoothingQuality = 'high';
  x.drawImage(img, 0, 0, c.width, c.height);
  const blob = await new Promise(r => c.toBlob(r, type, quality));
  if (!blob || blob.type !== type) throw new Error(T.unsupported);
  return { blob, width: c.width, height: c.height, resized: k < 1 };
}
/* Minimal PDF writer: one A4 page per JPEG, no external library */
async function makePdf(pages) {
  const enc = new TextEncoder(), parts = [], offsets = [];
  let length = 0;
  const push = d => { const b = typeof d === 'string' ? enc.encode(d) : d; parts.push(b); length += b.length; };
  const obj = (n, body, stream) => {
    offsets[n] = length; push(`${n} 0 obj\n${body}\n`);
    if (stream) { push('stream\n'); push(stream); push('\nendstream\n'); }
    push('endobj\n');
  };
  push('%PDF-1.4\n');
  obj(1, '<< /Type /Catalog /Pages 2 0 R >>');
  obj(2, `<< /Type /Pages /Count ${pages.length} /Kids [${pages.map((_, i) => `${3 + i * 3} 0 R`).join(' ')}] >>`);
  for (let i = 0; i < pages.length; i++) {
    const p = pages[i], n = 3 + i * 3, land = p.width > p.height;
    const W = land ? 841.89 : 595.28, H = land ? 595.28 : 841.89;
    const k = Math.min(W / p.width, H / p.height), w = p.width * k, h = p.height * k;
    const cmd = `q ${w.toFixed(2)} 0 0 ${h.toFixed(2)} ${((W - w) / 2).toFixed(2)} ${((H - h) / 2).toFixed(2)} cm /I Do Q`;
    const jpg = new Uint8Array(await p.blob.arrayBuffer());
    obj(n, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${H}] /Resources << /XObject << /I ${n + 2} 0 R >> >> /Contents ${n + 1} 0 R >>`);
    obj(n + 1, `<< /Length ${cmd.length} >>`, cmd);
    obj(n + 2, `<< /Type /XObject /Subtype /Image /Width ${p.width} /Height ${p.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length} >>`, jpg);
  }
  const xref = length, count = 3 + pages.length * 3;
  push(`xref\n0 ${count}\n0000000000 65535 f \n`);
  for (let i = 1; i < count; i++) push(String(offsets[i]).padStart(10, '0') + ' 00000 n \n');
  push(`trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`);
  return new Blob(parts, { type: 'application/pdf' });
}
/* Minimal ZIP writer (store only: images are already compressed) */
const CRC = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
async function makeZip(files) {
  const enc = new TextEncoder(), parts = [], central = [];
  let offset = 0;
  const head = (bytes, fields) => { const v = new DataView(new ArrayBuffer(bytes)); let p = 0; fields.forEach(([n, val]) => { n === 2 ? v.setUint16(p, val, true) : v.setUint32(p, val, true); p += n; }); return new Uint8Array(v.buffer); };
  for (const f of files) {
    const name = enc.encode(f.name), data = new Uint8Array(await f.blob.arrayBuffer());
    let crc = 0xffffffff; for (const b of data) crc = CRC[(crc ^ b) & 255] ^ (crc >>> 8); crc = (crc ^ 0xffffffff) >>> 0;
    const meta = [[2, 20], [2, 0x800], [2, 0], [2, 0], [2, 33], [4, crc], [4, data.length], [4, data.length], [2, name.length], [2, 0]];
    parts.push(head(30, [[4, 0x04034b50], ...meta]), name, data);
    central.push(head(46, [[4, 0x02014b50], [2, 20], ...meta, [2, 0], [2, 0], [2, 0], [4, 0], [4, offset]]), name);
    offset += 30 + name.length + data.length;
  }
  const len = central.reduce((s, p) => s + p.length, 0);
  return new Blob([...parts, ...central, head(22, [[4, 0x06054b50], [2, 0], [2, 0], [2, files.length], [2, files.length], [4, len], [4, offset], [2, 0]])], { type: 'application/zip' });
}

/* File list + run button, shared by both pages */
function imageTool(process) {
  let files = [], output = [], busy = false;
  const list = $('list');
  const redraw = () => {
    list.replaceChildren(...files.map((f, i) => {
      const row = document.createElement('div'); row.className = 'item';
      const info = document.createElement('div'); info.className = 'grow';
      const b = document.createElement('b'); b.textContent = f.name;
      const s = document.createElement('small'); s.textContent = size(f.size);
      const x = document.createElement('button'); x.className = 'icon'; x.textContent = '✕'; x.setAttribute('aria-label', T.remove);
      x.onclick = () => { if (!busy) { files.splice(i, 1); reset(); (list.querySelectorAll('button')[Math.min(i, files.length - 1)] || $('drop')).focus(); } };
      info.append(b, s); row.append(info, x); return row;
    }));
    $('run').disabled = !files.length || busy;
  };
  const reset = () => { output = []; $('results').replaceChildren(); $('all').hidden = true; msg('status'); redraw(); };
  dropzone(added => {
    if (busy) return;
    const good = added.filter(f => /^image\/(jpeg|png|webp|gif|bmp)$/.test(f.type) && f.size <= MAX_BYTES);
    const key = f => `${f.name}|${f.size}|${f.lastModified}`, have = new Set(files.map(key));
    const fresh = good.filter(f => !have.has(key(f)) && have.add(key(f)));
    const over = Math.max(0, files.length + fresh.length - MAX_FILES);
    files = files.concat(fresh).slice(0, MAX_FILES);
    reset();
    const notes = [good.length < added.length && T.skipped, over && `${T.limit} ${over}`].filter(Boolean);
    if (notes.length) msg('status', notes.join(' '), 'err');
  });
  $('run').onclick = async () => {
    busy = true; reset();
    let errors = 0;
    try {
      const used = new Set();
      const unique = name => { let n = name, i = 2; while (used.has(n)) n = name.replace(/(\.[^.]+)$/, `-${i++}$1`); used.add(n); return n; };
      await process(files, {
        progress: i => msg('status', `${T.working} ${i + 1}/${files.length}`),
        error: (f, e) => { errors++; addRow(f.name, e.message); },
        add(name, blob, note) {
          name = unique(name); output.push({ name, blob }); addRow(name, note, blob);
        }
      });
      msg('status', output.length ? T.done : T.failed, errors ? 'err' : 'ok');
    } catch (e) { msg('status', e.message, 'err'); }
    busy = false; $('all').hidden = output.length < 2; redraw();
  };
  function addRow(name, note, blob) {
    const row = document.createElement('div'); row.className = 'item';
    if (blob && blob.type.startsWith('image/')) { const im = document.createElement('img'); im.src = URL.createObjectURL(blob); im.alt = ''; im.onload = () => URL.revokeObjectURL(im.src); row.append(im); }
    const info = document.createElement('div'); info.className = 'grow';
    const b = document.createElement('b'); b.textContent = name;
    const s = document.createElement('small'); s.textContent = note;
    info.append(b, s); row.append(info);
    if (blob) { const d = document.createElement('button'); d.className = 'btn ghost'; d.textContent = T.download; d.onclick = () => download(blob, name); row.append(d); }
    $('results').append(row);
  }
  $('all').onclick = async () => download(await makeZip(output), 'protools.zip');
  document.querySelectorAll('#quality, #format, #max, #merge').forEach(el => el.addEventListener('change', () => { if (!busy) reset(); }));
  redraw();
}
