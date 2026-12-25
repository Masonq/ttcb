import asyncio, json
from app.bot import Bot
from app.core import Core
from app.db import DB
import time


def make():
    d = DB(":memory:"); c = Core(d); b = Bot(c, "T", "https://x.y", {"boss"}); b.name = "ttcb_bot"; calls = []
    async def api(m, **k):
        calls.append((m, k)); return {"ok": True, "result": {"message_id": 7}}
    b.api = api
    b.user({"id": 1, "first_name": "Boss", "username": "Boss"}, 1)
    g = c.create({"type": "practice", "title": "A<b>", "loc": 1, "start": time.time() + 90000, "seats": 1, "fee": 0, "ask": 4, "auto": 1, "repeat": 0}, 1)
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
    text, kb = b.post(c.game(g)); assert "A&lt;b&gt;" in text and "Резерв" in text and kb["inline_keyboard"][0][0]["text"] == "В резерв"
    run(b.on(q(2, f"n:{e}"))); assert c.mine(g, 3)["state"] == "main"
    run(b.on({"message": {"text": "/here@ttcb_bot", "from": {"id": 2, "first_name": "U2"}, "chat": {"type": "supergroup", "id": -100}}})); assert not d.get("chat")
    run(b.on({"message": {"text": "/here", "from": {"id": 1, "first_name": "B", "username": "boss"}, "chat": {"type": "supergroup", "id": -100}}})); assert d.get("chat") == "-100"
    for r in d.all("select kb from outbox where kb!=''"): assert b.kb(json.loads(r["kb"]))["inline_keyboard"]
