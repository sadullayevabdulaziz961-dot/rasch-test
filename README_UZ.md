# Biologiya Milliy sertifikat test bot — V8

## Hozirgi holat
- Ishlar faqat `biology-bot-v8` filialida; `main` va zaxira filiali o‘zgartirilmagan.
- Telegram Web App `initData` imzosi serverda tekshiriladi.
- Test kodi aynan 4 ta raqamdan iborat.
- Bir vaqtning o‘zida faqat bitta test faol bo‘lishi mumkin. Yangi test faollashtirilsa, avvalgi faol test yopiladi.
- Bir Telegram foydalanuvchisi bir testga faqat bir marta javob yuboradi; parallel takroriy yuborish ham bloklanadi.
- Test yopilganda API `410` va aynan `Test yakunlandi` xabarini qaytaradi.
- Ishtirokchiga faqat to‘g‘ri ishlangan savollar raqamlari va ularning soni ko‘rsatiladi; javob kaliti va umumiy ball ko‘rsatilmaydi.
- Admin `/export KOD` orqali reyting jadvali PDF oladi. Daraja ustuni hozircha `—`; rasmiy chegaralar tasdiqlanmaguncha taxminiy daraja qo‘yilmaydi.
- PDF shriftlari Uzbek lotin yozuvidagi O‘/G‘ belgilarini ko‘rsatishga moslangan.

## Baholash
- 1–10: har biri 1 ball.
- 11–20: har biri 1.5 ball.
- 21–35: har biri 2 ball.
- 36–40: har biri 4 ball.
- Test bo‘limi maksimumi: 75 ball.
- 41-savol: 3 band × 10 ball.
- 42-savol: 4 band × 8.75 ball.
- 43-savol: 3 bandning har biri 10/3 ball.
- Yozma ish maksimumi: 75 ball.
- Yakuniy ball: (test bo‘limi + yozma ish bo‘limi) / 2.
- Hozircha yozma bandlar faqat yakuniy javob bo‘yicha to‘g‘ri/noto‘g‘ri baholanadi; oraliq ball yo‘q.
- Rasch kalibrlash hozircha yoqilmagan. Javoblar va bandlar test davomida reyting PDF tayyorlash uchun bazada saqlanadi.
- Render Free konfiguratsiyasi webhook rejimidan foydalanadi; Web App ochiq turganida har 5 daqiqada health-so‘rov yuborib bepul instansiyani faol saqlashga urinadi.
- Render Free fayl tizimi vaqtinchalik: instansiya uxlaganda, qayta ishga tushganda yoki deploy bo‘lganda SQLite ma’lumotlari yo‘qolishi mumkin. Test davomida Web App ochiq qolishi, test tugagach PDF darhol eksport qilinishi kerak. Bepul tarif uzluksiz ishlash kafolatini bermaydi.

## Ishga tushirish
```bash
pip install -r requirements.txt
python -m app.main
```

Kerakli muhit o‘zgaruvchilari:
- `BOT_TOKEN` — BotFather tokeni (faqat hostingdagi maxfiy Environment Variables bo‘limiga kiritiladi).
- `ADMIN_IDS` — vergul bilan ajratilgan admin Telegram ID raqamlari.
- `WEBAPP_URL` — HTTPS Web App manzili; Render’da bo‘sh qoldirilsa `RENDER_EXTERNAL_URL` ishlatiladi.
- `WEBHOOK_SECRET` — Render Blueprint tomonidan avtomatik yaratiladi.
- `WEBHOOK_URL` — ixtiyoriy Telegram webhook URL; bo‘sh qoldirilsa Render domenidan olinadi.
- `DATABASE_PATH` — SQLite bazasi manzili.

## Admin buyruqlari
- `/myid` — Telegram ID ni ko‘rish.
- `/newtest 1234 Test nomi` — 4 xonali kod bilan test yaratish.
- `/setkey 1234` — keyingi xabarda to‘liq JSON javob kalitini yuborish.
- `/activate 1234` — testni faollashtirish.
- `/finish 1234` — testni qo‘lda yakunlash.
- `/export 1234` — ishtirokchilar reytingini PDF ko‘rinishida olish.

Kalit JSON obyektida 1–43 savollarning barchasi bo‘lishi kerak:
- 1–32: `A`, `B`, `C` yoki `D`.
- 33–35: `A` dan `F` gacha.
- 36–40: sonli qiymat (vergul yoki nuqta qabul qilinadi).
- 41: 3 ta sonli band massiv.
- 42: 4 ta sonli band massiv.
- 43: 3 ta sonli band massiv.

Masalan, faqat tuzilmani ko‘rsatadigan namuna:
```json
{
  "1": "A",
  "2": "B",
  "33": "F",
  "36": "0.5",
  "41": ["10", "20", "30"],
  "42": ["1", "2", "3", "4"],
  "43": ["5", "6", "7"]
}
```
Yuqoridagi qisqartirilgan JSON ishchi kalit emas: real kalitda 1–43 savollarning barchasi kiritilishi shart.

## Bepul hostingdagi muhim cheklov
Render Free 15 daqiqa davomida kiruvchi trafik bo‘lmasa uxlaydi; uyg‘onishi taxminan bir daqiqa olishi mumkin. SQLite fayli doimiy emas va qayta ishga tushish yoki uxlab qolishda yo‘qolishi mumkin. Frontend test sahifasi ochiq paytda har 5 daqiqada health-so‘rov yuboradi, lekin bu qayta ishga tushish xavfini to‘liq bartaraf etmaydi. Shu sababli bu sozlama sinov va qisqa testlar uchun; muhim real imtihon uchun ishonchli doimiy saqlash kafolati yo‘q.

## Hali bajariladigan ishlar
- Botni haqiqiy Telegram akkauntidan Web App orqali yakuniy sinash.
- Test PDF faylini Telegram kanaliga admin tomonidan joylash jarayonini sinash (hozircha kanalga e’lon qo‘lda yuboriladi).
- Daraja ustunini faqat tasdiqlangan rasmiy chegaralar berilgandan keyin hisoblash.
- Haqiqiy anonim javoblar yig‘ilgach, Rasch/PCM statistik tahlilini qo‘shish.
- Hostingni ota-ona/vasiy roziligi va to‘lov shartlari bilan sozlash.

## Sinov
GitHub Actions quyidagilarni tekshiradi:
- Python sintaksisi;
- ball hisoblash va normalizatsiya;
- SQLite bazasi, yagona topshirish qoidasi va faol test holati;
- reyting PDF yaratish.
