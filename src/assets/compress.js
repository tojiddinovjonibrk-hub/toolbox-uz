'use strict';
$('quality').oninput = () => $('qv').textContent = $('quality').value + '%';
imageTool(async (files, out) => {
  const q = $('quality').value / 100, max = Number($('max').value) || 0, choice = $('format').value;
  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    out.progress(i);
    try {
      const type = choice || (f.type === 'image/jpeg' ? 'image/jpeg' : 'image/webp');
      const r = await render(f, type, q, max);
      /* Never hand back a heavier file unless the person asked for a change of format or size */
      const keep = r.blob.size >= f.size && !r.resized && (!choice || choice === f.type);
      const blob = keep ? f : r.blob;
      const ext = keep ? f.name.split('.').pop() : EXT[type];
      const saved = Math.round((1 - blob.size / f.size) * 100);
      const note = keep ? `${size(f.size)} · ${T.optimal}` : `${size(f.size)} → ${size(blob.size)} (${saved > 0 ? '−' + saved : '+' + -saved}%) · ${r.width}×${r.height}`;
      out.add(f.name.replace(/\.[^.]+$/, '') + '-min.' + ext, blob, note);
    } catch (e) { out.error(f, e); }
  }
});
