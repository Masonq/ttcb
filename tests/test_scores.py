import asyncio
import pytest
from app.core import Core, Err
from app.db import DB
from tests.test_api import ADM, H, c  # noqa: F401
from app import main as m


def make(n=3, **o):
    now = [1_800_000_000.0]; d = DB(":memory:"); k = Core(d, lambda: now[0])
    d.x("insert into users(id,name,dm,admin) values(1,'Boss',1,1)")
    for i in range(2, 2 + n): d.x("insert into users(id,name,dm) values(?,?,1)", i, f"P{i}")
    s = now[0] + 86400; g = k.create({"type": "practice", "title": "", "loc": 1, "start": s, "end": s + 7200, "seats": 8, "fee": 0, "ask": 4, "auto": 1, "repeat": 0} | o, 1)
    for i in range(2, 2 + n): k.join(g, i)
    d.x("update outbox set sent=1"); return now, d, k, g, s


def msgs(d):
    r = [(x["user"], x["text"]) for x in d.all("select * from outbox where sent=0 order by id")]; d.x("update outbox set sent=1"); return r


def test_agree_auto_and_guest():
    now, d, k, g, s = make()
    with pytest.raises(Err): k.score(g, 2, 3, 3, 1)          # not started
    now[0] = s + 60
    for a in ((2, 2, 3, 0), (2, 9, 3, 0), (2, 3, 2, 2)):
        with pytest.raises(Err): k.score(g, *a)
    x = k.score(g, 2, 3, 3, 1); q = msgs(d); assert len(q) == 1 and q[0][0] == 3 and "P2 3:1 P3" in q[0][1]
    with pytest.raises(Err): k.score(g, 2, 3, 3, 1)
    with pytest.raises(Err): k.agree(x, 2)
    with pytest.raises(Err): k.agree(x, 4)
    k.agree(x, 3); assert k.match(x)["state"] == "ok" and [u for u, _ in msgs(d)] == [2]
    y = k.score(g, 4, 2, 0, 3); msgs(d); now[0] += 599; k.tick(); assert k.match(y)["state"] == "wait"
    now[0] += 2; k.tick(); assert k.match(y)["state"] == "ok" and sorted(u for u, _ in msgs(d)) == [2, 4]
    z = k.score(g, 2, 3, 2, 3); k.withdraw(z, 2)
    with pytest.raises(Err): k.match(z)


def test_both_write_and_dispute():
    now, d, k, g, s = make(); now[0] = s + 60
    x = k.score(g, 2, 3, 3, 1); assert k.score(g, 3, 2, 1, 3) == x and k.match(x)["state"] == "ok"; msgs(d)
    x = k.score(g, 2, 3, 3, 1); msgs(d); k.disagree(x, 3); assert [u for u, _ in msgs(d)] == [3]
    k.counter(x, 3, 3, 2); m_ = k.match(x); assert (m_["sa"], m_["sb"], m_["turn"], m_["round"]) == (2, 3, 2, 1)
    q = msgs(d); assert q[0][0] == 2 and "P2 2:3 P3" in q[0][1]
    k.disagree(x, 2); assert k.match(x)["state"] == "dispute"; q = msgs(d); assert q[0][0] == 1 and "P3: 2:3" in q[0][1] and "P2: 3:1" in q[0][1]
    k.set_score(x, 3, 2); assert k.match(x)["state"] == "ok" and [u for u, _ in msgs(d)] == [2, 3]
    x = k.score(g, 2, 3, 3, 1); k.disagree(x, 3); msgs(d); now[0] += 1801; k.tick(); assert k.match(x)["state"] == "dispute" and "P3 не соглашается" in msgs(d)[0][1]
    y = k.score(g, 2, 4, 3, 1); k.counter(y, 4, 3, 1); k.counter(y, 2, 3, 2); assert k.match(y)["state"] == "dispute"


def test_after_the_game():
    now, d, k, g, s = make(); now[0] = s + 60; k.agree(k.score(g, 2, 3, 3, 1), 3); msgs(d); now[0] = s + 7300; k.tick()
    q = msgs(d); assert [u for u, _ in q] == [4] and "счёт" in q[0][1]
    k.score(g, 4, 2, 3, 0); now[0] = s + 7200 + 86400
    with pytest.raises(Err): k.score(g, 4, 3, 3, 0)
    now, d, k, g, s = make(type="tournament"); now[0] = s + 60
    with pytest.raises(Err): k.score(g, 2, 3, 3, 1)
    now, d, k, g, s = make(); k.guest(g, "Гость"); gid = d.val("select min(id) from users"); now[0] = s + 5
    assert k.match(k.score(g, 2, gid, 3, 0))["state"] == "ok"


def test_api(c):
    t0 = m.core.now()
    g = c.post("/api/admin/games", headers=ADM, json={"type": "practice", "loc": 1, "start": t0 + 90000, "end": t0 + 97200, "seats": 4, "fee": 0, "ask": 4}).json()["id"]
    for i in (71, 72): c.post(f"/api/games/{g}/join", headers=H(i))
    assert c.get(f"/api/games/{g}", headers=H(71)).json()["matches"] is None
    real = m.core.now; m.core.now = lambda: t0 + 90100
    try:
        x = c.get(f"/api/games/{g}", headers=H(71)).json(); assert x["can"]; riv = [p["id"] for p in x["list"] if not p["me"]][0]
        assert c.post(f"/api/games/{g}/score", headers=H(71), json={"rival": riv, "me": 2, "his": 2}).json()["error"] == "draw"
        x = c.post(f"/api/games/{g}/score", headers=H(71), json={"rival": riv, "me": 3, "his": 1}).json()["matches"][0]
        y = c.get("/api/boot", headers=H(72)).json()["matches"][0]; assert y["ask"] and y["a"]["me"] and (y["a"]["s"], y["b"]["s"]) == (1, 3)
        i = c.get("/api/inbox", headers=H(72)).json()[0]; assert i["mid"] == x["id"] and i["duel"][2:] == [3, 1]
        assert c.post(f"/api/matches/{x['id']}/yes", headers=H(71)).status_code == 409
        assert c.post(f"/api/matches/{x['id']}/yes", headers=H(72)).status_code == 200
        assert c.get("/api/boot", headers=H(71)).json()["user"]["won"] == 1 and c.get("/api/boot", headers=H(72)).json()["user"]["lost"] == 1
        assert c.post(f"/api/admin/matches/{x['id']}", headers=H(71), json={"a": 0, "b": 3}).status_code == 403
        c.post(f"/api/admin/matches/{x['id']}", headers=ADM, json={"a": 0, "b": 3}); assert c.get("/api/boot", headers=H(72)).json()["user"]["won"] == 1
        c.delete(f"/api/admin/matches/{x['id']}", headers=ADM); assert c.get(f"/api/games/{g}", headers=H(71)).json()["matches"] == []
    finally: m.core.now = real


def test_bot_buttons():
    from tests.test_bot import make as mk, q
    d, k, b, calls, g = mk(); d.x("update games set seats=4 where id=?", g)
    for i in (2, 3): b.user({"id": i, "first_name": f"U{i}", "language_code": "sr"}, 1); k.join(g, i)
    st = d.val("select start from games where id=?", g); k.now = lambda: st + 60; d.x("update outbox set sent=1")
    x = k.score(g, 2, 3, 3, 1)
    async def go():
        j = asyncio.create_task(b.deliver()); await asyncio.sleep(.3); j.cancel()
    asyncio.run(go()); mth, a = calls[-1]; assert mth == "sendPhoto" and [z["callback_data"] for z in a["reply_markup"]["inline_keyboard"][0]] == [f"x:{x}", f"v:{x}"]
    asyncio.run(b.on(q(3, f"x:{x}", "private"))); assert k.match(x)["state"] == "no"; asyncio.run(go())
    assert calls[-1][1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"].endswith(f"?g=m{x}")
    asyncio.run(b.on(q(3, f"v:{x}", "private"))); assert k.match(x)["state"] == "ok"
