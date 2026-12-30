import os, asyncio, json, csv, io, logging
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, Update
from app import db
from app.scoring import score, validate_key, norm_num
from app.rasch import score_rasch_cohort
from app.export import build_ranking_pdf, build_certificate_pdf, _certificate_level
from app.security import verify_init_data_diagnostic
logger = logging.getLogger(__name__)

TOKEN=os.getenv('BOT_TOKEN',''); WEBAPP_URL=os.getenv('WEBAPP_URL') or (os.getenv('RENDER_EXTERNAL_URL','').rstrip('/') + '/'); WEBHOOK_URL=os.getenv('WEBHOOK_URL') or (os.getenv('RENDER_EXTERNAL_URL','').rstrip('/') + '/telegram/webhook'); WEBHOOK_SECRET=os.getenv('WEBHOOK_SECRET',''); ADMINS={int(x) for x in os.getenv('ADMIN_IDS','').split(',') if x.strip().isdigit()}
app=FastAPI(title='Biologiya MS test bot'); app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
bot=Bot(TOKEN) if TOKEN else None; dp=Dispatcher()
class Register(BaseModel): initData:str; full_name:str
class Submit(BaseModel): initData:str; code:str; answers:dict
class Review(BaseModel): initData:str; code:str

def admin(uid): return uid in ADMINS
@dp.message(Command('myid'))
async def myid(m:Message): await m.answer(f'Sizning Telegram ID: {m.from_user.id}')
@dp.message(Command('start'))
async def start(m:Message):
    if admin(m.from_user.id): await m.answer('Admin panel. Buyruqlar: /newtest KOD Nomi | /activate KOD | /finish KOD | /setkey KOD (key JSONni keyingi xabarda yuboring) | /export KOD')
    else:
        webapp_url=WEBAPP_URL.rstrip('/')+'/?v=20261231a'
        kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='Testni ochish',web_app=WebAppInfo(url=webapp_url))]]) if WEBAPP_URL.startswith('https://') else None
        await m.answer('Biologiya Sadullayev test botiga xush kelibsiz. Ism-familiyangizni Web App ichida ro‘yxatdan o‘tkazing.',reply_markup=kb)
@dp.message(Command('newtest'))
async def newtest(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split(maxsplit=2)
    if len(p)<3: return await m.answer('Format: /newtest 1234 Test nomi')
    try: db.create_test(p[1],p[2]); await m.answer('Test yaratildi.')
    except Exception as e: await m.answer(f'Xatolik: {e}')
@dp.message(Command('activate'))
async def activate(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split()
    if len(p)!=2: return await m.answer('Format: /activate KOD')
    t=db.test(p[1])
    if not t or not json.loads(t['answer_key']): return await m.answer('Avval javob kalitini kiriting.')
    db.set_status(p[1],'active'); await m.answer('Test faollashtirildi.')
@dp.message(Command('finish'))
async def finish(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split()
    if len(p)!=2: return await m.answer('Format: /finish KOD')
    if not db.test(p[1]): return await m.answer('Test kodi topilmadi.')
    db.set_status(p[1],'closed'); await m.answer('Test yakunlandi.')
@dp.message(Command('setkey'))
async def setkey(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split()
    if len(p)!=2: return await m.answer('Format: /setkey KOD, keyin to‘liq JSON yuboring.')
    if not db.test(p[1]): return await m.answer('Test kodi topilmadi.')
    await m.answer('Endi javob kalitini bitta JSON xabar sifatida yuboring. 1–43 savollar va 41–43 bandlari to‘liq bo‘lishi kerak.')
    dp.workflow_data['pending_key_'+str(m.from_user.id)]=p[1]
@dp.message(lambda m: m.from_user and admin(m.from_user.id) and m.text and m.text.lstrip().startswith('{'))
async def key_json(m:Message):
    code=dp.workflow_data.pop('pending_key_'+str(m.from_user.id),None)
    if not code: return
    try:
        k=json.loads(m.text)
        k=validate_key(k); db.set_key(code,k); await m.answer('Javob kaliti saqlandi.')
    except Exception as e: await m.answer(f'Kalit qabul qilinmadi: {e}')

@dp.message(Command('export'))
async def export(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split()
    if len(p)!=2: return await m.answer('Format: /export KOD')
    t=db.test(p[1])
    if not t: return await m.answer('Test kodi topilmadi.')
    if t['status'] != 'closed':
        return await m.answer('Avval /finish KOD buyrug‘i bilan testni yakunlang. Rasch kalibrlashi barcha javoblar topshirilgandan keyin bajariladi.')
    try:
        submissions=db.submissions_for_scoring(p[1])
        if not submissions:
            return await m.answer('Bu test uchun topshirilgan javoblar topilmadi.')
        results, diagnostics=score_rasch_cohort(submissions,json.loads(t['answer_key']))
        db.update_submission_results(p[1],results)
        logger.info(
            'Rasch scoring complete: code=%s respondents=%s items=%s converged=%s',
            p[1], diagnostics['respondents'], diagnostics['items'], diagnostics['converged']
        )
    except Exception:
        logger.exception('Rasch scoring failed for test %s',p[1])
        return await m.answer('Rasch hisoblashda xatolik yuz berdi. Ma’lumotlar o‘chirilmagan; loglarni tekshirish kerak.')
    rows=[]
    for row in db.ranking(p[1]):
        rows.append({
            'user_id': row['user_id'],
            'full_name': row['full_name'],
            'answers': json.loads(row['answers']) if isinstance(row['answers'], str) else row['answers'],
            'result': json.loads(row['result']) if isinstance(row['result'], str) else row['result'],
        })
    rows.sort(key=lambda x: float(x['result']['final']),reverse=True)
    pdf=build_ranking_pdf(rows,'Biologiya Sadullayev — '+t['title'])
    from aiogram.types import BufferedInputFile
    # Preserve the admin's full cohort ranking PDF.
    await m.answer_document(BufferedInputFile(pdf.getvalue(),filename=f'reyting_{p[1]}.pdf'),caption=f'Ishtirokchilar: {len(rows)} | Rasch modeli')
    await m.answer('Eslatma: savol qiyinliklari ushbu guruh javoblari asosida kalibrlangan. Guruh kichik yoki bilim darajalari tor bo‘lsa, parametrlar beqaror bo‘lishi mumkin; natijani rasmiy BMBA kalibrlashi deb qabul qilmang.')

    key = validate_key(json.loads(t['answer_key']))
    sent = 0
    failed = 0
    for row in rows:
        result = row['result']
        user_answers = row['answers'] or {}
        lines = [f"📋 {t['title']} — javoblaringiz tahlili", ""]
        for q in range(1, 41):
            got = str(user_answers.get(str(q), '')).strip() or "Javob berilmagan"
            expected = key[str(q)]
            normalized = norm_num(got) if q >= 36 else got.upper()
            is_correct = normalized == expected
            mark = "✅" if is_correct else "❌"
            lines.append(f"{mark} {q}-savol: Sizning javobingiz: {got} | To‘g‘ri javob: {expected}")
        for q, count in ((41, 3), (42, 4), (43, 3)):
            values = user_answers.get(str(q), [])
            if not isinstance(values, list):
                values = []
            for index, expected in enumerate(key[str(q)]):
                got = str(values[index]).strip() if index < len(values) and values[index] is not None else ""
                normalized = norm_num(got)
                mark = "✅" if normalized == expected else "❌"
                label = chr(97 + index)
                lines.append(
                    f"{mark} {q}-savol {label}-band: Sizning javobingiz: {got or 'Javob berilmagan'} "
                    f"| To‘g‘ri javob: {expected}"
                )
        lines.extend([
            "",
            f"Test bo‘limi: {result['test']} / 90",
            f"Yozma bo‘lim: {result['written']} / 75",
            f"Yakuniy ball: {result['final']} / 82.50",
            f"Daraja: {_certificate_level(result['final'])}",
            "",
            "Ballar Rasch modeli asosida guruh javoblaridan kalibrlangan. Bu norasmiy sinov natijasidir.",
        ])
        try:
            # Telegram limits each text message to 4096 characters.
            message_text = "\n".join(lines)
            chunks = []
            while len(message_text) > 3500:
                split_at = message_text.rfind("\n", 0, 3500)
                if split_at < 1:
                    split_at = 3500
                chunks.append(message_text[:split_at])
                message_text = message_text[split_at:].lstrip()
            if message_text:
                chunks.append(message_text)
            for chunk in chunks:
                await bot.send_message(row['user_id'], chunk)
            certificate = build_certificate_pdf(row['full_name'], result['final'], t['title'])
            await bot.send_document(
                row['user_id'],
                BufferedInputFile(certificate.getvalue(), filename=f"sertifikat_{p[1]}_{row['user_id']}.pdf"),
                caption=f"Yakuniy ball: {result['final']} / 82.50 | Daraja: {_certificate_level(result['final'])}",
            )
            sent += 1
        except Exception:
            logger.exception("Participant result/certificate delivery failed: user_id=%s test=%s", row['user_id'], p[1])
            failed += 1
    await m.answer(f"Ishtirokchilarga yuborildi: {sent} ta. Yuborishda xatolik: {failed} ta.")
    deleted=db.mark_exported(p[1])
    if deleted: await m.answer('PDF yuborildi. Barcha ishtirokchilar javoblarni ko‘rgan. Test va barcha shaxsiy ma’lumotlar bazadan o‘chirildi.')
    else: await m.answer('PDF yuborildi. Rasch natijalari saqlandi. Ma’lumotlar barcha topshirgan ishtirokchilar javoblarni ko‘rgach avtomatik o‘chiriladi.')

@app.post('/telegram/webhook')
async def telegram_webhook(request: Request):
    if not bot or not WEBHOOK_SECRET:
        raise HTTPException(503, 'Telegram webhook sozlanmagan')
    supplied = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not __import__('hmac').compare_digest(supplied, WEBHOOK_SECRET):
        raise HTTPException(403, 'Webhook tasdiqlovi noto‘g‘ri')
    try:
        payload = await request.json()
        update = Update.model_validate(payload, context={'bot': bot})
        await dp.feed_update(bot, update)
    except Exception:
        raise HTTPException(400, 'Telegram xabari qayta ishlanmadi')
    return {'ok': True}


@app.on_event('startup')
async def startup():
    db.init()
    if bot:
        if WEBHOOK_URL.startswith('https://') and WEBHOOK_SECRET:
            await bot.set_webhook(
                url=WEBHOOK_URL,
                secret_token=WEBHOOK_SECRET,
                allowed_updates=dp.resolve_used_update_types(),
                drop_pending_updates=False,
            )
        else:
            asyncio.create_task(dp.start_polling(bot))
@app.on_event('shutdown')
async def shutdown():
    if bot: await bot.session.close()
@app.get('/health')
async def health(): return {'ok':True}
@app.get('/api/test-info')
async def test_info(code:str):
    t=db.test(code)
    if not t: raise HTTPException(404,'Test kodi noto‘g‘ri')
    if t['status']=='closed': raise HTTPException(410,'Test yakunlandi')
    if t['status']!='active': raise HTTPException(403,'Test hali boshlanmagan')
    return {'code':code,'title':t['title']}
@app.post('/api/register')
async def register(x:Register):
    u, reason=verify_init_data_diagnostic(x.initData,TOKEN)
    if not u:
        logger.warning('Telegram WebApp auth failed: %s', reason)
        raise HTTPException(401,'Telegram tasdiqlovi yaroqsiz')
    name=' '.join(x.full_name.split())
    if len(name)<5: raise HTTPException(422,'Ism-familiyani to‘liq kiriting')
    db.register(int(u['id']),name); return {'ok':True}
@app.post('/api/review')
async def review(x:Review):
    u, reason=verify_init_data_diagnostic(x.initData,TOKEN)
    if not u:
        logger.warning('Telegram WebApp auth failed: %s', reason)
        raise HTTPException(401,'Telegram tasdiqlovi yaroqsiz')
    t=db.test(x.code)
    if not t or t['status']!='closed': raise HTTPException(403,'Javoblar test yakunlangach ochiladi')
    uid=int(u['id'])
    if not db.submitted(x.code,uid): raise HTTPException(403,'Javoblarni faqat test topshirgan ishtirokchilar ko‘ra oladi')
    if not t['exported']:
        raise HTTPException(409,'Natijalar hali hisoblanmagan. Admin /export buyrug‘ini bajargach qayta oching.')
    submission = db.submission_for_review(x.code, uid)
    if not submission:
        raise HTTPException(404,'Javoblaringiz topilmadi.')
    answers = json.loads(submission['answers']) if isinstance(submission['answers'], str) else submission['answers']
    result = json.loads(submission['result']) if isinstance(submission['result'], str) else submission['result']
    key=validate_key(json.loads(t['answer_key']))
    deleted=db.mark_reviewed(x.code,uid)
    return {'ok':True,'answer_key':key,'answers':answers,'result':result,'level':_certificate_level(result['final']),'deleted':deleted}

@app.post('/api/submit')
async def submit(x:Submit):
    u, reason=verify_init_data_diagnostic(x.initData,TOKEN)
    if not u:
        logger.warning('Telegram WebApp auth failed: %s', reason)
        raise HTTPException(401,'Telegram tasdiqlovi yaroqsiz')
    uid=int(u['id']); t=db.test(x.code)
    if not t or t['status']=='closed': raise HTTPException(410,'Test yakunlandi')
    if t['status']!='active': raise HTTPException(403,'Test hali boshlanmagan')
    if not db.candidate(uid): raise HTTPException(403,'Avval ro‘yxatdan o‘ting')
    if db.submitted(x.code,uid): raise HTTPException(409,'Javob avval yuborilgan')
    key=json.loads(t['answer_key']); result=score(x.answers,key)
    try:
        db.save_submission(x.code,uid,x.answers,result)
    except db.IntegrityError:
        raise HTTPException(409,'Javob avval yuborilgan')
    return {'ok':True,'correct_numbers':result['correct'],'correct_count':len(result['correct']),'answers':x.answers,'answer_key':validate_key(key),'scoring_status':'Javoblar darhol tekshirildi. Rasch balli test yakunlangach hisoblanadi.'}
@app.middleware('http')
async def disable_webapp_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == '/' or request.url.path.endswith('.html'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

app.mount('/', StaticFiles(directory='app/static', html=True), name='webapp')

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=int(os.getenv('PORT','10000')))
