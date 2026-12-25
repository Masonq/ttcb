"""HTTP API for the mini app. Every request carries Telegram initData, checked on each call."""
import asyncio
import hashlib
import hmac
import json
import logging
import mimetypes
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import cards
from .bot import Bot
from .club import Club
from .play import Play
from .core import Core, Err
from .db import DB
from .news import News
from .texts import loc
from .week import Week

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)   # its request log would print the token

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
TOKEN = os.getenv("BOT_TOKEN", "").strip()
DEV = os.getenv("TTCB_DEV") == "1" and not TOKEN       # local tests only, never with a real bot
OWNERS = {x.strip().lstrip("@").lower() for x in os.getenv("OWNERS", "").split(",") if x.strip()}
if not TOKEN and not DEV:
    raise SystemExit("BOT_TOKEN is not set")

core = Core(DB(os.getenv("TTCB_DB", str(ROOT / "data" / "ttcb.db"))))
d = core.d
news = News(d, os.getenv("TTCB_NEWS", str(ROOT / "data" / "news")), os.getenv("CHANNEL", "ttc_belgrade"))
club = Club(d, os.getenv("CLUB_SITE", "https://ttcb.up.railway.app"))
play = Play(core, club)
week = Week(core, club)
bot = Bot(core, TOKEN or "dev", os.getenv("APP_URL", "http://localhost").rstrip("/"), OWNERS)
bot.week = week


@asynccontextmanager
async def life(_):
    jobs = [asyncio.create_task(bot.clock())]
    if TOKEN:
        jobs += [asyncio.create_task(x()) for x in (bot.poll, bot.deliver, bot.posts, news.run, club.run)]
    yield
    for j in jobs:
        j.cancel()


app = FastAPI(lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(Err)
async def on_err(_, e):
    return JSONResponse({"error": str(e)}, 404 if str(e) == "not_found" else 409)


# ---------- who is calling
def verify(raw, token=TOKEN, max_age=86400 * 2):
    p = dict(parse_qsl(raw, keep_blank_values=True))
    got = p.pop("hash", "")
    key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    want = hmac.new(key, "\n".join(f"{k}={p[k]}" for k in sorted(p)).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(want, got) or time.time() - int(p.get("auth_date", 0)) > max_age:
        return None
    return json.loads(p["user"])


HITS = {}


def calm(uid):
    """No more than 60 changes a minute from one person."""
    now = time.monotonic()
    if len(HITS) > 2000:
        HITS.clear()
    h = HITS[uid] = [x for x in HITS.get(uid, ()) if x > now - 60]
    if len(h) >= 60:
        raise Err("often")
    h.append(now)


async def me(req: Request, x_init: str = Header("", alias="X-Init"), x_dev: str = Header("", alias="X-Dev")):
    if DEV and x_dev:
        f = json.loads(x_dev)
    else:
        try:
            f = verify(x_init) if TOKEN and x_init else None
        except (ValueError, KeyError):
            f = None
    if not f:
        raise HTTPException(401, "auth")
    if req.method != "GET" and not DEV:
        calm(f["id"])
    u = bot.user(f, 1 if f.get("allows_write_to_pm") else None)
    return u


async def admin(u=Depends(me)):
    if not u["admin"]:
        raise HTTPException(403, "admin")
    return u


async def owner(u=Depends(admin)):
    if not is_owner(u):
        raise HTTPException(403, "owner")
    return u


def is_owner(u):
    return bot.is_owner(u["id"])


# ---------- shapes for the app
def short(g, uid):
    e = core.mine(g["id"], uid)
    pos = 0
    if e and e["state"] == "reserve":
        pos = [x["user"] for x in core.people(g["id"], "reserve")].index(uid) + 1
    return {"id": g["id"], "type": g["type"], "title": g["title"], "start": g["start"], "end": g["end"], "seats": g["seats"], "fee": g["fee"], "ask": g["ask"], "auto": g["auto"], "offer": g["offer"],
            "repeat": g["repeat"], "status": g["status"], "asked": g["asked"], "deadline": g["deadline"] or core.ask_at(g) + 3600,
            "loc": {"id": g["loc"], "name": g["loc_name"], "addr": g["loc_addr"], "map": g["loc_map"]},
            "k": d.val("select count(*) from entries where game=? and state='main'", g["id"]),
            "r": d.val("select count(*) from entries where game=? and state='reserve'", g["id"]),
            "me": e and {"id": e["id"], "state": e["state"], "confirm": e["confirm"], "offer": e["offer"], "late": e["late"], "pos": pos, "ts": e["ts"]}}


GQ = "select g.*,l.name loc_name,l.address loc_addr,l.map loc_map from games g join locations l on l.id=g.loc "


def person(e, u):
    p = {"id": e["id"], "name": e["name"], "photo": e["photo"], "ts": e["ts"], "confirm": e["confirm"], "offer": bool(e["offer"]), "me": e["user"] == u["id"], "hue": e["user"] % 6, "guest": e["user"] < 0}
    if u["admin"]:
        p |= {"paid": e["paid"], "came": e["came"], "late": e["late"], "username": e["username"], "dm": e["dm"]}
    return p


MQ = "select m.*,x.name an,x.photo ap,y.name bn,y.photo bp,g.start,g.title from matches m join users x on x.id=m.a join users y on y.id=m.b join games g on g.id=m.game "


def match(m, uid):
    """The reader's own match is always shown from their side."""
    l, r = ("b", "a") if m["b"] == uid else ("a", "b")
    side = lambda k: {"name": m[k + "n"], "photo": m[k + "p"], "hue": m[k] % 6, "me": m[k] == uid, "s": m["s" + k]}
    return {"id": m["id"], "l": l, "game": m["game"], "start": m["start"], "a": side(l), "b": side(r), "flip": l == "b", "state": m["state"], "ask": m["turn"] == uid, "mine": m["by"] == uid and not m["round"], "until": m["until"]}


def table_plan(g, uid):
    """The current round: who plays whom and at which table, and who rests."""
    rs = d.all("select r.*,x.name an,x.photo ap,y.name bn,y.photo bp from rounds r join users x on x.id=r.a join users y on y.id=r.b where r.game=? and r.n=(select max(n) from rounds where game=?) order by r.tbl", g["id"], g["id"])
    if not rs or core.now() >= g["end"]:
        return None
    ids = {e["user"]: e["id"] for e in core.people(g["id"], "main")}

    def side(r, k):
        return {"id": ids.get(r[k], 0), "name": r[k + "n"], "photo": r[k + "p"], "hue": r[k] % 6, "me": r[k] == uid}
    busy = {u for r in rs for u in (r["a"], r["b"])}
    rest = [e for e in core.people(g["id"], "main") if e["user"] not in busy and e["came"] != 0]
    return {"n": rs[0]["n"], "tables": [{"t": r["tbl"], "a": side(r, "b" if r["b"] == uid else "a"), "b": side(r, "a" if r["b"] == uid else "b")} for r in rs],
            "rest": [{"name": e["name"], "me": e["user"] == uid} for e in rest]}


def full(gid, u):
    g = core.game(gid)
    ms = [match(m, u["id"]) for m in d.all(MQ + "where m.game=? and m.state!='off' order by m.id desc", gid)] if g["type"] == "practice" and g["start"] <= core.now() else None
    return short(g, u["id"]) | {"matches": ms, "can": core.can_score(g), "deal": play.can_deal(g), "round": table_plan(g, u["id"]) if g["type"] == "practice" else None, "list": [person(e, u) for e in core.people(gid, "main")], "res": [person(e, u) for e in core.people(gid, "reserve")]}


def seeks(u):
    out, today = [], loc(core.now()).date().isoformat()
    for s in d.all("select s.*,u.name,u.username,u.photo,l.name loc_name from seeks s join users u on u.id=s.user left join locations l on l.id=s.loc where s.active=1 and s.created>? order by s.id desc limit 60", core.now() - 14 * 86400):
        days = [x for x in s["days"].split(",") if x >= today]
        if s["days"] and not days:      # every chosen day has passed
            continue
        said = d.val("select 1 from replies where seek=? and user=?", s["id"], u["id"])
        out.append({"id": s["id"], "name": s["name"], "photo": s["photo"], "text": s["text"], "when": s["whenx"], "days": days, "parts": s["parts"], "level": s["level"], "loc": s["loc_name"] or "", "created": s["created"], "mine": s["user"] == u["id"], "hue": s["user"] % 6,
                    "said": bool(said), "username": s["username"] if said else "", "n": d.val("select count(*) from replies where seek=?", s["id"])})
    return out


@app.get("/api/boot")
async def boot(u=Depends(me)):
    now, uid = core.now(), u["id"]
    past = d.all(GQ + "join entries e on e.game=g.id where e.user=? and e.state='main' and g.status='done' order by g.start desc limit 30", uid)
    return {"now": now, "bot": bot.name, "user": {k: u[k] for k in ("id", "name", "photo", "lang", "dm", "n_remind", "remind_h", "n_new", "anim", "admin")} | play.stats(uid) | play.record(uid) | {"club": play.line(uid), "awards": play.awards(uid)} | {"owner": is_owner(u)},
            "games": [short(g, uid) for g in d.all(GQ + "where g.status='open' and g.\"end\">? order by g.start", now)],
            "past": [short(g, uid) for g in past], "seeks": seeks(u),
            "matches": [match(m, uid) for m in d.all(MQ + "where ? in (m.a,m.b) and m.state!='off' order by (m.turn is ?) desc,m.id desc limit 40", uid, uid)],
            "locs": [dict(x) for x in d.all("select id,name,address addr,map,active from locations order by sort,id") if x["active"] or u["admin"]],
            "news": news.list(u["lang"]),
            "unread": d.val("select count(*) from outbox where user=? and created>?", uid, u["seen"]),
            "chat": bool(d.get("chat")), "digest": d.get("digest", "1") == "1" if u["admin"] else None}


@app.get("/api/games/{gid}")
async def one(gid: int, u=Depends(me)):
    return full(gid, u)


class Score(BaseModel):
    rival: int = 0        # sign-up id of the other player
    me: int = Field(ge=0, le=9)
    his: int = Field(ge=0, le=9)


@app.post("/api/games/{gid}/score")
async def new_score(gid: int, b: Score, u=Depends(me)):
    e = d.one("select user from entries where id=? and game=? and state='main'", b.rival, gid)
    if not e:
        raise Err("not_in")
    core.score(gid, u["id"], e["user"], b.me, b.his)
    return full(gid, u)


@app.get("/api/matches/{mid}")
async def one_match(mid: int, u=Depends(me)):
    core.match(mid)
    return match(d.one(MQ + "where m.id=?", mid), u["id"])


@app.post("/api/matches/{mid}/{act}")
async def answer(mid: int, act: str, b: Score | None = None, u=Depends(me)):
    gid = core.match(mid)["game"]
    if act == "yes":
        core.agree(mid, u["id"])
    elif act == "no":
        core.disagree(mid, u["id"], tell=False)      # the app opens the score screen itself
    elif act == "off":
        core.withdraw(mid, u["id"])
    elif act == "score" and b:
        core.counter(mid, u["id"], b.me, b.his)
    else:
        raise HTTPException(404)
    return full(gid, u)


class Result(BaseModel):
    a: int = Field(ge=0, le=9)
    b: int = Field(ge=0, le=9)


@app.post("/api/admin/matches/{mid}")
async def set_score(mid: int, b: Result, u=Depends(admin)):
    gid = core.match(mid)["game"]
    core.set_score(mid, b.a, b.b)
    return full(gid, u)


@app.delete("/api/admin/matches/{mid}")
async def drop_score(mid: int, u=Depends(admin)):
    gid = core.match(mid)["game"]
    core.drop_score(mid)
    return full(gid, u)


class Deal(BaseModel):
    tables: int = Field(ge=1, le=20)


@app.post("/api/admin/games/{gid}/round")
async def deal(gid: int, b: Deal, u=Depends(admin)):
    play.deal(gid, b.tables)
    return full(gid, u)


@app.delete("/api/admin/games/{gid}/round")
async def undo_round(gid: int, u=Depends(admin)):
    play.undo(gid)
    return full(gid, u)


# ---------- the card of a player
@app.get("/api/player/{ref}")
async def player(ref: str, u=Depends(me)):
    uid = play.find(ref, u["id"])
    x = d.one("select * from users where id=?", uid)
    ms = [match(m, uid) for m in d.all(MQ + "where ? in (m.a,m.b) and m.state='ok' order by m.id desc limit 8", uid)]
    vs = [match(m, u["id"]) for m in d.all(MQ + "where m.state='ok' and ((m.a=? and m.b=?) or (m.a=? and m.b=?)) order by m.id desc limit 30", uid, u["id"], u["id"], uid)] if uid != u["id"] else []
    won = sum(m["a"]["s"] > m["b"]["s"] for m in vs)
    return {"name": x["name"], "photo": x["photo"], "hue": uid % 6, "me": uid == u["id"], "since": x["created"], **play.stats(uid), **play.record(uid), "club": play.line(uid), "awards": play.awards(uid),
            "form": [int(m["a"]["s"] > m["b"]["s"]) for m in ms], "vs": {"won": won, "lost": len(vs) - won, "list": vs[:10]}}


# ---------- a picture of the result for Telegram stories: the address carries a signature, so results cannot be walked through by number
def sign(s):
    return hmac.new((TOKEN or "dev").encode(), ("story:" + s).encode(), hashlib.sha256).hexdigest()[:24]


@app.get("/api/story/{mid}")
async def story(mid: int, u=Depends(me)):
    m = core.match(mid)
    if m["state"] != "ok" or u["id"] not in (m["a"], m["b"]):
        raise Err("not_found")
    s = f"{mid}{'a' if u['id'] == m['a'] else 'b'}-{u['lang'] if u['lang'] in ('ru', 'en', 'sr') else 'en'}-{m['sa']}{m['sb']}"
    return {"url": f"/c/{s}-{sign(s)}.jpg"}


@app.get("/c/{name}.jpg")
async def story_pic(name: str):
    s, _, sig = name.rpartition("-")
    x = re.fullmatch(r"(\d+)([ab])-(ru|en|sr)-\d\d", s)
    if not x or not hmac.compare_digest(sig, sign(s)):
        return Response(status_code=404)
    m = d.one("select m.*,x.name an,y.name bn,g.start,l.name place from matches m join users x on x.id=m.a join users y on y.id=m.b join games g on g.id=m.game join locations l on l.id=g.loc where m.id=? and m.state='ok'", int(x[1]))
    if not m:
        return Response(status_code=404)
    p, q = ("a", "b") if x[2] == "a" else ("b", "a")
    pic = await asyncio.to_thread(cards.paint_story, x[3], m[p + "n"], m[q + "n"], m["s" + p], m["s" + q], m["start"], m["place"], bot.name or "")
    return Response(pic, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


class Claim(BaseModel):
    pid: str = Field("", max_length=40)


@app.post("/api/me/club")
async def claim(b: Claim, u=Depends(me)):
    play.claim(u["id"], b.pid or None)
    return {"club": play.line(u["id"])}


class Digest(BaseModel):
    on: bool


@app.post("/api/admin/digest")
async def set_digest(b: Digest, _=Depends(admin)):
    d.put("digest", int(b.on))
    return {"on": b.on}


@app.post("/api/admin/digest/preview")
async def preview_digest(u=Depends(admin)):
    """The same message, only to the organiser who asks."""
    if not u["dm"]:
        raise Err("nodm")
    if not week.build():
        raise Err("empty")
    if not await bot.digest(u["id"]):
        raise Err("net")
    return {"ok": 1}


@app.get("/api/admin/cash")
async def cash(_=Depends(admin)):
    return play.cash()


@app.post("/api/admin/cash/{eid}")
async def pay(eid: int, _=Depends(admin)):
    """One debt, or every debt of the same person."""
    e = d.one("select user from entries where id=?", eid)
    if not e:
        raise Err("not_found")
    d.x("update entries set paid=1 where user=? and state='main' and paid=0 and coalesce(came,1)=1 and game in (select id from games where status='done' and fee>0)", e["user"])
    return play.cash()


@app.post("/api/games/{gid}/{act}")
async def act(gid: int, act: str, u=Depends(me)):
    if act == "join":
        core.join(gid, u["id"])
    elif act == "leave":
        core.leave(gid, u["id"])
    elif act == "confirm":
        e = core.mine(gid, u["id"])
        if not e:
            raise Err("not_in")
        core.confirm(e["id"], u["id"])
    else:
        raise HTTPException(404)
    return full(gid, u)


class Me(BaseModel):
    n_remind: bool | None = None
    n_new: bool | None = None
    anim: bool | None = None      # empty: as the phone itself is set
    remind_h: int | None = Field(None, ge=1, le=6)
    dm: bool | None = None


@app.post("/api/me")
async def set_me(b: Me, u=Depends(me)):
    for k in ("n_remind", "n_new", "remind_h", "anim"):
        if getattr(b, k) is not None:
            d.x(f"update users set {k}=? where id=?", int(getattr(b, k)), u["id"])
    if b.dm:      # the player has just allowed messages in Telegram's own dialog; a refusal there resets it on the first 403
        d.x("update users set dm=1 where id=?", u["id"])
    return {"ok": 1}


@app.get("/api/inbox")
async def inbox(u=Depends(me)):
    rows = d.all("select id,text,created,admin,entry,match,card from outbox where user=? order by id desc limit 80", u["id"])
    for r in rows:
        e, m, c = r.pop("entry"), r.pop("match"), r.pop("card")
        r["live"] = r["mid"] = None
        duel = json.loads(c).get("duel") if c else None
        r["duel"] = duel
        if m:
            x = d.one("select turn,state from matches where id=?", m)
            last = d.val("select max(id) from outbox where user=? and match=?", u["id"], m)
            if x and last == r["id"] and (x["turn"] == u["id"] or x["state"] == "dispute" and u["admin"]):
                r["mid"], r["ask"] = m, x["state"]
        if e:
            x = d.one("select e.game from entries e join games g on g.id=e.game where e.id=? and e.state='main' and e.confirm='wait' and g.status='open' and g.start>?", e, core.now())
            last = d.val("select max(id) from outbox where user=? and entry=?", u["id"], e)
            r["live"] = x["game"] if x and last == r["id"] else None
    d.x("update users set seen=? where id=?", core.now(), u["id"])
    return rows


# ---------- rating and tournaments from the club's site
@app.get("/api/club")
async def get_club(_=Depends(me)):
    return club.get()


@app.get("/api/club/{tid}")
async def get_tour(tid: str, _=Depends(me)):
    t = await club.roster(tid)
    if not t:
        raise Err("not_found")
    return t


# ---------- looking for a partner
class Seek(BaseModel):
    text: str = Field("", max_length=300)
    days: list[date] = Field([], max_length=14)
    parts: list[Literal["m", "d", "e"]] = Field([], max_length=3)
    level: Literal["", "1", "2", "3"] = ""
    loc: int | None = None
    chat: bool = False      # also to the club chat, by the author's own choice


@app.post("/api/seeks")
async def add_seek(b: Seek, u=Depends(me)):
    if d.val("select count(*) from seeks where user=? and active=1 and created>?", u["id"], core.now() - 14 * 86400) >= 3:
        raise Err("too_many")
    if b.chat and d.val("select count(*) from seeks where user=? and chat=1 and created>?", u["id"], core.now() - 86400) >= 3:
        raise Err("many_chat")      # deleting and posting again must not flood the club chat
    if b.loc and not d.val("select 1 from locations where id=? and active=1", b.loc):
        raise Err("not_found")
    d.x("insert into seeks(user,text,days,parts,level,loc,created,chat,dirty) values(?,?,?,?,?,?,?,?,?)", u["id"], b.text.strip(),
        ",".join(sorted({x.isoformat() for x in b.days})), "".join(x for x in "mde" if x in b.parts), b.level, b.loc, core.now(), int(b.chat), int(b.chat and bool(d.get("chat"))))
    return seeks(u)


@app.delete("/api/seeks/{sid}")
async def del_seek(sid: int, u=Depends(me)):
    d.x("update seeks set active=0,dirty=1 where id=? and (user=? or ?)", sid, u["id"], u["admin"])
    return seeks(u)


@app.post("/api/seeks/{sid}/reply")
async def reply(sid: int, u=Depends(me)):
    try:
        core.reply(sid, u["id"])
    except Err:
        raise Err("not_found") from None
    return seeks(u)


# ---------- organiser
class Game(BaseModel):
    type: str = Field(pattern="^(practice|tournament)$")
    title: str = Field("", max_length=40)
    loc: int
    start: float
    end: float
    seats: int = Field(ge=2, le=40)
    fee: int = Field(ge=0, le=20000)
    ask: int = Field(ge=2, le=12)
    offer: int = Field(20, ge=5, le=60)
    auto: bool = True
    repeat: bool = False

    def row(self):
        if not d.val("select 1 from locations where id=?", self.loc):
            raise Err("not_found")
        return self.model_dump() | {"title": self.title.strip(), "auto": int(self.auto), "repeat": int(self.repeat)}


@app.post("/api/admin/games")
async def new_game(b: Game, u=Depends(admin)):
    return {"id": core.create(b.row(), u["id"])}


@app.put("/api/admin/games/{gid}")
async def edit_game(gid: int, b: Game, u=Depends(admin)):
    core.edit(gid, b.row())
    return full(gid, u)


@app.delete("/api/admin/games/{gid}")
async def cancel_game(gid: int, u=Depends(admin)):
    core.cancel(gid)
    return {"ok": 1}


class Guest(BaseModel):
    name: str = Field(min_length=1, max_length=40)


@app.post("/api/admin/games/{gid}/guest")
async def guest(gid: int, b: Guest, u=Depends(admin)):
    core.guest(gid, b.name.strip() or "Гость")
    return full(gid, u)


class Entry(BaseModel):
    do: str
    instead: int | None = None


@app.post("/api/admin/entries/{eid}")
async def entry(eid: int, b: Entry, u=Depends(admin)):
    e = d.one("select * from entries where id=?", eid)
    if not e or e["state"] == "out":
        raise Err("not_found")
    if b.do == "promote":
        core.promote(eid, b.instead, u["id"])
    elif b.do == "remove":
        core.leave(e["game"], e["user"], True)
    elif b.do == "confirm":
        core.confirm(eid)
    elif b.do == "paid":
        d.x("update entries set paid=1-paid where id=?", eid)
    elif b.do == "came":
        d.x("update entries set came=case when came=0 then 1 else 0 end where id=?", eid)
    else:
        raise HTTPException(400)
    return full(e["game"], u)


class Loc(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    addr: str = Field("", max_length=80)
    map: str = Field("", max_length=400, pattern=r"^(https://.*)?$")
    active: bool = True


@app.post("/api/admin/locs")
async def add_loc(b: Loc, u=Depends(admin)):
    d.x("insert into locations(name,address,map,active,sort) values(?,?,?,?,99)", b.name.strip(), b.addr.strip(), b.map or _map(b), int(b.active))
    return {"ok": 1}


@app.put("/api/admin/locs/{lid}")
async def set_loc(lid: int, b: Loc, u=Depends(admin)):
    d.x("update locations set name=?,address=?,map=?,active=? where id=?", b.name.strip(), b.addr.strip(), b.map or _map(b), int(b.active), lid)
    d.x("update games set dirty=1 where loc=? and status='open'", lid)
    return {"ok": 1}


def _map(b):
    from urllib.parse import quote
    return "https://www.google.com/maps/search/?api=1&query=" + quote(f"{b.name} {b.addr} Beograd")


@app.get("/api/admin/people")
async def people(u=Depends(admin)):
    names = {p["id"]: p["name"] for p in club.get()["players"]}
    rows = d.all("select u.id,u.club,u.name,u.username,u.photo,u.dm,u.admin,u.id%6 hue,(select count(*) from entries e join games g on g.id=e.game where e.user=u.id and e.state='main' and g.status='done' and coalesce(e.came,1)=1) games,"
                 "(select count(*) from entries e where e.user=u.id and (e.came=0 or e.why in ('late','expired'))) miss from users u where u.id>0 order by games desc,u.name")
    return [{**r, "club": r["club"] and names.get(r["club"], "?")} for r in rows]


@app.delete("/api/admin/people/{uid}/club")
async def unlink(uid: int, u=Depends(admin)):
    """Somebody has taken another player's line of the rating by mistake or as a joke."""
    d.x("update users set club=null where id=?", uid)
    return await people(u)


@app.post("/api/admin/people/{uid}/admin")
async def role(uid: int, u=Depends(owner)):
    x = d.one("select * from users where id=? and id>0", uid)
    if not x or is_owner(x):
        raise Err("self")
    d.x("update users set admin=? where id=?", 1 - x["admin"], uid)
    if not x["admin"]:
        core.say(uid, "made", [[["b_open", "open:0"]]])
    return await people(u)


def staff():
    return {"admins": [{**x, "owner": is_owner(x)} for x in d.all("select id,name,username,photo,dm,id%6 hue from users where admin=1 order by created")],
            "wait": [x["username"] for x in d.all("select username from invites order by created")]}


@app.get("/api/admin/staff")
async def get_staff(u=Depends(admin)):
    return staff()


class Nick(BaseModel):
    username: str = Field(max_length=80)


@app.post("/api/admin/staff")
async def add_staff(b: Nick, u=Depends(owner)):
    m = re.fullmatch(r"(?:https?://)?(?:t\.me/|@)?([A-Za-z]\w{3,31})/?", b.username.strip())
    if not m:
        raise Err("nick")
    nick = m[1].lower()
    x = d.one("select * from users where lower(username)=? and id>0", nick)
    if x and x["admin"]:
        raise Err("already_admin")
    if x:
        await role(x["id"], u)
    else:      # not seen yet: becomes an admin on the first contact with the bot
        d.x("insert or ignore into invites values(?,?)", nick, core.now())
    return staff()


@app.delete("/api/admin/staff/{nick}")
async def del_invite(nick: str, u=Depends(owner)):
    d.x("delete from invites where username=?", nick.lower())
    return staff()


# ---------- the page itself
def build():
    h = hashlib.sha256()
    for f in sorted(WEB.rglob("*")):
        if f.is_file():
            h.update(f.read_bytes())
    return h.hexdigest()[:10]


BUILD = build()
PAGE = (WEB / "index.html").read_text()     # kept in memory: an update replaces the files a few seconds before the restart
FILES = {f.relative_to(WEB).as_posix(): (f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
         for f in WEB.rglob("*") if f.is_file() and f.name != "index.html"}


@app.get("/api/version")
async def version():
    return {"v": BUILD}


@app.api_route("/", methods=["GET", "HEAD"])
async def index(_: Request):
    s = PAGE.replace("__V__", BUILD).replace("__BOT__", bot.name or "")
    return HTMLResponse(s, headers={"Cache-Control": "no-store"})


class Assets(StaticFiles):
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return r


app.mount("/n", Assets(directory=news.dir), name="n")


@app.api_route("/s/{path:path}", methods=["GET", "HEAD"])
async def asset(path: str, v: str = ""):
    if path not in FILES:
        return Response(status_code=404)
    if v and v != BUILD:     # a page of another release: never mix the two, load the page again
        body, kind = (b"setTimeout(()=>location.reload(),400)", "text/javascript") if path.endswith(".js") else FILES[path]
        return Response(body, media_type=kind, headers={"Cache-Control": "no-store"})
    body, kind = FILES[path]
    return Response(body, media_type=kind, headers={"Cache-Control": "public, max-age=31536000, immutable" if v else "no-cache"})
