'use strict';
/* Uzbek Latin <-> Cyrillic. Loanword exceptions (e.g. "sirk" / "цирк") cannot be derived by rule. */
(function (root) {
  const APO = "['’‘ʻʼ`´]";
  const isUpper = c => c !== c.toLowerCase() && c === c.toUpperCase();
  const isLetter = c => !!c && c.toLowerCase() !== c.toUpperCase();
  const L2C = { a: 'а', b: 'б', d: 'д', e: 'е', f: 'ф', g: 'г', h: 'ҳ', i: 'и', j: 'ж', k: 'к', l: 'л', m: 'м', n: 'н', o: 'о', p: 'п', q: 'қ', r: 'р', s: 'с', t: 'т', u: 'у', v: 'в', x: 'х', y: 'й', z: 'з', c: 'с', w: 'в' };
  const C2L = { а: 'a', б: 'b', в: 'v', г: 'g', д: 'd', ё: 'yo', ж: 'j', з: 'z', и: 'i', й: 'y', к: 'k', л: 'l', м: 'm', н: 'n', о: 'o', п: 'p', р: 'r', с: 's', т: 't', у: 'u', ф: 'f', х: 'x', ч: 'ch', ш: 'sh', ъ: 'ʼ', ь: '', э: 'e', ю: 'yu', я: 'ya', ў: 'oʻ', қ: 'q', ғ: 'gʻ', ҳ: 'h', щ: 'sh', ы: 'i' };
  const PAIRS = [['o' + APO, 'ў'], ['g' + APO, 'ғ'], ['sh', 'ш'], ['ch', 'ч'], ['yo' + APO, 'йў'], ['yo', 'ё'], ['yu', 'ю'], ['ya', 'я'], ['ye', 'е']].map(([p, r]) => [new RegExp('^' + p, 'i'), r]);

  /* Loanwords the letter rules cannot derive */
  const WORDS = [['поэзд', 'поезд'], ['сентабр(?![а-яё])', 'сентябрь'], ['октабр(?![а-яё])', 'октябрь'], ['сентабр', 'сентябр'], ['октабр', 'октябр'], ['сентябр(?![а-яё])', 'сентябрь'], ['октябр(?![а-яё])', 'октябрь'], ['раён', 'район'], ['маёр', 'майор'], ['сезд', 'съезд'], ['обект', 'объект'], ['субект', 'субъект'], ['тсия', 'ция'], ['компютер', 'компьютер'], ['булён', 'бульон'], ['баталён', 'батальон']];
  const caps = (from, to) => from === from.toUpperCase() ? to.toUpperCase() : isUpper(from[0]) ? to[0].toUpperCase() + to.slice(1) : to;
  /* Leave links and e-mail addresses exactly as they are */
  const protect = (text, convert) => text.normalize('NFC').split(/((?:https?:\/\/|www\.)\S+|[^\s@]+@[^\s@]+\.[a-z]{2,})/i).map((p, i) => i % 2 ? p : convert(p)).join('');
  const isApo = c => !!c && new RegExp(APO).test(c);

  function cyr(text) {
    let out = '', i = 0, quoted = false;
    while (i < text.length) {
      const first = text[i], prev = text[i - 1], next = text[i + 1];
      if ("'‘’".includes(first)) {
        if (!isLetter(prev) && isLetter(next)) { quoted = true; out += first; i++; continue; }
        if (quoted && !isLetter(next)) { quoted = false; out += first; i++; continue; }
      }
      const rest = text.slice(i);
      const startOfWord = !isLetter(prev) && !(isApo(prev) && isLetter(text[i - 2]));
      let found = null, len = 1;
      for (const [re, r] of PAIRS) {
        const m = rest.match(re);
        if (!m) continue;
        /* an apostrophe that closes an open quote is not part of oʻ / gʻ */
        const last = m[0].slice(-1);
        if (quoted && "'’".includes(last) && !isLetter(rest[m[0].length])) continue;
        found = r; len = m[0].length; break;
      }
      if (!found) {
        const low = first.toLowerCase();
        if (low === 'e') found = startOfWord || /[aeiou]/i.test(prev || '') ? 'э' : 'е';
        else if (isApo(first) && isLetter(prev) && isLetter(next)) found = 'ъ';
        else found = L2C[low] || first;
      }
      if (isUpper(first)) {
        const around = isLetter(text[i + len]) ? text[i + len] : (prev || '');
        const second = text[i + 1];
        const all = found.length === 1 || (len > 1 && isUpper(second) && (!isLetter(around) || isUpper(around)));
        found = all ? found.toUpperCase() : found[0].toUpperCase() + found.slice(1);
      }
      out += found;
      i += len;
    }
    return WORDS.reduce((s, [from, to]) => s.replace(new RegExp(from, 'gi'), m => caps(m, to)), out);
  }
  function lat(text) {
    text = text.replace(/сентябрь?|октябрь?/gi, m => caps(m, m[0].toLowerCase() === 'с' ? 'сентабр' : 'октабр'))
      .replace(/ь(?=о)/gi, m => m === 'Ь' ? 'Й' : 'й')
      .replace(/([ўЎ])[ъЪ]/g, '$1')
      .replace(/([сС])(?=[ҳҲ])/g, '$1ʼ');
    let out = '';
    for (let i = 0; i < text.length; i++) {
      const c = text[i], low = c.toLowerCase(), prev = (text[i - 1] || '').toLowerCase();
      const vowelBefore = !isLetter(prev) || 'аеёиоуўэюяъь'.includes(prev);
      let r = low === 'е' ? (vowelBefore ? 'ye' : 'e') : low === 'ц' ? (isLetter(prev) && 'аеёиоуўэюя'.includes(prev) ? 'ts' : 's') : C2L[low];
      if (r === undefined) { out += c; continue; }
      if (isUpper(c) && r) {
        const next = text[i + 1], around = isLetter(next) ? next : text[i - 1];
        r = isLetter(around) && isUpper(around) ? r.toUpperCase() : r[0].toUpperCase() + r.slice(1);
      }
      out += r;
    }
    return out;
  }
  const toCyrillic = t => protect(t, cyr), toLatin = t => protect(t, lat);
  root.translit = { toCyrillic, toLatin };
})(typeof window === 'undefined' ? globalThis : window);

if (typeof document !== 'undefined') {
  const run = () => {
    const t = $('src').value, mode = $('dir').value;
    const cyr = (t.match(/[\u0400-\u04FF]/g) || []).length, lat = (t.match(/[a-z]/gi) || []).length;
    $('dst').value = (mode === 'auto' ? cyr > lat : mode === 'lat') ? translit.toLatin(t) : translit.toCyrillic(t);
    msg('status');
  };
  $('src').oninput = $('dir').onchange = run;
  $('copy').onclick = async () => { if ($('dst').value) msg('status', await copy($('dst').value) ? T.copied : T.copyFail, 'ok'); };
  $('swap').onclick = () => { $('src').value = $('dst').value; $('dir').value = 'auto'; run(); };
  $('save').onclick = () => download(new Blob([$('dst').value], { type: 'text/plain;charset=utf-8' }), 'matn.txt');
}
