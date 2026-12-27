'use strict';
const sync = () => {
  const f = $('format').value;
  $('qualityBox').hidden = f === 'image/png';
  $('mergeBox').hidden = f !== 'application/pdf';
  $('qv').textContent = $('quality').value + '%';
};
$('format').onchange = $('quality').oninput = sync;
sync();
imageTool(async (files, out) => {
  const type = $('format').value, q = $('quality').value / 100, pdf = type === 'application/pdf';
  const merge = pdf && $('merge').checked, pages = [];
  for (let i = 0; i < files.length; i++) {
    const f = files[i], base = f.name.replace(/\.[^.]+$/, '') || 'image';
    out.progress(i);
    try {
      const r = await render(f, pdf ? 'image/jpeg' : type, q);
      if (merge) { pages.push(r); continue; }
      const blob = pdf ? await makePdf([r]) : r.blob;
      out.add(`${base}.${EXT[type]}`, blob, `${size(f.size)} → ${size(blob.size)}`);
    } catch (e) { out.error(f, e); }
  }
  if (merge && pages.length) { const blob = await makePdf(pages); out.add('protools.pdf', blob, `${T.pages}: ${pages.length} · ${size(blob.size)}`); }
});
