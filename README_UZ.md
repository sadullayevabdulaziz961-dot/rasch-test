# Biologiya Milliy sertifikat test bot — V8

## Muhim
- Asosiy `main` filiali o‘zgartirilmagan; ish `biology-bot-v8` filialida.
- Bot Telegram Web App `initData` imzosini serverda tekshiradi.
- Bitta foydalanuvchi bitta testga faqat bir marta javob yuboradi.
- Test yakunlangach API `410` va aynan `Test yakunlandi` xabarini qaytaradi.
- Test natijasida faqat to‘g‘ri savol raqamlari va ularning soni ko‘rsatiladi; javob kaliti oshkor qilinmaydi.
- Test ballari: 1–10: 1; 11–20: 1.5; 21–35: 2; 36–40: 4. Test maksimumi 75.
- Yozma ish: 41: 3×10; 42: 4×8.75; 43: 3×(10/3). Faqat yakuniy javoblar yuboriladi, har band to‘g‘ri/noto‘g‘ri baholanadi.
- Yakuniy ball: (test bo‘limi + yozma bo‘lim)/2.

## Ishga tushirish
`pip install -r requirements.txt`
`BOT_TOKEN`, `ADMIN_IDS`, `WEBAPP_URL`, `DATABASE_PATH` muhit o‘zgaruvchilarini belgilang.
`python -m app.main`

## Admin buyruqlari
`/myid` — Telegram ID; `/newtest KOD Nomi`; `/setkey KOD` va keyingi xabarda to‘liq JSON kalit; `/activate KOD`; `/finish KOD`.

Javob kaliti JSON shakli: 1–40 kalitlari string ko‘rinishida, 41–43 esa massivlar. Masalan: `{"1":"B",...,"41":["...","...","..."],"42":["...","...","...","..."],"43":["...","...","..."]}`. 36–40 sonli javob bo‘lishi shart.

## Hozircha cheklovlar
Bu birinchi integratsiya prototipi: PDF yuklash/kanalga e’lon yuborish, reyting PDF eksporti, Rasch kalibrlash, to‘liq test muallifi validatsiyasi va haqiqiy Telegram Web App sinovi hali yakunlanmagan. `render.yaml` doimiy diskli Starter xizmatini belgilaydi; joylashtirishda hisob egasi va to‘lov/huquqiy rozilik kerak bo‘lishi mumkin.
