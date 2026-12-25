import asyncio, json, re
from app.bot import Bot
from app.core import Core
from app.db import DB
import time


def make():
    d = DB(":memory:"); c = Core(d); b = Bot(c, "T", "https://x.y", {"boss"}); b.name = "ttcb_bot"; calls = []
    async def api(m, **k):
        calls.append((m, k)); return {"ok": True, "result": {"message_id": 7}}
    b.api = api
    async def pic(m, card, **k):
        assert card[1]()[:2] == b"\xff\xd8" and len(re.sub("<[^>]+>", "", k["caption"])) <= 1024
        return await api(m, **k)
    b.pic = pic
    b.user({"id": 1, "first_name": "Boss", "username": "Boss"}, 1)
    g = c.create({"type": "practice", "title": "A<b>", "loc": 1, "start": time.time() + 90000, "end": time.time() + 97200, "seats": 1, "fee": 0, "ask": 4, "auto": 1, "repeat": 0}, 1)
    return d, c, b, calls, g


def q(uid, data, typ="private"): return {"callback_query": {"id": "9", "from": {"id": uid, "first_name": f"U{uid}"}, "data": data, "message": {"message_id": 3, "chat": {"id": 5, "type": typ}}}}


def test_buttons_and_post():
    d, c, b, calls, g = make(); run = asyncio.run
    run(b.on(q(2, f"j:{g}", "supergroup"))); assert calls[-1][1]["url"].endswith(f"?start=g{g}") and not c.mine(g, 2)
    run(b.on({"message": {"text": f"/start g{g}", "from": {"id": 2, "first_name": "U2"}, "chat": {"type": "private", "id": 2}}}))
    assert calls[-1][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"j:{g}"
    run(b.on(q(2, f"j:{g}", "supergroup"))); assert c.mine(g, 2)["state"] == "main"
    run(b.on(q(3, f"j:{g}"))); assert c.mine(g, 3)["state"] == "reserve"
    e = c.mine(g, 2)["id"]
    run(b.on(q(3, f"n:{e}"))); assert c.mine(g, 2)           # somebody else's button
    text, kb, _ = b.post(c.game(g)); assert "A&lt;b&gt;" in text and "Резерв" in text and kb["inline_keyboard"][0][0]["text"] == "В резерв"
    run(b.on(q(2, f"n:{e}"))); assert c.mine(g, 3)["state"] == "main"
    run(b.on({"message": {"text": "/here@ttcb_bot", "from": {"id": 2, "first_name": "U2"}, "chat": {"type": "supergroup", "id": -100}}})); assert not d.get("chat")
    run(b.on({"message": {"text": "/here", "from": {"id": 1, "first_name": "B", "username": "boss"}, "chat": {"type": "supergroup", "id": -100}}})); assert d.get("chat") == "-100"
    for r in d.all("select kb from outbox where kb!=''"): assert b.kb(json.loads(r["kb"]))["inline_keyboard"]


def test_long_post_and_cards():
    d, c, b, calls, g = make()
    c.edit(g, {**{k: c.game(g)[k] for k in ("type", "title", "loc", "start", "end", "fee", "ask", "auto", "repeat")}, "seats": 40})
    for i in range(100, 175):
        b.user({"id": i, "first_name": "Александра", "last_name": f"Константинопольская {i}"}, 1); c.join(g, i)
    text, _, _ = b.post(c.game(g)); assert len(re.sub("<[^>]+>", "", text)) < 1024 and "и ещё" in text
    m = d.one("select * from outbox where user=100"); assert "<b>A&lt;b&gt;," in m["html"] and json.loads(m["card"])["key"] == "joined"
    from app import cards
    from app.texts import T
    for k in cards.LOOK:
        for l in ("ru", "en", "sr"): assert cards.game_card(k, l, c.game(g))[1]()
    b.user({"id": 100, "first_name": "A", "language_code": "sr"}); assert d.val("select lang from users where id=100") == "sr"
    b.user({"id": 100, "first_name": "A"}); assert d.val("select lang from users where id=100") == "sr"


def test_upload_once():
    import httpx
    from app import cards
    d, c, _, _, g = make(); b = Bot(c, "T", "https://x.y", set()); seen = []

    def srv(r):
        seen.append((r.url.path, r.headers["content-type"][:20], r.read()))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1, "photo": [{"file_id": "a"}, {"file_id": "BIG"}]}})
    b.h = httpx.AsyncClient(transport=httpx.MockTransport(srv))
    for m, k in (("sendPhoto", {}), ("sendPhoto", {}), ("editMessageMedia", {"message_id": 1})):
        assert asyncio.run(b.pic(m, cards.hello_card("ru"), chat_id=5, caption="<b>Привет</b>", parse_mode="HTML", reply_markup={"inline_keyboard": []}, **k))["ok"]
    assert "multipart" in seen[0][1] and b"attach://p" in seen[0][2] and "Привет".encode() in seen[0][2] and b"\xff\xd8" in seen[0][2]
    assert "json" in seen[1][1] and json.loads(seen[1][2])["photo"] == "BIG"
    assert json.loads(seen[2][2])["media"]["media"] == "BIG" and "caption" not in json.loads(seen[2][2])
