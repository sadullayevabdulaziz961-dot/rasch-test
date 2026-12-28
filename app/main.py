import os, asyncio, json, csv, io
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
from app import db
from app.scoring import score
from app.security import verify_init_data

TOKEN=os.getenv('BOT_TOKEN',''); WEBAPP_URL=os.getenv('WEBAPP_URL',''); ADMINS={int(x) for x in os.getenv('ADMIN_IDS','').split(',') if x.strip().isdigit()}
app=FastAPI(title='Biologiya MS test bot'); app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
bot=Bot(TOKEN) if TOKEN else None; dp=Dispatcher()
class Register(BaseModel): initData:str; full_name:str
class Submit(BaseModel): initData:str; code:str; answers:dict

def admin(uid): return uid in ADMINS
@dp.message(Command('myid'))
async def myid(m:Message): await m.answer(f'Sizning Telegram ID: {m.from_user.id}')
@dp.message(Command('start'))
async def start(m:Message):
    if admin(m.from_user.id): await m.answer('Admin panel. Buyruqlar: /newtest KOD Nomi | /activate KOD | /finish KOD | /setkey KOD (key JSONni keyingi xabarda yuboring) | /export KOD')
    else:
        kb=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text='Testni ochish',web_app=WebAppInfo(url=WEBAPP_URL))]] ,resize_keyboard=True) if WEBAPP_URL.startswith('https://') else None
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
    db.set_status(p[1],'closed'); await m.answer('Test yakunlandi.')
@dp.message(Command('setkey'))
async def setkey(m:Message):
    if not admin(m.from_user.id): return
    p=(m.text or '').split()
    if len(p)!=2: return await m.answer('Format: /setkey KOD, keyin to‘liq JSON yuboring.')
    await m.answer('Endi javob kalitini bitta JSON xabar sifatida yuboring. 1–43 savollar va 41–43 bandlari to‘liq bo‘lishi kerak.')
    dp.workflow_data['pending_key_'+str(m.from_user.id)]=p[1]
@dp.message(lambda m: m.from_user and admin(m.from_user.id) and m.text and m.text.lstrip().startswith('{'))
async def key_json(m:Message):
    code=dp.workflow_data.pop('pending_key_'+str(m.from_user.id),None)
    if not code: return
    try:
        k=json.loads(m.text)
        if set(map(str,range(1,41))) - set(k) or any(str(q) not in k or len(k[str(q)])!=n for q,n in [(41,3),(42,4),(43,3)]): raise ValueError('Savollar yoki yozma bandlar to‘liq emas.')
        for q in range(1,33):
            if str(k[str(q)]).upper() not in 'ABCD' or len(str(k[str(q)]))!=1: raise ValueError(f'{q}-savol kaliti A-D bo‘lishi kerak.')
        for q in range(33,36):
            if str(k[str(q)]).upper() not in 'ABCDEF' or len(str(k[str(q)]))!=1: raise ValueError(f'{q}-savol kaliti A-F bo‘lishi kerak.')
        db.set_key(code,k); await m.answer('Javob kaliti saqlandi.')
    except Exception as e: await m.answer(f'Kalit qabul qilinmadi: {e}')
@app.on_event('startup')
async def startup():
    db.init()
    if bot:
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
    u=verify_init_data(x.initData,TOKEN)
    if not u: raise HTTPException(401,'Telegram tasdiqlovi yaroqsiz')
    name=' '.join(x.full_name.split())
    if len(name)<5: raise HTTPException(422,'Ism-familiyani to‘liq kiriting')
    db.register(int(u['id']),name); return {'ok':True}
@app.post('/api/submit')
async def submit(x:Submit):
    u=verify_init_data(x.initData,TOKEN)
    if not u: raise HTTPException(401,'Telegram tasdiqlovi yaroqsiz')
    uid=int(u['id']); t=db.test(x.code)
    if not t or t['status']=='closed': raise HTTPException(410,'Test yakunlandi')
    if t['status']!='active': raise HTTPException(403,'Test hali boshlanmagan')
    if not db.candidate(uid): raise HTTPException(403,'Avval ro‘yxatdan o‘ting')
    if db.submitted(x.code,uid): raise HTTPException(409,'Javob avval yuborilgan')
    key=json.loads(t['answer_key']); result=score(x.answers,key)
    db.save_submission(x.code,uid,x.answers,result)
    return {'ok':True,'correct_numbers':result['correct'],'correct_count':len(result['correct'])}
app.mount('/', StaticFiles(directory='app/static', html=True), name='webapp')

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=int(os.getenv('PORT','10000')))
