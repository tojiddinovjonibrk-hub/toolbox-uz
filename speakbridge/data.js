'use strict';
const CODES = 'en es zh-CN hi ar fr pt ru de ja uz tr kk ky tg tk az fa zh-TW ko it ur bn af sq am hy eu be bs bg my ca ceb ny co hr cs da nl eo et fi fy gl ka el gu ht ha haw he hmn hu is ig id ga jv kn km rw ku lo la lv lt lb mk mg ms ml mt mi mr mn ne no or ps pl pa ro sm gd sr st sn sd si sk sl so su sw sv tl ta tt te th ti uk ug vi cy xh yi yo zu aa ab ae ak an as av ay ba bi bm bo br ce ch cr cu cv dv dz ee ff fj fo gn gv ho hz ia ii ik io iu kg ki kj kl kr ks kv kw lg li ln lu mh na nb nd ng nn nr nv oc oj om os pi qu rm rn sa sc se sg ss tn to ts tw ty ve vo wa wo za fil yue'.split(' ');
const UI = {
  en: { find: 'Search language…', recent: 'Recent', all: 'All languages', type: 'Type here…', book: '📖 Phrasebook', hist: '🕘 History', offline: 'Offline', listening: 'Speak…', wait: 'Translating…', noRec: 'This browser cannot recognize speech. Please type.', mic: 'Please allow the microphone.', noSpeech: 'No speech heard.', langNo: 'Speech recognition does not work for this language. Please type.', needNet: 'Offline, only the phrasebook and past translations work.', fail: 'Could not translate. Try again later.', limit: 'Today’s free translation limit is used up.', noVoice: 'Your phone has no voice for this language. Show the text.', copied: 'Copied', empty: 'Nothing yet', clear: 'Clear history' },
  uz: { find: 'Tilni qidiring…', recent: 'Oxirgilar', all: 'Barcha tillar', type: 'Matn yozing…', book: '📖 Soʻzlashgich', hist: '🕘 Tarix', offline: 'Internet yoʻq', listening: 'Gapiring…', wait: 'Tarjima qilinmoqda…', noRec: 'Bu brauzerda ovozni tanish yoʻq. Matn yozing.', mic: 'Mikrofonga ruxsat bering.', noSpeech: 'Ovoz eshitilmadi.', langNo: 'Bu tilda ovozni tanish ishlamaydi. Matn yozing.', needNet: 'Internetsiz faqat soʻzlashgich va oldingi tarjimalar ishlaydi.', fail: 'Tarjima qilib boʻlmadi. Keyinroq urinib koʻring.', limit: 'Bugungi bepul tarjima limiti tugadi.', noVoice: 'Telefonda bu tilning ovozi yoʻq. Matnni koʻrsating.', copied: 'Nusxalandi', empty: 'Hozircha boʻsh', clear: 'Tarixni tozalash' },
  ru: { find: 'Найти язык…', recent: 'Недавние', all: 'Все языки', type: 'Напишите текст…', book: '📖 Разговорник', hist: '🕘 История', offline: 'Нет интернета', listening: 'Говорите…', wait: 'Перевожу…', noRec: 'Этот браузер не распознаёт речь. Напишите текст.', mic: 'Разрешите доступ к микрофону.', noSpeech: 'Речь не слышна.', langNo: 'Распознавание на этом языке не работает. Напишите текст.', needNet: 'Без интернета работают только разговорник и прошлые переводы.', fail: 'Не удалось перевести. Попробуйте позже.', limit: 'Бесплатный лимит переводов на сегодня закончился.', noVoice: 'На телефоне нет голоса для этого языка. Покажите текст.', copied: 'Скопировано', empty: 'Пока пусто', clear: 'Очистить историю' }
};
/* uz | ru | en | tr */
const BOOK = `Assalomu alaykum|Здравствуйте|Hello|Merhaba
Xayr|До свидания|Goodbye|Hoşça kalın
Rahmat|Спасибо|Thank you|Teşekkür ederim
Iltimos|Пожалуйста|Please|Lütfen
Kechirasiz|Извините|Excuse me|Affedersiniz
Ha|Да|Yes|Evet
Yoʻq|Нет|No|Hayır
Men tushunmadim|Я не понимаю|I don't understand|Anlamadım
Sekinroq gapiring|Говорите медленнее|Please speak more slowly|Lütfen daha yavaş konuşun
Bu qancha turadi?|Сколько это стоит?|How much is this?|Bu ne kadar?
Juda qimmat|Очень дорого|It is too expensive|Çok pahalı
Hojatxona qayerda?|Где туалет?|Where is the toilet?|Tuvalet nerede?
Mehmonxona qayerda?|Где гостиница?|Where is the hotel?|Otel nerede?
Aeroportga qanday boraman?|Как добраться до аэропорта?|How do I get to the airport?|Havalimanına nasıl giderim?
Menga yordam bering|Помогите мне|Please help me|Lütfen bana yardım edin
Menga shifokor kerak|Мне нужен врач|I need a doctor|Doktora ihtiyacım var
Tez yordam chaqiring|Вызовите скорую|Call an ambulance|Ambulans çağırın
Politsiya chaqiring|Вызовите полицию|Call the police|Polisi arayın
Men adashib qoldim|Я заблудился|I am lost|Kayboldum
Suv bering, iltimos|Дайте воды, пожалуйста|Water, please|Su lütfen
Hisobni bering|Принесите счёт|The bill, please|Hesap lütfen
Ismim ...|Меня зовут ...|My name is ...|Benim adım ...
Men Oʻzbekistondanman|Я из Узбекистана|I am from Uzbekistan|Özbekistanlıyım`.split('\n').map(l => { const [uz, ru, en, tr] = l.split('|'); return { uz, ru, en, tr }; });
