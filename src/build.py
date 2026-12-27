#!/usr/bin/env python3
"""Builds the static site in RU (root), UZ (/uz/) and EN (/en/).  Run:  python3 src/build.py"""
import hashlib, html, json, pathlib, shutil, datetime

SRC = pathlib.Path(__file__).resolve().parent
OUT = SRC.parent
URL = "https://tojiddinovjonibrk-hub.github.io/toolbox-uz/"
MAIL = "shslsh32@gmail.com"
LANGS = ["ru", "uz", "en"]
e = html.escape

def L(ru, uz, en):
    return {"ru": ru, "uz": uz, "en": en}

# ---------- shared text ----------
UI = {
 "tools": L("Инструменты", "Vositalar", "Tools"),
 "guides": L("Руководства", "Qoʻllanmalar", "Guides"),
 "about": L("О нас", "Biz haqimizda", "About"),
 "contact": L("Контакты", "Aloqa", "Contact"),
 "privacy": L("Конфиденциальность", "Maxfiylik", "Privacy"),
 "terms": L("Условия", "Shartlar", "Terms"),
 "premium": L("Премиум", "Premium", "Premium"),
 "home": L("Главная", "Bosh sahifa", "Home"),
 "how": L("Как пользоваться", "Qanday foydalaniladi", "How to use"),
 "faq": L("Частые вопросы", "Koʻp soʻraladigan savollar", "FAQ"),
 "other": L("Другие инструменты", "Boshqa vositalar", "More tools"),
 "theme": L("Сменить тему", "Mavzuni almashtirish", "Toggle theme"),
 "menu": L("Меню", "Menyu", "Menu"),
 "skip": L("К содержимому", "Asosiy qismga oʻtish", "Skip to content"),
 "tagline": L("Бесплатные онлайн-инструменты.", "Bepul onlayn vositalar.", "Free online tools."),
}

# ---------- tools ----------
def drop(l, hint):
    t = L("Перетащите изображения, нажмите или вставьте (Ctrl+V)", "Rasmlarni shu yerga torting, bosing yoki qoʻying (Ctrl+V)", "Drop images, click, or paste (Ctrl+V)")
    return f'<label class="drop" id="drop" for="file" tabindex="0" role="button">🖼️ {t[l]}<small>{hint[l]}</small></label><input id="file" type="file" accept="image/jpeg,image/png,image/webp,image/gif,image/bmp" multiple hidden>'

LIMITS = L("JPG, PNG, WebP, GIF, BMP · до 30 файлов по 30 МБ", "JPG, PNG, WebP, GIF, BMP · 30 tagacha fayl, har biri 30 MB gacha", "JPG, PNG, WebP, GIF, BMP · up to 30 files, 30 MB each")

def results(l, run):
    return f'<button class="btn full" id="run" type="button" disabled>{run}</button><p class="msg" id="status" role="status"></p><div id="results"></div><div class="actions"><button class="btn" id="all" type="button" hidden>{L("Скачать всё (ZIP)","Hammasini yuklab olish (ZIP)","Download all (ZIP)")[l]}</button></div>'

IMG_T = {"badFile": L("Не удалось прочитать изображение", "Rasmni oʻqib boʻlmadi", "Could not read the image"),
 "tooBig": L("Слишком большое разрешение", "Rasm oʻlchami juda katta", "Resolution is too large"),
 "unsupported": L("Браузер не поддерживает этот формат", "Brauzer bu formatni qoʻllamaydi", "Your browser does not support this format"),
 "remove": L("Убрать", "Olib tashlash", "Remove"), "download": L("Скачать", "Yuklab olish", "Download"),
 "working": L("Обработка", "Ishlanmoqda", "Processing"), "done": L("Готово", "Tayyor", "Done"),
 "failed": L("Не получилось обработать файлы", "Fayllarni ishlab boʻlmadi", "Could not process the files"),
 "limit": L("Не добавлено из-за лимита в 30 файлов:", "30 ta fayl chegarasi sababli qoʻshilmadi:", "Not added because of the 30 file limit:"),
 "skipped": L("Часть файлов пропущена: неподдерживаемый формат или больше 30 МБ.", "Baʼzi fayllar oʻtkazib yuborildi: format mos emas yoki 30 MB dan katta.", "Some files were skipped: unsupported format or over 30 MB.")}

def qr_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    def field(i, label, t="text", extra=""):
        return f'<label for="{i}">{label}</label><input id="{i}" type="{t}" maxlength="200" {extra}>'
    types = [("text", g("Ссылка / текст", "Havola / matn", "Link / text")), ("wifi", "Wi-Fi"), ("vcard", g("Визитка", "Vizitka", "Contact card")),
             ("telegram", "Telegram"), ("phone", g("Телефон", "Telefon", "Phone")), ("email", "Email")]
    opts = "".join(f'<option value="{a}">{b}</option>' for a, b in types)
    name, phone = g("Имя", "Ism", "Name"), g("Телефон", "Telefon", "Phone")
    return f'''<div class="card two"><form id="form">
<label for="type">{g("Тип", "Turi", "Type")}</label><select id="type">{opts}</select>
<div data-type="text"><label for="text">{g("Ссылка или текст", "Havola yoki matn", "Link or text")}</label><textarea id="text" rows="4" maxlength="1500" placeholder="https://example.com"></textarea></div>
<div data-type="wifi" hidden>{field("ssid", g("Название сети", "Tarmoq nomi", "Network name"))}{field("wpass", g("Пароль", "Parol", "Password"), "password")}
<label for="sec">{g("Защита", "Himoya", "Security")}</label><select id="sec"><option value="WPA">WPA / WPA2 / WPA3</option><option value="WEP">WEP</option><option value="nopass">{g("Без пароля", "Parolsiz", "None")}</option></select></div>
<div data-type="vcard" hidden>{field("vname", name)}{field("vphone", phone, "tel")}{field("vmail", "Email", "email")}{field("vorg", g("Компания", "Kompaniya", "Company"))}</div>
<div data-type="telegram" hidden>{field("tg", g("Имя пользователя или канал", "Foydalanuvchi nomi yoki kanal", "Username or channel"), extra='placeholder="@username"')}</div>
<div data-type="phone" hidden>{field("phone", phone, "tel", 'placeholder="+998 90 123 45 67"')}</div>
<div data-type="email" hidden>{field("mail", "Email", "email")}{field("subject", g("Тема", "Mavzu", "Subject"))}</div>
<div class="row"><div><label for="fg">{g("Цвет кода", "Kod rangi", "Code color")}</label><input id="fg" type="color" value="#111133"></div><div><label for="bg">{g("Фон", "Fon", "Background")}</label><input id="bg" type="color" value="#ffffff"></div></div>
<label for="logo">{g("Логотип в центре (необязательно)", "Markazdagi logotip (ixtiyoriy)", "Center logo (optional)")}</label><input id="logo" type="file" accept="image/png,image/jpeg,image/webp">
<label for="size">{g("Размер PNG", "PNG oʻlchami", "PNG size")}</label><select id="size"><option value="512">512 px</option><option value="1024" selected>1024 px</option><option value="2048">{g("2048 px (для печати)", "2048 px (chop etish uchun)", "2048 px (print)")}</option></select>
</form><div class="center"><div id="preview"></div><p class="msg" id="status" role="status"></p>
<div class="actions" style="justify-content:center"><button class="btn" id="png" type="button">PNG</button><button class="btn ghost" id="svg" type="button">SVG</button></div></div></div>'''

def converter_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    return f'''<div class="card">{drop(l, LIMITS)}<div id="list"></div>
<label for="format">{g("Формат результата", "Natija formati", "Output format")}</label><select id="format"><option value="image/jpeg">JPG</option><option value="image/png">PNG</option><option value="image/webp">WebP</option><option value="application/pdf">PDF</option></select>
<div id="qualityBox"><label for="quality">{g("Качество", "Sifat", "Quality")}: <span id="qv"></span></label><input id="quality" type="range" min="10" max="100" value="92"></div>
<div id="mergeBox" hidden><label class="check"><input id="merge" type="checkbox" checked>{g("Объединить всё в один PDF", "Hammasini bitta PDF ga birlashtirish", "Merge everything into one PDF")}</label></div>
{results(l, g("Конвертировать", "Aylantirish", "Convert"))}</div>'''

def compress_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    return f'''<div class="card">{drop(l, LIMITS)}<div id="list"></div>
<label for="quality">{g("Качество", "Sifat", "Quality")}: <span id="qv">80%</span></label><input id="quality" type="range" min="10" max="100" value="80">
<div class="row"><div><label for="max">{g("Максимальная сторона", "Eng katta tomoni", "Longest side")}</label><select id="max"><option value="0">{g("Не менять", "Oʻzgartirilmasin", "Keep original")}</option><option value="2560">2560 px</option><option value="1920" selected>1920 px</option><option value="1280">1280 px</option><option value="800">800 px</option></select></div>
<div><label for="format">{g("Формат", "Format", "Format")}</label><select id="format"><option value="">{g("Авто (рекомендуется)", "Avto (tavsiya etiladi)", "Auto (recommended)")}</option><option value="image/jpeg">JPG</option><option value="image/webp">WebP</option><option value="image/png">PNG</option></select></div></div>
{results(l, g("Сжать", "Siqish", "Compress"))}</div>'''

def password_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    checks = [("upper", "A–Z", True), ("lower", "a–z", True), ("numbers", "0–9", True), ("symbols", "!@#$%", True),
              ("similar", g("Без похожих (0, O, 1, l, I)", "Oʻxshash belgilarsiz (0, O, 1, l, I)", "No look-alikes (0, O, 1, l, I)"), False)]
    boxes = "".join(f'<label class="check"><input type="checkbox" id="{i}"{" checked" if c else ""}>{t}</label>' for i, t, c in checks)
    return f'''<div class="card"><label for="out">{g("Ваш пароль", "Sizning parolingiz", "Your password")}</label><input id="out" class="pass" readonly autocomplete="off" spellcheck="false">
<div class="actions"><button class="btn" id="gen" type="button">{g("Новый пароль", "Yangi parol", "New password")}</button><button class="btn ghost" id="copy" type="button">{g("Копировать", "Nusxalash", "Copy")}</button></div>
<p class="msg" id="status" role="status"></p><meter id="meter" min="0" max="128" low="50" high="75" optimum="128" aria-labelledby="strength"></meter><div id="strength"></div>
<label for="length">{g("Длина", "Uzunligi", "Length")}: <span id="lv">16</span></label><input id="length" type="range" min="8" max="64" value="16">{boxes}</div>'''

def speed_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    stats = "".join(f'<div class="stat"><small>{n}</small><b id="{i}">—</b><small>{u}</small></div>' for i, n, u in [
        ("ping", "Ping", "ms"), ("jitter", "Jitter", "ms"), ("down", g("Загрузка", "Yuklab olish", "Download"), "Mbps"), ("up", g("Отдача", "Yuklash", "Upload"), "Mbps")])
    return f'''<div class="card center">{stats and f'<div class="stats">{stats}</div>'}<div class="big" id="big">—</div><div>Mbps</div>
<progress id="progress" aria-label="{g("Ход проверки", "Sinov jarayoni", "Test progress")}" value="0" max="1" style="width:100%"></progress><p class="msg" id="status" role="status"></p>
<button class="btn full" id="start" type="button">{g("Начать проверку", "Tekshirishni boshlash", "Start test")}</button>
<p class="msg">{g("Тест передаёт данные на серверы Cloudflare и может израсходовать сотни МБ. Учитывайте это на мобильном тарифе.", "Sinov Cloudflare serverlari bilan maʼlumot almashadi va yuzlab MB sarflashi mumkin. Mobil internetda buni hisobga oling.", "The test exchanges data with Cloudflare servers and can use hundreds of MB. Mind your mobile data plan.")}</p></div>
<div id="historyBox" hidden><h2>{g("Прошлые замеры", "Oldingi natijalar", "Previous results")}</h2><div class="card"><div id="history"></div><div class="actions"><button class="btn ghost" id="clear" type="button">{g("Очистить", "Tozalash", "Clear")}</button></div></div></div>'''

def translit_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    return f'''<div class="card"><label for="dir">{g("Направление", "Yoʻnalish", "Direction")}</label><select id="dir"><option value="auto">{g("Определить автоматически", "Avtomatik aniqlash", "Detect automatically")}</option><option value="cyr">{g("Латиница → Кириллица", "Lotin → Kirill", "Latin → Cyrillic")}</option><option value="lat">{g("Кириллица → Латиница", "Kirill → Lotin", "Cyrillic → Latin")}</option></select>
<div class="two"><div><label for="src">{g("Исходный текст", "Asl matn", "Source text")}</label><textarea id="src" rows="10" placeholder="Assalomu alaykum! / Ассалому алайкум!"></textarea></div>
<div><label for="dst">{g("Результат", "Natija", "Result")}</label><textarea id="dst" rows="10" readonly></textarea></div></div>
<div class="actions"><button class="btn" id="copy" type="button">{g("Копировать", "Nusxalash", "Copy")}</button><button class="btn ghost" id="swap" type="button">⇅ {g("Поменять", "Almashtirish", "Swap")}</button><button class="btn ghost" id="save" type="button">.txt</button></div><p class="msg" id="status" role="status"></p></div>'''

CLIP = {"copied": L("Скопировано", "Nusxalandi", "Copied"), "copyFail": L("Выделите и скопируйте вручную", "Matnni belgilab, qoʻlda nusxalang", "Select and copy manually")}

TOOLS = [
 dict(id="qr", icon="📱", scripts=["qrcode.js", "qr.js"], body=qr_body,
  name=L("QR-генератор", "QR-kod yaratish", "QR generator"),
  title=L("Создать QR-код бесплатно: ссылка, Wi-Fi, визитка, Telegram", "Bepul QR-kod yaratish: havola, Wi-Fi, vizitka, Telegram", "Free QR code generator: link, Wi-Fi, contact, Telegram"),
  desc=L("QR-коды с вашими цветами и логотипом, скачивание в PNG и SVG. Данные не покидают устройство.", "Oʻz rang va logotipingiz bilan QR-kod, PNG va SVG formatida. Maʼlumot qurilmadan chiqmaydi.", "QR codes with your colors and logo, PNG and SVG download. Data never leaves your device."),
  T={"invalid": L("Проверьте введённые данные", "Kiritilgan maʼlumotni tekshiring", "Check what you entered"),
     "badLogo": L("Не удалось прочитать логотип", "Logotipni oʻqib boʻlmadi", "Could not read the logo"),
     "empty": L("Заполните поля — код появится здесь", "Maydonlarni toʻldiring — kod shu yerda chiqadi", "Fill in the fields to see the code"),
     "long": L("Слишком много текста для QR-кода", "QR-kod uchun matn juda uzun", "Too much text for a QR code"),
     "contrast": L("Малый контраст или инвертированные цвета: часть камер не прочтёт код.", "Kontrast past yoki ranglar teskari: baʼzi kameralar kodni oʻqimaydi.", "Low contrast or inverted colors: some cameras will not read it.")},
  steps=L(["Выберите тип содержимого.", "Заполните поля — код обновляется сразу.", "Скачайте PNG или SVG и проверьте камерой."], ["Maʼlumot turini tanlang.", "Maydonlarni toʻldiring — kod darhol yangilanadi.", "PNG yoki SVG ni yuklab, kamera bilan tekshiring."], ["Pick a content type.", "Fill in the fields; the code updates instantly.", "Download PNG or SVG and test it with a camera."]),
  faq=[(L("Есть ли у QR-кода срок действия?", "QR-kodning amal qilish muddati bormi?", "Does the QR code expire?"), L("Нет. Данные записаны в самом коде. Но если сайт по ссылке перестанет работать, код откроет нерабочую страницу.", "Yoʻq. Maʼlumot kodning oʻziga yozilgan. Ammo havoladagi sayt ishlamay qolsa, kod ham ishlamaydigan sahifani ochadi.", "No. The data is stored in the code itself. If the linked site goes away, the link stops working.")),
       (L("PNG или SVG?", "PNG yoki SVG?", "PNG or SVG?"), L("Для печати берите SVG: он не теряет чёткость при любом размере.", "Chop etish uchun SVG ni oling: istalgan oʻlchamda aniq qoladi.", "Use SVG for print: it stays sharp at any size."))]),
 dict(id="converter", icon="🔄", scripts=["images.js", "converter.js"], body=converter_body, T=IMG_T | {"pages": L("Страниц", "Sahifalar", "Pages")},
  name=L("Конвертер изображений", "Rasm konvertori", "Image converter"),
  title=L("Конвертер JPG, PNG, WebP и PDF онлайн", "JPG, PNG, WebP va PDF onlayn konvertor", "JPG, PNG, WebP and PDF converter"),
  desc=L("Пакетная конвертация изображений и сборка нескольких фото в один PDF прямо в браузере.", "Rasmlarni toʻplab aylantirish va bir nechta suratni bitta PDF ga yigʻish — brauzerning oʻzida.", "Batch convert images and combine photos into one PDF, right in your browser."),
  steps=L(["Добавьте изображения.", "Выберите формат и качество.", "Нажмите «Конвертировать» и скачайте файлы."], ["Rasmlarni qoʻshing.", "Format va sifatni tanlang.", "«Aylantirish» tugmasini bosing va fayllarni yuklab oling."], ["Add images.", "Choose format and quality.", "Press Convert and download."]),
  faq=[(L("Как сделать PDF из нескольких фото?", "Bir nechta suratdan PDF qanday qilinadi?", "How do I make one PDF from several photos?"), L("Добавьте фото, выберите PDF и оставьте включённым объединение. Страницы идут в порядке списка.", "Suratlarni qoʻshing, PDF ni tanlang va birlashtirishni yoqilgan qoldiring. Sahifalar roʻyxat tartibida boʻladi.", "Add photos, choose PDF and keep merging on. Pages follow the list order.")),
       (L("Что с прозрачностью и анимацией?", "Shaffoflik va animatsiya-chi?", "What about transparency and animation?"), L("В JPG и PDF прозрачные области становятся белыми. Анимированный GIF сохраняется одним кадром.", "JPG va PDF da shaffof joylar oq boʻladi. Animatsiyali GIF bitta kadr boʻlib saqlanadi.", "Transparent areas turn white in JPG and PDF. Animated GIFs become a single frame."))]),
 dict(id="compress", icon="📦", scripts=["images.js", "compress.js"], body=compress_body, T=IMG_T | {"optimal": L("уже оптимален, оставлен оригинал", "allaqachon optimal, asl nusxa qoldirildi", "already optimal, original kept")},
  name=L("Сжатие изображений", "Rasm siqish", "Image compressor"),
  title=L("Сжать фото онлайн без загрузки на сервер", "Rasm hajmini onlayn kichraytirish, serverga yuklamasdan", "Compress images online without uploading"),
  desc=L("Уменьшайте размер JPG, PNG и WebP пачками. Файлы обрабатываются только на вашем устройстве.", "JPG, PNG va WebP hajmini toʻplab kichraytiring. Fayllar faqat sizning qurilmangizda ishlanadi.", "Shrink JPG, PNG and WebP in batches. Files are processed only on your device."),
  steps=L(["Добавьте фото.", "Настройте качество и размер.", "Сожмите и скачайте по одному или архивом."], ["Suratlarni qoʻshing.", "Sifat va oʻlchamni sozlang.", "Siqing va bittalab yoki arxiv qilib yuklab oling."], ["Add photos.", "Adjust quality and size.", "Compress, then download one by one or as a ZIP."]),
  faq=[(L("Почему PNG почти не уменьшается?", "Nega PNG deyarli kichraymaydi?", "Why does PNG barely shrink?"), L("PNG сжимается без потерь, ползунок качества на него не действует. Используйте режим «Авто» или WebP.", "PNG sifat yoʻqotmasdan siqiladi, sifat slayderi unga taʼsir qilmaydi. «Avto» rejimi yoki WebP dan foydalaning.", "PNG is lossless, so the quality slider has no effect. Use Auto or WebP.")),
       (L("Сохраняются ли метаданные (EXIF)?", "EXIF maʼlumotlari saqlanadimi?", "Is EXIF metadata kept?"), L("При пересжатии метаданные, включая геолокацию, удаляются. Если оставлен оригинал, они остаются.", "Qayta siqilganda metamaʼlumotlar, jumladan joylashuv, oʻchiriladi. Asl nusxa qoldirilsa, ular saqlanadi.", "Re-encoding strips metadata, including location. If the original is kept, metadata stays."))]),
 dict(id="translit", icon="🔤", scripts=["translit.js"], body=translit_body, T=CLIP,
  name=L("Латиница ↔ Кириллица", "Lotin ↔ Kirill", "Uzbek Latin ↔ Cyrillic"),
  title=L("Узбекский транслитератор: лотин — кирилл онлайн", "Lotin-kirill va kirill-lotin onlayn oʻgirgich", "Uzbek Latin–Cyrillic converter online"),
  desc=L("Переводите узбекский текст из латиницы в кириллицу и обратно мгновенно.", "Oʻzbekcha matnni lotindan kirillga va aksincha bir zumda oʻgiring.", "Instantly convert Uzbek text between Latin and Cyrillic."),
  steps=L(["Вставьте текст.", "Направление определится само.", "Скопируйте или скачайте результат."], ["Matnni qoʻying.", "Yoʻnalish oʻzi aniqlanadi.", "Natijani nusxalang yoki yuklab oling."], ["Paste your text.", "The direction is detected automatically.", "Copy or download the result."]),
  faq=[(L("Всегда ли результат точен?", "Natija har doim aniqmi?", "Is the result always exact?"), L("Нет. Некоторые заимствованные слова (например, с буквой «ц» или мягким знаком) нельзя восстановить по правилам. Проверяйте важные тексты.", "Yoʻq. Baʼzi oʻzlashma soʻzlarni (masalan, «ц» yoki yumshatish belgisi borlarini) qoida bilan tiklab boʻlmaydi. Muhim matnlarni tekshiring.", "No. Some loanwords (with «ц» or a soft sign) cannot be restored by rule. Proofread important text."))]),
 dict(id="password", icon="🔐", scripts=["password.js"], body=password_body, T=CLIP | {"choose": L("Выберите хотя бы один набор символов", "Kamida bitta belgi turini tanlang", "Select at least one character set"), "weak": L("Слабый", "Zaif", "Weak"), "medium": L("Средний", "Oʻrtacha", "Medium"), "strong": L("Сильный", "Kuchli", "Strong"), "excellent": L("Отличный", "Aʼlo", "Excellent"), "bits": L("бит", "bit", "bits")},
  name=L("Генератор паролей", "Parol yaratish", "Password generator"),
  title=L("Генератор надёжных паролей онлайн", "Kuchli parol yaratish onlayn", "Strong password generator"),
  desc=L("Криптографически случайные пароли. Создаются на устройстве и никуда не отправляются.", "Kriptografik tasodifiy parollar. Qurilmada yaratiladi va hech qayerga yuborilmaydi.", "Cryptographically random passwords, created on your device and never sent anywhere."),
  steps=L(["Выберите длину от 16 символов.", "Отметьте наборы символов.", "Скопируйте и сохраните в менеджере паролей."], ["16 yoki undan uzun parol tanlang.", "Belgi turlarini belgilang.", "Nusxalab, parol menejeriga saqlang."], ["Choose 16 characters or more.", "Select character sets.", "Copy it into a password manager."]),
  faq=[(L("Сайт сохраняет мои пароли?", "Sayt parollarimni saqlaydimi?", "Does the site store my passwords?"), L("Нет. Пароль существует только на открытой странице.", "Yoʻq. Parol faqat ochiq sahifada mavjud.", "No. The password exists only on the open page.")),
       (L("Что ещё защищает аккаунт?", "Hisobni yana nima himoyalaydi?", "What else protects an account?"), L("Разные пароли для разных сайтов и двухэтапная проверка.", "Har bir sayt uchun alohida parol va ikki bosqichli tekshiruv.", "A different password per site and two-step verification."))]),
 dict(id="speed", icon="🚀", scripts=["speed.js"], body=speed_body,
  name=L("Тест скорости", "Internet tezligi", "Speed test"),
  title=L("Тест скорости интернета: загрузка, отдача, пинг", "Internet tezligini tekshirish: yuklab olish, yuklash, ping", "Internet speed test: download, upload, ping"),
  desc=L("Проверьте скорость соединения: пинг, джиттер, загрузка и отдача в несколько потоков.", "Ulanish tezligini tekshiring: ping, jitter, bir necha oqimda yuklab olish va yuklash.", "Check ping, jitter, download and upload using several parallel streams."),
  T={"ping": L("Измеряем пинг…", "Ping oʻlchanmoqda…", "Measuring ping…"), "down": L("Измеряем загрузку…", "Yuklab olish oʻlchanmoqda…", "Measuring download…"), "up": L("Измеряем отдачу…", "Yuklash tezligi oʻlchanmoqda…", "Measuring upload…"),
     "done": L("Проверка завершена", "Tekshiruv tugadi", "Test completed"), "stop": L("Остановить", "Toʻxtatish", "Stop"), "start": L("Начать проверку", "Tekshirishni boshlash", "Start test"),
     "stopped": L("Остановлено", "Toʻxtatildi", "Stopped"), "failed": L("Тест не удался. Проверьте соединение или отключите блокировщик и повторите.", "Sinov amalga oshmadi. Ulanishni tekshiring yoki bloklagichni oʻchirib, qayta urining.", "Test failed. Check the connection or disable your blocker and retry.")},
  steps=L(["Закройте загрузки и видео.", "Нажмите «Начать проверку».", "Сравните несколько замеров."], ["Yuklanishlar va videolarni yoping.", "«Tekshirishni boshlash» tugmasini bosing.", "Bir necha natijani solishtiring."], ["Close downloads and video.", "Press Start test.", "Compare several runs."]),
  faq=[(L("Почему результат отличается от тарифа?", "Nega natija tarifdan farq qiladi?", "Why does it differ from my plan?"), L("Влияют Wi-Fi, устройство, загрузка сети и расстояние до сервера. Для точности подключитесь по кабелю.", "Wi-Fi, qurilma, tarmoq bandligi va servergacha masofa taʼsir qiladi. Aniqlik uchun kabel orqali ulaning.", "Wi-Fi, device, network load and server distance all matter. Use a cable for accuracy."))]),
]

KEYWORDS = {"qr": "qr код kod вайфай wifi визитка", "converter": "конвертер пдф pdf jpg png webp rasm фото", "compress": "сжать siqish фото rasm уменьшить",
 "translit": "транслит латиница кириллица лотин кирилл lotin kirill uzbek oʻzbek узбек", "password": "пароль parol password", "speed": "скорость интернет tezlik ping пинг"}

# ---------- info pages ----------
def prose(sections, l):
    return '<div class="card prose">' + "".join(f"<h3>{h[l]}</h3><p>{p[l]}</p>" for h, p in sections) + "</div>"

def about_body(l):
    return prose([
      (L("Наша цель", "Maqsadimiz", "Our mission"), L("Собрать повседневные цифровые инструменты в одном месте: без установки и регистрации.", "Kundalik raqamli vositalarni bir joyga yigʻish: oʻrnatmasdan va roʻyxatdan oʻtmasdan.", "Put everyday digital tools in one place, with no installation or sign-up.")),
      (L("Приватность по умолчанию", "Maxfiylik ustuvor", "Private by default"), L("Изображения, тексты и пароли обрабатываются в вашем браузере. Исключение — тест скорости, которому нужен обмен данными с сервером.", "Rasmlar, matnlar va parollar brauzeringizda ishlanadi. Faqat tezlik sinovi server bilan maʼlumot almashadi.", "Images, text and passwords are processed in your browser. The speed test is the exception, since it must exchange data with a server.")),
      (L("Работает офлайн", "Internetsiz ishlaydi", "Works offline"), L("После первого визита основные инструменты открываются и без интернета.", "Birinchi tashrifdan keyin asosiy vositalar internetsiz ham ochiladi.", "After the first visit, the main tools open without a connection."))], l)

def privacy_body(l):
    today = "24.12.2026"  # change by hand when the policy text changes
    return f'<p>{L("Обновлено", "Yangilangan", "Updated")[l]}: {today}</p>' + prose([
      (L("Ваши файлы и тексты", "Fayl va matnlaringiz", "Your files and text"), L("Конвертер, сжатие, QR-генератор, транслитератор и генератор паролей работают в браузере. Мы не получаем ваши файлы, тексты и пароли.", "Konvertor, siqish, QR, transliteratsiya va parol vositalari brauzerda ishlaydi. Fayl, matn va parollaringiz bizga yuborilmaydi.", "The converter, compressor, QR, transliteration and password tools run in your browser. We do not receive your files, text or passwords.")),
      (L("Тест скорости", "Tezlik sinovi", "Speed test"), L("Во время теста браузер обменивается случайными данными с speed.cloudflare.com. Cloudflare видит ваш IP-адрес и технические сведения по своей политике.", "Sinov paytida brauzer speed.cloudflare.com bilan tasodifiy maʼlumot almashadi. Cloudflare IP manzilingiz va texnik maʼlumotlarni oʻz siyosatiga koʻra koʻradi.", "During a test your browser exchanges random data with speed.cloudflare.com. Cloudflare sees your IP address and technical details under its own policy.")),
      (L("Что хранится на устройстве", "Qurilmada nima saqlanadi", "Stored on your device"), L("Выбранная тема, последние 5 замеров скорости и копия страниц для работы офлайн. Это можно удалить в настройках браузера.", "Tanlangan mavzu, oxirgi 5 ta tezlik natijasi va internetsiz ishlash uchun sahifalar nusxasi. Ularni brauzer sozlamalarida oʻchirish mumkin.", "Your theme, the last 5 speed results and a copy of pages for offline use. You can erase them in browser settings.")),
      (L("Хостинг, реклама и cookie", "Xosting, reklama va cookie", "Hosting, ads and cookies"), L("Сайт размещён на GitHub Pages, который может обрабатывать технические данные. Реклама и аналитика сейчас не подключены; если они появятся, политика будет обновлена. Рекламные сервисы (например, Google AdSense) могут использовать cookie.", "Sayt GitHub Pages da joylashgan va u texnik maʼlumotlarni qayta ishlashi mumkin. Hozir reklama va analitika ulanmagan; ulansa, siyosat yangilanadi. Reklama xizmatlari (masalan, Google AdSense) cookie ishlatishi mumkin.", "The site is hosted on GitHub Pages, which may process technical data. No ads or analytics are connected now; this policy will be updated if that changes. Ad services such as Google AdSense may use cookies.")),
      (L("Контакты", "Aloqa", "Contact"), L(f"Вопросы о данных: {MAIL}", f"Maʼlumotlar boʻyicha savollar: {MAIL}", f"Data questions: {MAIL}"))], l)

def terms_body(l):
    return prose([
      (L("Общие положения", "Umumiy qoidalar", "General"), L("Используя PROTOOLS, вы соглашаетесь с этими условиями.", "PROTOOLS dan foydalanib, ushbu shartlarga rozilik bildirasiz.", "By using PROTOOLS you agree to these terms.")),
      (L("Законное использование", "Qonuniy foydalanish", "Lawful use"), L("Используйте инструменты только в законных целях и только с материалами, на которые у вас есть права. Вы отвечаете за свои файлы и данные.", "Vositalardan faqat qonuniy maqsadda va huquqingiz bor materiallar bilan foydalaning. Fayl va maʼlumotlaringiz uchun oʻzingiz javobgarsiz.", "Use the tools lawfully and only with material you have rights to. You are responsible for your files and data.")),
      (L("Без гарантий", "Kafolatsiz", "No warranty"), L("Мы стараемся поддерживать работу сайта, но не гарантируем бесперебойность и точность результатов. Сохраняйте оригиналы.", "Sayt ishlashiga harakat qilamiz, lekin uzluksizlik va natija aniqligiga kafolat bermaymiz. Asl nusxalarni saqlang.", "We try to keep the site working but do not guarantee availability or accuracy. Keep your originals.")),
      (L("Интеллектуальная собственность", "Intellektual mulk", "Intellectual property"), L("Дизайн, название и материалы сайта защищены законодательством. Сторонние библиотеки распространяются по своим лицензиям.", "Sayt dizayni, nomi va materiallari qonun bilan himoyalangan. Tashqi kutubxonalar oʻz litsenziyalari asosida tarqatiladi.", "The design, name and content are protected by law. Third-party libraries have their own licenses.")),
      (L("Изменения", "Oʻzgarishlar", "Changes"), L("Актуальная версия условий всегда на этой странице.", "Shartlarning amaldagi tahriri doim shu sahifada.", "The current terms are always on this page."))], l)

def premium_body(l):
    return prose([(L("Пока всё бесплатно", "Hozircha hammasi bepul", "Everything is free for now"), L("Платных тарифов и оплаты нет. Если появятся дополнительные функции, мы сообщим здесь.", "Pullik tarif va toʻlov yoʻq. Qoʻshimcha imkoniyatlar paydo boʻlsa, shu yerda xabar beramiz.", "There are no paid plans or payments. If extra features arrive, we will announce them here."))], l)

def contact_body(l):
    g = lambda a, b, c: L(a, b, c)[l]
    return f'''<form class="card" id="contactForm"><label for="name">{g("Ваше имя", "Ismingiz", "Your name")}</label><input id="name" required maxlength="80" autocomplete="name">
<label for="message">{g("Сообщение", "Xabar", "Message")}</label><textarea id="message" rows="6" required maxlength="1500"></textarea>
<button class="btn full">{g("Написать письмо", "Xat yozish", "Compose email")}</button><p class="msg">{g("Откроется ваше почтовое приложение.", "Pochta ilovangiz ochiladi.", "Your email app will open.")} <a href="mailto:{MAIL}">{MAIL}</a></p></form>
<script>document.getElementById('contactForm').onsubmit=e=>{{e.preventDefault();location.href='mailto:{MAIL}?subject=PROTOOLS&body='+encodeURIComponent(document.getElementById('message').value+'\\n\\n'+document.getElementById('name').value)}}</script>'''

def guides_body(l):
    return "".join(f'<div class="card" style="margin-bottom:14px"><h3>{t["icon"]} {t["name"][l]}</h3><ol>' + "".join(f"<li>{s}</li>" for s in t["steps"][l]) + f'</ol>' + "".join(f"<p><b>{q[l]}</b><br>{a[l]}</p>" for q, a in t["faq"]) + f'<a href="{t["id"]}.html">{t["name"][l]} →</a></div>' for t in TOOLS)

INFO = [
 ("guides", L("Руководства", "Qoʻllanmalar", "Guides"), L("Короткие инструкции по всем инструментам PROTOOLS.", "Barcha PROTOOLS vositalari boʻyicha qisqa yoʻriqnomalar.", "Short instructions for every PROTOOLS tool."), guides_body),
 ("about", L("О PROTOOLS", "PROTOOLS haqida", "About PROTOOLS"), L("Что такое PROTOOLS и как он обращается с вашими данными.", "PROTOOLS nima va maʼlumotlaringizga qanday munosabatda boʻladi.", "What PROTOOLS is and how it treats your data."), about_body),
 ("contact", L("Свяжитесь с нами", "Biz bilan bogʻlaning", "Contact us"), L("Вопросы и предложения команде PROTOOLS.", "PROTOOLS jamoasiga savol va takliflar.", "Questions and ideas for the PROTOOLS team."), contact_body),
 ("privacy", L("Политика конфиденциальности", "Maxfiylik siyosati", "Privacy policy"), L("Как PROTOOLS обращается с данными.", "PROTOOLS maʼlumotlar bilan qanday ishlaydi.", "How PROTOOLS handles data."), privacy_body),
 ("terms", L("Условия использования", "Foydalanish shartlari", "Terms of use"), L("Условия использования PROTOOLS.", "PROTOOLS dan foydalanish shartlari.", "PROTOOLS terms of use."), terms_body),
 ("premium", L("Премиум", "Premium", "Premium"), L("О платных функциях PROTOOLS.", "PROTOOLS pullik imkoniyatlari haqida.", "About paid PROTOOLS features."), premium_body),
]

# ---------- layout ----------
def path(l, page):
    return ("" if l == "ru" else l + "/") + ("" if page == "index" else page + ".html")

def layout(l, page, title, desc, body, scripts=(), T=None, ld=None, noindex=False, is404=False):
    root = "" if l == "ru" else "../"
    if is404:
        root = URL.split("github.io", 1)[1]
    def link(p, label, cls=""):
        cur = ' aria-current="page"' if p == page else ""
        return f'<a href="{p}.html"{cur}{cls}>{label}</a>'
    short = {"qr": L("QR", "QR", "QR"), "converter": L("Конвертер", "Konvertor", "Convert"), "compress": L("Сжатие", "Siqish", "Compress"),
             "translit": L("Лат↔Кир", "Lotin↔Kirill", "Latin↔Cyrillic"), "password": L("Пароли", "Parol", "Passwords"), "speed": L("Скорость", "Tezlik", "Speed")}
    nav = "".join(link(t["id"], short[t["id"]][l]) for t in TOOLS)
    langs = "".join(f'<a href="{root}{path(x, page) or "./"}" hreflang="{x}" lang="{x}"{" aria-current=true" if x == l else ""}>{x.upper()}</a>' for x in LANGS)
    alts = "" if noindex else "".join(f'<link rel="alternate" hreflang="{x}" href="{URL}{path(x, page)}">' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{URL}{path("ru", page)}">'
    canon = "" if is404 else f'<link rel="canonical" href="{URL}{path(l, page)}">'
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")}</script>' for x in (ld or []))
    strings = {k: v[l] for k, v in (T or {}).items()}
    js = "".join(f'<script src="{root}assets/{s}?v={VER}"></script>' for s in ["common.js", *scripts])
    foot = "".join(f'<a href="{p}.html">{UI[p][l]}</a>' for p in ["guides", "about", "contact", "privacy", "terms", "premium"])
    if is404:
        nav = foot = ""
    return f'''<!DOCTYPE html>
<html lang="{l}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} — PROTOOLS</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{"noindex" if noindex else "index, follow"}">
<meta name="google-site-verification" content="ME0i4nkoz44r7HluUTEK52kwry03ZPUGlnZuqxpHlek">
{canon}{alts}
<meta property="og:type" content="website"><meta property="og:site_name" content="PROTOOLS">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{URL}{path(l, page)}"><meta property="og:image" content="{URL}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#4f46e5">
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}assets/icon-192.png">
<link rel="manifest" href="{root}manifest.webmanifest">
<script>try{{document.documentElement.dataset.theme=localStorage.getItem('pt-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}}catch(e){{}}</script>
<link rel="stylesheet" href="{root}assets/style.css?v={VER}">
{lds}
</head>
<body>
<a class="skip" href="#main">{UI["skip"][l]}</a>
<header><div class="wrap bar">
<a class="logo" href="{root + ("" if l == "ru" or is404 else l + "/") or "./"}">PRO<b>TOOLS</b></a>
<button class="icon" id="menu" type="button" aria-label="{UI["menu"][l]}" aria-expanded="false">☰</button>
<nav class="nav" aria-label="{UI["tools"][l]}">{nav}</nav>
<div class="langs">{"" if is404 else langs}</div>
<button class="icon" id="theme" type="button" aria-label="{UI["theme"][l]}">◐</button>
</div></header>
<main id="main" class="wrap{"" if page == "index" else " narrow"}">
{body}
</main>
<footer><div class="wrap"><div><b>PROTOOLS</b> · {UI["tagline"][l]}</div><nav>{foot}</nav><div>© {datetime.date.today().year} PROTOOLS</div></div></footer>
<script>window.ROOT={json.dumps(root)};window.T={json.dumps(strings, ensure_ascii=False).replace("<", "\\u003c")};</script>
{js}
</body>
</html>
'''

def cards(l, skip=None):
    return '<div class="grid" id="cards">' + "".join(f'<a class="card" href="{t["id"]}.html"><div class="emoji" aria-hidden="true">{t["icon"]}</div><h3>{t["name"][l]}</h3><p>{t["desc"][l]}</p></a>' for t in TOOLS if t["id"] != skip) + "</div>"

def faq_html(l, items):
    return f'<h2>{UI["faq"][l]}</h2>' + "".join(f"<details><summary>{q[l]}</summary><p>{a[l]}</p></details>" for q, a in items)

def faq_ld(l, items):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q[l], "acceptedAnswer": {"@type": "Answer", "text": a[l]}} for q, a in items]}

HOME_FAQ = [
 (L("Это бесплатно?", "Bu bepulmi?", "Is it free?"), L("Да, все инструменты бесплатны и не требуют регистрации.", "Ha, barcha vositalar bepul va roʻyxatdan oʻtish shart emas.", "Yes, every tool is free and needs no sign-up.")),
 (L("Мои файлы куда-то загружаются?", "Fayllarim biror joyga yuklanadimi?", "Are my files uploaded anywhere?"), L("Нет, изображения и тексты обрабатываются на вашем устройстве. Тест скорости передаёт только случайные данные.", "Yoʻq, rasm va matnlar qurilmangizda ishlanadi. Tezlik sinovi faqat tasodifiy maʼlumot yuboradi.", "No, images and text are processed on your device. The speed test sends only random data.")),
 (L("Можно ли пользоваться на телефоне?", "Telefonda ishlatsa boʻladimi?", "Does it work on phones?"), L("Да. Сайт можно добавить на главный экран, как приложение.", "Ha. Saytni bosh ekranga ilova kabi qoʻshish mumkin.", "Yes. You can add it to your home screen like an app.")),
]

def build():
    pages = []
    for l in LANGS:
        folder = OUT if l == "ru" else OUT / l
        folder.mkdir(exist_ok=True)
        def write(page, content, index=True):
            (folder / f"{page}.html").write_text(content, encoding="utf-8")
            if index:
                pages.append(page) if l == "ru" else None
        h1 = L(("Все нужные инструменты", "в одном месте"), ("Barcha kerakli vositalar", "bir joyda"), ("All the tools you need", "in one place"))[l]
        lead = L("Бесплатно, без регистрации и установки. Файлы остаются на вашем устройстве.", "Bepul, roʻyxatdan oʻtmasdan va oʻrnatmasdan. Fayllar qurilmangizda qoladi.", "Free, with no sign-up or installation. Your files stay on your device.")[l]
        search = L("Найти инструмент…", "Vosita qidirish…", "Search tools…")[l]
        home = f'''<section class="hero"><h1>{h1[0]}<br><span class="grad">{h1[1]}</span></h1><p class="lead">{lead}</p>
<input class="search" id="search" type="search" placeholder="{search}" aria-label="{search}"></section>{cards(l)}{faq_html(l, HOME_FAQ)}
<p class="msg center" id="none" role="status" hidden>{L("Ничего не найдено", "Hech narsa topilmadi", "Nothing found")[l]}</p>
<script>(()=>{{const norm=s=>s.toLowerCase().replace(/['’‘ʻʼ`]/g,'').replace(/-/g,' '),words={json.dumps(KEYWORDS, ensure_ascii=False)};
document.getElementById('search').oninput=e=>{{const q=norm(e.target.value).trim().split(/\\s+/);let n=0;document.querySelectorAll('#cards a').forEach(a=>{{const id=a.getAttribute('href').replace('.html',''),h=norm(a.textContent+' '+id+' '+words[id]);a.hidden=!q.every(w=>h.includes(w));n+=!a.hidden}});document.getElementById('none').hidden=n>0}}}})()</script>'''
        site = {"@context": "https://schema.org", "@type": "WebSite", "name": "PROTOOLS", "url": URL + path(l, "index"), "inLanguage": l}
        page_html = layout(l, "index", L("Бесплатные онлайн-инструменты", "Bepul onlayn vositalar", "Free online tools")[l],
              L("QR-коды, конвертер и сжатие фото, лотин-кирилл, пароли и тест скорости. Бесплатно и приватно.", "QR-kod, rasm konvertori va siqish, lotin-kirill, parol va tezlik sinovi. Bepul va maxfiy.", "QR codes, image conversion and compression, Uzbek transliteration, passwords and speed test. Free and private.")[l],
              home, ld=[site, faq_ld(l, HOME_FAQ)])
        if l == "ru":  # returning visitors who picked another language
            page_html = page_html.replace("<head>", "<head>\n<script>try{var p=localStorage.getItem('pt-lang');if((p==='uz'||p==='en')&&document.referrer.indexOf(location.origin)!==0)location.replace(p+'/')}catch(e){}</script>", 1)
        write("index", page_html)
        for t in TOOLS:
            body = f'<div class="page-head"><h1>{t["name"][l]}</h1><p class="lead">{t["desc"][l]}</p></div>{t["body"](l)}<noscript><p>JavaScript required.</p></noscript>'
            body += f'<h2>{UI["how"][l]}</h2><div class="card prose"><ol>' + "".join(f"<li>{s}</li>" for s in t["steps"][l]) + "</ol></div>"
            body += faq_html(l, t["faq"]) + f'<h2>{UI["other"][l]}</h2>' + cards(l, t["id"])
            app = {"@context": "https://schema.org", "@type": "WebApplication", "name": t["name"][l], "url": URL + path(l, t["id"]), "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
            write(t["id"], layout(l, t["id"], t["title"][l], t["desc"][l], body, t["scripts"], t["T"], [app, faq_ld(l, t["faq"])]))
        for pid, name, desc, fn in INFO:
            body = f'<div class="page-head"><h1>{name[l]}</h1><p class="lead">{desc[l]}</p></div>{fn(l)}'
            write(pid, layout(l, pid, name[l], desc[l], body))
    nf = f'<section class="hero"><h1>404</h1><p class="lead">Страница не найдена · Sahifa topilmadi · Page not found</p><p><a class="btn" href="{URL}">PROTOOLS →</a></p></section>'
    (OUT / "404.html").write_text(layout("ru", "404", "404", "404", nf, noindex=True, is404=True), encoding="utf-8")

    urls = []
    for p in pages:
        for l in LANGS:
            alt = "".join(f'<xhtml:link rel="alternate" hreflang="{x}" href="{URL}{path(x, p)}"/>' for x in LANGS)
            urls.append(f"<url><loc>{URL}{path(l, p)}</loc><lastmod>{datetime.date.today()}</lastmod>{alt}</url>")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n")
    (OUT / "manifest.webmanifest").write_text(json.dumps({"name": "PROTOOLS", "short_name": "PROTOOLS", "start_url": "./", "scope": "./", "display": "standalone", "background_color": "#f6f7fb", "theme_color": "#4f46e5",
        "icons": [{"src": f"assets/icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png", "purpose": "any maskable"} for s in (192, 512)]}))
    files = ["./"] + [path(l, p) or "./" for l in LANGS for p in pages + ["premium"]] + [f"assets/{f.name}?v={VER}" for f in sorted((OUT / "assets").glob("*")) if f.suffix in (".js", ".css")]
    files = list(dict.fromkeys(files))
    (OUT / "sw.js").write_text(f"""/* Generated by build.py. Network first, cache as offline fallback. */
const CACHE='protools-{VER}';
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll({json.dumps(files)})).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('protools-')&&n!==CACHE).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
const key=r.url.split('?')[0].replace(/\\/index\\.html$/,'/');
const cached=()=>caches.match(key,{{ignoreSearch:true}}).then(m=>m||caches.match(r));
const net=fetch(r).then(res=>{{if(res.ok){{const copy=res.clone();caches.open(CACHE).then(c=>c.put(r,copy))}}return res}});
const slow=new Promise(ok=>setTimeout(()=>cached().then(m=>m&&ok(m)),4000));
e.respondWith(Promise.race([net,slow]).catch(()=>cached().then(m=>m||(r.mode==='navigate'?caches.match('./'):Response.error()))))}});
""")

def assets():
    from PIL import Image, ImageDraw, ImageFont
    a = OUT / "assets"; a.mkdir(exist_ok=True)
    for f in (SRC / "assets").iterdir():
        shutil.copy(f, a / f.name)
    (a / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#4f46e5"/><path d="M20 14h15a13 13 0 010 26h-6v10h-9zm9 9v8h6a4 4 0 000-8z" fill="#fff"/></svg>')
    def mark(d, s, ox, oy):  # the letter P, drawn so no font is needed
        P = lambda x, y: (ox + x * s / 64, oy + y * s / 64)
        d.rectangle([P(20, 14), P(29, 50)], fill="white")
        d.rounded_rectangle([P(22, 14), P(48, 40)], radius=13 * s / 64, fill="white")
        d.rounded_rectangle([P(29, 23), P(39, 31)], radius=4 * s / 64, fill="#4f46e5")
    for s in (192, 512):
        im = Image.new("RGB", (s, s), "#4f46e5"); mark(ImageDraw.Draw(im), s, 0, 0); im.save(a / f"icon-{s}.png")
    og = Image.new("RGB", (1200, 630), "#4f46e5"); d = ImageDraw.Draw(og); mark(d, 260, 90, 185)
    try:
        d.text((390, 240), "PROTOOLS", font=ImageFont.truetype("DejaVuSans-Bold.ttf", 110), fill="white")
        d.text((396, 380), "QR · PDF · JPG · Lotin ↔ Кирилл", font=ImageFont.truetype("DejaVuSans.ttf", 40), fill="#dcdcff")
    except OSError:
        pass
    og.save(a / "og.png")

assets()
VER = hashlib.sha1(b"".join(f.read_bytes() for f in sorted((SRC / "assets").iterdir()))).hexdigest()[:8]
build()
print("built", VER)
