import hashlib, hmac, json, os, time
from urllib.parse import urlencode
os.environ.update(TTCB_DEV="1", TTCB_DB=":memory:", TTCB_NEWS="/tmp/ttcb-news-test", OWNERS="boss"); os.environ.pop("BOT_TOKEN", None)
import pytest
from fastapi.testclient import TestClient
from app import main as m


@pytest.fixture(scope="module")
def c():
    with TestClient(m.app) as x:
        yield x


def H(i, un="", **k): return {"X-Dev": json.dumps({"id": i, "first_name": f"U{i}", "username": un, "language_code": "ru", **k})}
ADM = H(1, "boss")


def test_init_data():
    tok = "1:abc"
    def sign(p):
        k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
        return urlencode(p | {"hash": hmac.new(k, "\n".join(f"{a}={p[a]}" for a in sorted(p)).encode(), hashlib.sha256).hexdigest()})
    p = {"auth_date": str(int(time.time())), "user": '{"id":5,"first_name":"Я"}', "signature": "x"}
    assert m.verify(sign(p), tok)["id"] == 5
    assert m.verify(sign(p) + "0", tok) is None
    assert m.verify(sign(p), "2:other") is None
    assert m.verify(sign(p | {"auth_date": "1000"}), tok) is None


def test_flow(c):
    assert c.get("/api/boot").status_code == 401
    b = c.get("/api/boot", headers=ADM).json(); assert b["user"]["admin"] == 1 and len(b["locs"]) == 4
    assert len(c.get("/api/boot", headers=H(2)).json()["locs"]) == 3
    g = {"type": "practice", "loc": 1, "start": time.time() + 86400, "end": time.time() + 93600, "seats": 2, "fee": 500, "ask": 4}
    assert c.post("/api/admin/games", json=g, headers=H(2)).status_code == 403
    assert c.post("/api/admin/games", json=g | {"seats": 99}, headers=ADM).status_code == 422
    assert c.post("/api/admin/games", json=g | {"start": time.time() - 5}, headers=ADM).json()["error"] == "past"
    assert c.post("/api/admin/games", json=g | {"end": g["start"] - 60}, headers=ADM).json()["error"] == "span"
    i = c.post("/api/admin/games", json=g, headers=ADM).json()["id"]
    for u in (2, 3, 4): r = c.post(f"/api/games/{i}/join", headers=H(u))
    r = r.json(); assert r["k"] == 2 and r["me"]["state"] == "reserve" and r["me"]["pos"] == 1
    assert "username" not in r["list"][0]
    assert c.post(f"/api/games/{i}/join", headers=H(4)).json()["error"] == "already"
    a = c.get(f"/api/games/{i}", headers=ADM).json()
    a = c.post(f"/api/admin/entries/{a['res'][0]['id']}", json={"do": "promote", "instead": a["list"][0]["id"]}, headers=ADM).json()
    assert [p["name"] for p in a["list"]] == ["U4", "U3"]
    a = c.post(f"/api/admin/entries/{a['list'][0]['id']}", json={"do": "paid"}, headers=ADM).json(); assert a["list"][0]["paid"] == 1
    assert c.post(f"/api/admin/entries/{a['list'][0]['id']}", json={"do": "remove"}, headers=H(3)).status_code == 403
    assert c.post(f"/api/admin/games/{i}/guest", json={"name": "Гость"}, headers=ADM).json()["r"] == 1
    assert "Админ передал" in c.get("/api/inbox", headers=H(2)).json()[0]["text"]
    assert c.get("/api/boot", headers=H(2)).json()["unread"] == 0
    s = c.post("/api/seeks", json={"text": "Поиграем", "days": ["2099-01-02", "2099-01-01"], "parts": ["e"], "level": "2", "loc": 1}, headers=H(2)).json()[0]; assert s["mine"] and s["days"][0] == "2099-01-01" and s["loc"] == "bgSpin 2"
    assert len(c.post("/api/seeks", json={"days": ["2020-01-01"]}, headers=H(2)).json()) == 1
    assert c.post("/api/seeks", json={"level": "9"}, headers=H(2)).status_code == 422
    s = c.post(f"/api/seeks/{s['id']}/reply", headers=H(3, "third")).json()[0]; assert s["said"]
    assert "U3" in c.get("/api/inbox", headers=H(2)).json()[0]["text"]
    assert c.post("/api/admin/people/2/admin", headers=ADM).status_code == 200
    assert c.post("/api/admin/people/3/admin", headers=H(2)).status_code == 403       # an admin cannot make admins, the owner can
    assert c.post("/api/admin/people/1/admin", headers=ADM).status_code == 409
    assert "админ" in c.get("/api/inbox", headers=H(2)).json()[0]["text"]
    S = lambda n, h=ADM: c.post("/api/admin/staff", json={"username": n}, headers=h)
    assert S("@third").json()["wait"] == [] and c.get("/api/boot", headers=H(3, "third")).json()["user"]["admin"] == 1
    assert S("https://t.me/NewGuy").json()["wait"] == ["newguy"] and S("a b").status_code == 409 and S("@third").json()["error"] == "already_admin"
    assert S("@xxxxx", H(2)).status_code == 403
    assert c.get("/api/boot", headers=H(77, "newguy")).json()["user"]["admin"] == 1 and c.get("/api/admin/staff", headers=ADM).json()["wait"] == []
    from app.news import tidy
    assert tidy("🔄 Третий этап 🇯🇵  \n🥇 Сыграть\n1️⃣Раз\nсезона\x02https://a\x03 TTCB\x04! ⁉️ 24 + 5") == "Третий этап\n1. Сыграть\n1. Раз\nсезона \x02https://a\x03TTCB\x04! 24 + 5"
    assert c.get("/api/boot", headers=H(2)).json()["user"]["admin"] == 1
    assert c.delete(f"/api/admin/games/{i}", headers=ADM).status_code == 200
    assert c.post("/api/admin/locs", json={"name": "X", "map": "javascript:alert(1)"}, headers=ADM).status_code == 422


def test_every_organiser_address_is_closed_for_players(c):
    n = 0
    for r in m.app.routes:
        p = getattr(r, "path", "")
        for k in getattr(r, "methods", None) or ():
            if p.startswith("/api/admin") and k in ("GET", "POST", "PUT", "DELETE"):
                u = p.replace("{gid}", "1").replace("{eid}", "1").replace("{mid}", "1").replace("{lid}", "1").replace("{uid}", "1").replace("{nick}", "a")
                body = {"json": {"type": "practice", "loc": 1, "start": 1, "end": 2, "seats": 2, "fee": 0, "ask": 4, "on": True, "tables": 1, "a": 1, "b": 0, "name": "x", "do": "paid", "username": "abcde"}} if k in ("POST", "PUT") else {}
                assert c.request(k, u, headers=H(970), **body).status_code == 403, (k, u)
                assert c.request(k, u, **body).status_code == 401, (k, u)
                n += 1
    assert n > 15


def test_chat_requests_are_limited_and_rating_can_be_unlinked(c):
    for _ in range(3):
        r = c.post("/api/seeks", json={"chat": True}, headers=H(971)).json()
        c.delete(f"/api/seeks/{next(x['id'] for x in r if x['mine'])}", headers=H(971))
    assert c.post("/api/seeks", json={"chat": True}, headers=H(971)).json()["error"] == "many_chat"
    assert c.post("/api/seeks", json={}, headers=H(971)).status_code == 200
    m.d.x("update users set club='zz' where id=971")
    assert any(p["club"] for p in c.get("/api/admin/people", headers=ADM).json())
    assert not any(p["club"] for p in c.delete("/api/admin/people/971/club", headers=ADM).json())


def test_too_many_changes_a_minute():
    m.HITS.clear()
    for _ in range(60): m.calm(5)
    with pytest.raises(m.Err): m.calm(5)
    m.calm(6)
