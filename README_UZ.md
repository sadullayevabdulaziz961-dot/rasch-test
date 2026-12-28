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
- Hostingda ma’lumotlar Render PostgreSQL bazasida saqlanadi; web-servis uxlab qolsa yoki qayta ishga tushsa ham topshirilgan javoblar bazada qoladi. Render Free PostgreSQL bazasi 1 GB va 30 kunlik muddat bilan cheklangan; shu sababli sinov/yaqin muddatli test uchun mos, lekin uzoq muddatli arxiv emas. Bepul web-servis 15 daqiqa kiruvchi trafik bo‘lmasa uxlaydi va keyingi so‘rovda taxminan bir daqiqada uyg‘onadi.

## Ishga tushirish
```bash
pip install -r requirements.txt
python -m app.main
```

Kerakli muhit o‘zgaruvchilari:
- `BOT_TOKEN` — BotFather tokeni (faqat hostingdagi maxfiy Environment Variables bo‘limiga kiritiladi).
- `ADMIN_IDS` — vergul bilan ajratilgan admin Telegram ID raqamlari.
- `WEBAPP_URL` — ixtiyoriy HTTPS Web App manzili. Render’da alohida kiritish shart emas: bo‘sh bo‘lsa ilova `RENDER_EXTERNAL_URL` orqali o‘z domenini avtomatik aniqlaydi.
- `WEBHOOK_SECRET` — Render Blueprint tomonidan avtomatik yaratiladi.
- `WEBHOOK_URL` — ixtiyoriy Telegram webhook URL; bo‘sh qoldirilsa Render domenidan olinadi.
- `DATABASE_URL` — Render Blueprint tomonidan PostgreSQL ulanish manzili avtomatik beriladi. `DATABASE_PATH` faqat lokal SQLite sinovi uchun.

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
Render Free web-servisi 15 daqiqa davomida kiruvchi trafik bo‘lmasa uxlaydi; uyg‘onishi taxminan bir daqiqa olishi mumkin. PostgreSQL bazasi web-servisning qayta ishga tushishidan alohida saqlanadi, ammo bepul PostgreSQL bazasi 30 kundan keyin tugaydi (1 GB limit). Test yakunlangach PDF reytingni darhol eksport qilib, o‘zingizda saqlang. Render Free rejasi uzluksiz ishlash yoki real imtihon uchun SLA kafolatini bermaydi.

## Hali bajariladigan ishlar
- Botni haqiqiy Telegram akkauntidan Web App orqali yakuniy sinash.
- Test PDF faylini Telegram kanaliga admin tomonidan joylash jarayonini sinash (hozircha kanalga e’lon qo‘lda yuboriladi).
- Daraja ustunini faqat tasdiqlangan rasmiy chegaralar berilgandan keyin hisoblash.
- Haqiqiy anonim javoblar yig‘ilgach, Rasch/PCM statistik tahlilini qo‘shish.
- Render hisobida Blueprint yaratish, bot tokeni va admin ID ni maxfiy Environment Variables sifatida kiritish, so‘ng haqiqiy Telegram sinovini o‘tkazish.

## Sinov
GitHub Actions quyidagilarni tekshiradi:
- Python sintaksisi;
- ball hisoblash va normalizatsiya;
- SQLite bazasi, yagona topshirish qoidasi va faol test holati;
- reyting PDF yaratish.
