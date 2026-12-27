'use strict';
qrcode.stringToBytes = s => [...new TextEncoder().encode(s)]; /* Cyrillic, Uzbek and emoji */
let logo = null, matrix = null;
const v = id => $(id).value.trim();
const wifiEsc = s => s.replace(/([\\;,:"])/g, '\\$1');
const cardEsc = s => s.replace(/[\\;,]/g, '\\$&').replace(/\n/g, '\\n');

function content() {
  switch ($('type').value) {
    case 'text': return v('text');
    case 'wifi': {
      const sec = $('sec').value, pass = $('wpass').value;
      if (!v('ssid') || (sec !== 'nopass' && !pass)) return '';
      return `WIFI:T:${sec};S:${wifiEsc($('ssid').value)};${sec === 'nopass' ? '' : 'P:' + wifiEsc(pass) + ';'};`;
    }
    case 'vcard': {
      const name = v('vname'), phone = v('vphone'), mail = v('vmail'), org = v('vorg');
      if (!name && !phone) return '';
      return ['BEGIN:VCARD', 'VERSION:3.0', `N:${cardEsc(name)};;;;`, `FN:${cardEsc(name || phone)}`, phone && 'TEL:' + phone, mail && 'EMAIL:' + mail, org && 'ORG:' + cardEsc(org), 'END:VCARD'].filter(Boolean).join('\r\n');
    }
    case 'phone': { const n = v('phone'); return /^\+?[\d\s().-]+$/.test(n) && n.replace(/\D/g, '').length >= 3 ? 'tel:' + n.replace(/[^\d+]/g, '') : ''; }
    case 'telegram': {
      const u = v('tg').replace(/^(https?:\/\/)?(www\.)?(t\.me|telegram\.me)\//i, '').replace(/^@/, '').replace(/\/$/, '');
      return /^(\+[\w-]{8,}|[a-z]\w{3,31}(\/\d+)?)$/i.test(u) ? 'https://t.me/' + u : '';
    }
    case 'email': return /^[^\s@?&#]+@[^\s@?&#]+\.[^\s@?&#]+$/.test(v('mail')) ? `mailto:${v('mail')}${v('subject') ? '?subject=' + encodeURIComponent(v('subject')) : ''}` : '';
  }
  return '';
}
const lum = hex => { const [r, g, b] = [1, 3, 5].map(i => { const c = parseInt(hex.substr(i, 2), 16) / 255; return c <= .03928 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };

function canvas(px) {
  const n = matrix.getModuleCount(), quiet = 4, cell = Math.max(1, Math.floor(px / (n + quiet * 2)));
  const c = document.createElement('canvas'); c.width = c.height = Math.max(px, cell * (n + quiet * 2));
  const x = c.getContext('2d'), off = Math.floor((c.width - cell * n) / 2);
  x.fillStyle = $('bg').value; x.fillRect(0, 0, c.width, c.width);
  x.fillStyle = $('fg').value;
  for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (matrix.isDark(r, k)) x.fillRect(off + k * cell, off + r * cell, cell, cell);
  if (logo) {
    const s = c.width * .2, p = (c.width - s) / 2, k = Math.min(s / logo.width, s / logo.height);
    x.fillStyle = $('bg').value; x.fillRect(p - cell, p - cell, s + cell * 2, s + cell * 2);
    x.drawImage(logo, (c.width - logo.width * k) / 2, (c.width - logo.height * k) / 2, logo.width * k, logo.height * k);
  }
  return c;
}
function svg() {
  const n = matrix.getModuleCount(), q = 4; let d = '';
  for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (matrix.isDark(r, k)) d += `M${k + q} ${r + q}h1v1h-1z`;
  let img = '';
  if (logo) {
    const s = (n + 8) * .2, p = (n + 8 - s) / 2;
    img = `<rect x="${p - 1}" y="${p - 1}" width="${s + 2}" height="${s + 2}" fill="${$('bg').value}"/><image x="${p}" y="${p}" width="${s}" height="${s}" href="${logo.src}"/>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${n + 8} ${n + 8}" width="1024" height="1024" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="${$('bg').value}"/><path fill="${$('fg').value}" d="${d}"/>${img}</svg>`;
}
function update() {
  const data = content();
  matrix = null; msg('status');
  if (data) try {
    const q = qrcode(0, logo ? 'H' : 'M'); q.addData(data, 'Byte'); q.make(); matrix = q;
  } catch (e) { msg('status', T.long, 'err'); }
  $('png').disabled = $('svg').disabled = !matrix;
  if (!matrix) {
    $('preview').textContent = data ? T.long : T.empty;
    const main = { phone: 'phone', telegram: 'tg', email: 'mail' }[$('type').value];
    if (!data && main && v(main)) msg('status', T.invalid, 'err');
    return;
  }
  $('preview').replaceChildren(canvas(600));
  $('preview').firstChild.setAttribute('role', 'img');
  $('preview').firstChild.setAttribute('aria-label', 'QR');
  const a = lum($('fg').value), b = lum($('bg').value);
  if (a > b || (b + .05) / (a + .05) < 4) msg('status', T.contrast, 'err');
}
$('type').onchange = () => { document.querySelectorAll('[data-type]').forEach(el => el.hidden = el.dataset.type !== $('type').value); update(); };
$('form').oninput = e => { if (e.target.id !== 'logo') update(); };
$('form').onsubmit = e => e.preventDefault();
$('logo').onchange = () => {
  const f = $('logo').files[0];
  if (!f) { logo = null; return update(); }
  const r = new FileReader();
  r.onload = () => { const i = new Image(); i.onload = () => { logo = i; update(); }; i.onerror = () => { logo = null; $('logo').value = ''; update(); msg('status', T.badLogo, 'err'); }; i.src = r.result; };
  r.readAsDataURL(f);
};
$('png').onclick = () => canvas(Number($('size').value)).toBlob(b => download(b, 'protools-qr.png'));
$('svg').onclick = () => download(new Blob([svg()], { type: 'image/svg+xml' }), 'protools-qr.svg');
$('type').onchange();
