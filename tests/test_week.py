import asyncio, re
from datetime import datetime
from app import cards
from app.club import Club
from app.texts import TZ
from app.week import Week
from tests.test_bot import make as mk, q
from tests.test_api import ADM, H, c  # noqa: F401
from app import main as m


def at(*a): return datetime(*a, tzinfo=TZ).timestamp()


def test_week():
    d, k, b, calls, g = mk(); now = [at(2026, 12, 21, 10)]; k.now = lambda: now[0]; w = b.week = Week(k, Club(d, "https://s")); d.x("update games set status='cancelled',dirty=0")
    for i in range(2, 8): d.x("insert into users(id,name,dm) values(?,?,1)", i, f"P{i}<b>")
    assert w.build() is None
    gs = []
    for day in (22, 25):
        s = at(2026, 12, day, 19); x = k.create({"type": "practice", "title": "", "loc": 1, "start": s, "end": s + 7200, "seats": 8, "fee": 0, "ask": 4, "auto": 1, "repeat": 0}, 1); gs.append(x)
        for u in ((2, 3, 4) if day == 22 else (2, 5)): k.join(x, u)
        d.x("update games set status='done',dirty=0 where id=?", x)
    for i, (p, r, a, z) in enumerate(((2, 3, 3, 0), (2, 4, 3, 1), (2, 5, 3, 2), (3, 4, 2, 3))): d.x("insert into matches(game,a,b,sa,sb,state,done) values(?,?,?,?,?,'ok',?)", gs[0], p, r, a, z, i)
    d.put("club", '{"ts":1,"players":[],"tours":[{"id":"t","name":"Cup","day":"2026-12-26","done":true,"top":[{"name":"Zed"}]},{"id":"o","name":"Old","day":"2026-12-20","done":true,"top":[{"name":"Old"}]}]}')
    now[0] = at(2026, 12, 27, 18, 59); assert w.due() is None; now[0] += 120; assert w.due() == "2026-52"
    text, n = w.build(); assert n[:3] == (2, 4, 4) and n[3] == ("игры", "игрока", "матча")
    for x in ("21 дек – 27 дек", "Cup: <b>Zed</b>", "играли: <b>P2&lt;b&gt;</b>, 2 игры", "побед: <b>P2&lt;b&gt;</b>, 3", "3 победы подряд", "Матч недели"): assert x in text, (x, text)
    assert "Old" not in text and cards.week_card(*n)[1]()[:2] == b"\xff\xd8"
    d.put("chat", -5); asyncio.run(b.weekly("-5")); assert calls[-1][0] == "sendPhoto" and calls[-1][1]["chat_id"] == -5; z = len(calls)
    asyncio.run(b.weekly("-5")); assert len(calls) == z
    now[0] += 7 * 86400; d.put("digest", 0); assert w.due() is None


def test_look_in_chat():
    d, k, b, calls, g = mk(); d.put("chat", -5); d.x("update games set dirty=0"); b.user({"id": 2, "first_name": "Ana", "last_name": "K"}, 1)
    d.x("insert into seeks(user,text,days,parts,level,loc,created,chat,dirty) values(2,'a<b','','e','2',1,?,1,1)", k.now()); d.x("insert into seeks(user,text,created,chat,dirty) values(2,'old',?,null,0)", k.now())
    go = lambda: asyncio.run(b.looks("-5")); go(); s = [x for x in calls if x[0] == "sendPhoto"]; assert len(s) == 1 and "Любой день, вечером" in s[0][1]["caption"] and "a&lt;b" in s[0][1]["caption"]
    assert s[0][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "s:1"; d.x("update outbox set sent=1")
    asyncio.run(b.on(q(2, "s:1", "supergroup"))); assert "ваша" in calls[-1][1]["text"] or "own" in calls[-1][1]["text"]
    for _ in range(2): asyncio.run(b.on(q(9, "s:1", "supergroup")))
    o = d.all("select * from outbox where sent=0"); assert len(o) == 1 and o[0]["user"] == 2 and "tg://user?id=9" in o[0]["html"]
    go(); assert calls[-1][0] == "editMessageCaption" and "Откликнулись: 1" in calls[-1][1]["caption"]
    d.x("update seeks set created=created-15*86400 where id=1"); go(); assert "закрыта" in calls[-1][1]["caption"] and not calls[-1][1]["reply_markup"]["inline_keyboard"]
    n = len(calls); go(); assert len(calls) == n
    asyncio.run(b.on(q(9, "s:1", "supergroup"))); assert calls[-1][1]["show_alert"]


def test_api(c):
    m.d.put("chat", -7)
    try:
        c.post("/api/seeks", headers=H(91), json={"text": "chat one", "chat": True}); c.post("/api/seeks", headers=H(91), json={"text": "app only"})
        assert [x["dirty"] for x in m.d.all("select dirty from seeks where user=91 order by id")] == [1, 0]
        sid = m.d.val("select min(id) from seeks where user=91"); assert c.post(f"/api/seeks/{sid}/reply", headers=H(92)).status_code == 200 and c.post(f"/api/seeks/{sid}/reply", headers=H(91)).status_code == 404
        assert c.post("/api/admin/digest", headers=H(91), json={"on": False}).status_code == 403; c.post("/api/admin/digest", headers=ADM, json={"on": False}); assert c.get("/api/boot", headers=ADM).json()["digest"] is False
    finally: m.d.x("delete from kv where k in ('chat','digest')")
