import os, json, hmac, hashlib, time, sqlite3
from urllib.parse import parse_qsl
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN=os.getenv("BOT_TOKEN","").strip()
URL=(os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL", "")).rstrip("/")
DB=os.getenv("DB_PATH","jin_stars.db")
if not TOKEN or not URL.startswith("https://"):
    raise RuntimeError("Configure BOT_TOKEN et PUBLIC_URL HTTPS dans Render.")

app=FastAPI(title="JIN STARS")
app.mount("/static",StaticFiles(directory="static"),name="static")
bot=Bot(TOKEN)

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS players(
        user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
        coins INTEGER DEFAULT 0, level INTEGER DEFAULT 1, last_daily INTEGER DEFAULT 0)""")

def add_player(u):
    with connect() as c:
        c.execute("""INSERT INTO players(user_id,username,first_name) VALUES(?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name""",
        (u["id"],u.get("username",""),u.get("first_name","Joueur")))

def verify(data):
    v=dict(parse_qsl(data,keep_blank_values=True)); got=v.pop("hash",None)
    if not got: return None
    check="\n".join(f"{k}={x}" for k,x in sorted(v.items()))
    secret=hmac.new(b"WebAppData",TOKEN.encode(),hashlib.sha256).digest()
    expected=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(got,expected): return None
    try:
        if time.time()-int(v["auth_date"])>86400: return None
        return json.loads(v["user"])
    except Exception: return None

async def who(request):
    u=verify(request.headers.get("X-Telegram-Init-Data",""))
    if not u: raise HTTPException(401,"Ouvre le jeu depuis Telegram.")
    add_player(u); return u

async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):
    u=update.effective_user
    add_player({"id":u.id,"username":u.username or "","first_name":u.first_name})
    kb=InlineKeyboardMarkup([[InlineKeyboardButton("⭐ Ouvrir JIN STARS",web_app=WebAppInfo(url=URL+"/"))]])
    await update.message.reply_text("Bienvenue dans JIN STARS ! Joue, gagne des JIN COINS et découvre les cartes virtuelles. Les points n'ont aucune valeur monétaire.",reply_markup=kb)

@app.on_event("startup")
async def startup():
    init_db()
    a=Application.builder().token(TOKEN).updater(None).build()
    a.add_handler(CommandHandler("start",start))
    await a.initialize(); await a.start(); app.state.telegram=a
    await bot.set_webhook(URL+"/telegram-webhook")

@app.on_event("shutdown")
async def shutdown():
    a=getattr(app.state,"telegram",None)
    if a: await a.stop(); await a.shutdown()

@app.get("/")
async def home(): return FileResponse("static/index.html")

@app.post("/telegram-webhook")
async def webhook(req:Request):
    u=Update.de_json(await req.json(),bot)
    await app.state.telegram.process_update(u)
    return {"ok":True}

@app.get("/api/state")
async def state(req:Request):
    u=await who(req)
    with connect() as c:
        p=c.execute("SELECT * FROM players WHERE user_id=?",(u["id"],)).fetchone()
    return {"player":dict(p)}

@app.post("/api/daily")
async def daily(req:Request):
    u=await who(req); today=int(time.strftime("%Y%m%d",time.gmtime()))
    with connect() as c:
        p=c.execute("SELECT last_daily FROM players WHERE user_id=?",(u["id"],)).fetchone()
        if p["last_daily"]==today: return {"message":"Bonus déjà récupéré aujourd'hui."}
        c.execute("UPDATE players SET coins=coins+20,last_daily=?,level=1+(coins+20)/100 WHERE user_id=?",(today,u["id"]))
    return {"message":"+20 JIN COINS ajoutés !"}

@app.post("/api/play")
async def play(req:Request):
    u=await who(req); data=await req.json()
    if data.get("answer")!="STAR": return {"message":"Réponse incorrecte."}
    with connect() as c:
        c.execute("UPDATE players SET coins=coins+5,level=1+(coins+5)/100 WHERE user_id=?",(u["id"],))
    return {"message":"+5 JIN COINS ! Bonne réponse."}

@app.get("/api/cards")
async def cards(req:Request):
    await who(req)
    return {"cards":[
      {"emoji":"⭐","name":"Étoile de bronze","rarity":"Commune"},
      {"emoji":"🌙","name":"Lune d'argent","rarity":"Rare"},
      {"emoji":"☀️","name":"Soleil doré","rarity":"Épique"},
      {"emoji":"🌌","name":"Gardien de galaxie","rarity":"Légendaire"}],
      "info":"Cartes de démonstration, pas des NFT blockchain."}

@app.get("/api/leaderboard")
async def leaderboard(req:Request):
    await who(req)
    with connect() as c:
        rows=c.execute("SELECT first_name,coins,level FROM players ORDER BY coins DESC LIMIT 10").fetchall()
    return {"players":[dict(x) for x in rows]}
