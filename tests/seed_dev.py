"""Demo data for local work: python -m tests.seed_dev data/dev.db"""
import sys, time
from datetime import datetime, timedelta
from app.core import Core
from app.db import DB
from app.texts import TZ
now = [time.time()]
d = DB(sys.argv[1]); c = Core(d, lambda: now[0])
N = "Лука Петров,Аня Соколова,Марко Јовић,Илья Ким,Jovana Ilić,Саша Орлов,Nikola,Вера Лисина,Стефан,Катя Белова,Паша Громов,Мила,Дима Котов,Ana Kostić,Олег,Иван Рудь,Соня Мирная,Влад,Нина,Goran Babić,Александра Константинопольская".split(",")
for i, n in enumerate(N, 10): d.x("insert into users(id,name,username,dm,created) values(?,?,?,?,?)", i, n, f"u{i}" if i % 3 else "", int(i % 5 > 0), now[0])
d.x("insert into users(id,name,username,dm,admin,lang) values(1,'Максим','boss',1,1,'ru')")
def at(days, h): return (datetime.now(TZ).replace(hour=h, minute=0, second=0, microsecond=0) + timedelta(days=days)).timestamp()
def game(start, k, users, **o):
    g = c.create({"type": "practice", "title": "", "loc": 1, "start": start, "end": start + 7200, "seats": 16, "fee": 500, "ask": 4, "auto": 1, "repeat": 0} | o, 0)
    for u in users: now[0] += 1711; c.join(g, u)
    return g
t0 = time.time()
now[0] = t0 - 9 * 86400; p = game(at(-3, 19), 0, [1, 10, 11, 12]); now[0] = t0 - 86400; c.tick()
now[0] = t0 - 86400 * 1.5
a = game(t0 + 3.2 * 3600, 0, [10, 11, 12, 1, 13, 14, 15, 16, 17, 18, 19], seats=8, loc=2)
now[0] = t0 - 86400; game(at(1, 12), 0, range(10, 31), seats=20, type="tournament", title="Финал лиги", fee=1000)
game(at(4, 19), 0, range(12, 21)); game(at(8, 12), 0, range(10, 24), seats=24, type="tournament", fee=0); game(at(7, 19), 0, [14, 15], loc=2, seats=12)
now[0] = t0 - 60; c.tick()
for u in (10, 11, 13, 15, 16): c.confirm(c.mine(a, u)["id"], u)
for u, x, w in ((10, "Хочу поиграть в среду вечером, bgSpin 2 или рядом.", "ср, после 18:00"), (17, "Ищу спокойного партнёра, тренирую подачу.", ""), (1, "Свободен по утрам, до трёх побед", "пн")):
    d.x("insert into seeks(user,text,whenx,created) values(?,?,?,?)", u, x, w, now[0])
L = c.create({"type": "practice", "title": "", "loc": 1, "start": now[0] + 700, "end": now[0] + 7900, "seats": 12, "fee": 500, "ask": 4, "auto": 1, "repeat": 0}, 0)
for u in (1, 10, 11, 12, 13, 14, 15): c.join(L, u)
for e in d.all("select id from entries where game=?", L): c.confirm(e["id"])
now[0] += 720; c.d.x("update games set start=start-1500,\"end\"=\"end\"-1500 where id=?", L); now[0] = t0
c.agree(c.score(L, 1, 10, 3, 1), 10); c.agree(c.score(L, 11, 1, 3, 2), 1); c.agree(c.score(L, 12, 13, 0, 3), 13); c.score(L, 14, 15, 3, 1); c.score(L, 12, 1, 3, 0)
print("game", a, "live", L)
import asyncio
from app.news import News
asyncio.run(News(d, "data/news", "ttc_belgrade").pull(2))
from app.club import Club
asyncio.run(Club(d, "https://ttcb.up.railway.app").pull())
import math
pid = next(x["id"] for x in Club(d, "").get()["players"] if x["rank"] == 12)
for i in range(24): d.x("insert or ignore into ratings values(?,?,?,?)", pid, (datetime.now(TZ) - timedelta(days=24 - i)).strftime("%Y-%m-%d"), 240 + round(12 * math.sin(i / 3) + i), 14)
d.x("update users set club=? where id=10", pid)
