import random
from collections import Counter
import pytest
from app.club import Club
from app.core import Err
from app.play import Play
from tests.test_scores import make
from tests.test_api import ADM, H, c  # noqa: F401
from app import main as m


def ready(n):
    now, d, k, g, s = make(n, seats=40)
    return now, d, k, Play(k, Club(d, "https://s"), random.Random(5)), g, s


def pairs(d, g, n): return [(r["a"], r["b"]) for r in d.all("select * from rounds where game=? and n=? order by tbl", g, n)]


@pytest.mark.parametrize("n,tables", [(2, 4), (7, 3), (8, 4), (9, 2), (14, 4), (21, 5)])
def test_rounds_are_fair(n, tables):
    now, d, k, p, g, s = ready(n)
    with pytest.raises(Err): p.deal(g, tables)          # a day too early
    now[0] = s - 600; t = min(tables, n // 2); R = 12; seen, met = Counter(), Counter()
    for r in range(1, R + 1):
        p.deal(g, tables); q = pairs(d, g, r); us = [u for x in q for u in x]
        assert len(q) == t and len(set(us)) == 2 * t
        seen.update(us); met.update(frozenset(x) for x in q)
    v = [seen[u] for u in range(2, 2 + n)]; assert max(v) - min(v) <= 1
    if n >= 8: assert max(met.values()) <= max(1, -(-t * R // (n * (n - 1) // 2))) + 1
    p.undo(g); assert not pairs(d, g, R) and pairs(d, g, R - 1)


def test_absent_and_level():
    now, d, k, p, g, s = ready(5); now[0] = s + 60; d.x("update entries set came=0 where user=2"); p.deal(g, 9)
    assert 2 not in {u for x in pairs(d, g, 1) for u in x} and len(pairs(d, g, 1)) == 2
    d.x("delete from rounds"); d.x("update entries set came=null"); d.x("update entries set state='out' where user=6")
    for a, b in ((2, 4), (2, 5), (3, 4), (3, 5)) * 5: d.x("insert into matches(game,a,b,sa,sb,state) values(?,?,?,3,0,'ok')", g, a, b)
    p.deal(g, 2); assert {frozenset(x) for x in pairs(d, g, 1)} == {frozenset((2, 3)), frozenset((4, 5))}
    now[0] = s + 9000
    with pytest.raises(Err): p.deal(g, 2)


def test_awards_and_card():
    now, d, k, p, g, s = ready(3); aw = lambda u: {a["k"]: a["v"] for a in p.awards(u)}
    assert aw(2)["win1"] == 0
    for i, (a, b) in enumerate(((3, 1), (1, 3), (3, 0), (3, 2), (3, 1))): d.x("insert into matches(game,a,b,sa,sb,state,done) values(?,2,3,?,?,'ok',?)", g, a, b, i)
    x = aw(2); assert (x["win1"], x["win10"], x["row3"], x["dry"], x["riv5"]) == (1, 4, 3, 1, 1) and aw(3)["row3"] == 1 and aw(3)["dry"] == 0
    assert p.find(f"e{d.val('select id from entries where user=3')}", 2) == 3
    for bad in ("e999", "x1", "m1", "e", "e1;", "s1", "m1c"):
        with pytest.raises(Err): p.find(bad, 2)
    k.guest(g, "Г")
    with pytest.raises(Err): p.find(f"e{d.val('select id from entries where user<0')}", 2)


def test_claim_and_line():
    now, d, k, p, g, s = ready(2); d.put("club", '{"ts":1,"tours":[],"players":[{"id":"a","name":"A","rank":1,"rating":300,"tours":1,"won":1,"lost":0},{"id":"b","name":"B","rank":2,"rating":100,"tours":1,"won":0,"lost":1}]}')
    d.x("insert into ratings values('a','2026-12-24',290,2),('a','2026-12-25',300,1)")
    p.claim(2, "a"); assert p.line(2)["line"] == [["2026-12-24", 290], ["2026-12-25", 300]] and p.force(2) > .9
    with pytest.raises(Err): p.claim(3, "a")
    with pytest.raises(Err): p.claim(3, "zz")
    p.claim(2, None); p.claim(3, "a"); assert p.line(2) is None


def test_api(c):
    t0 = m.core.now(); real = m.core.now
    g = c.post("/api/admin/games", headers=ADM, json={"type": "practice", "loc": 1, "start": t0 + 90000, "end": t0 + 97200, "seats": 9, "fee": 500, "ask": 4}).json()["id"]
    for i in (81, 82, 83): c.post(f"/api/games/{g}/join", headers=H(i))
    try:
        m.core.now = lambda: t0 + 90100
        assert c.post(f"/api/admin/games/{g}/round", headers=H(81), json={"tables": 1}).status_code == 403
        r = c.post(f"/api/admin/games/{g}/round", headers=ADM, json={"tables": 2}).json()["round"]; assert r["n"] == 1 and len(r["tables"]) == 1 and len(r["rest"]) == 1
        x = c.get(f"/api/games/{g}", headers=H(81)).json(); mine = [t for t in x["round"]["tables"] if t["a"]["me"]]; assert mine or x["round"]["rest"][0]["me"]
        riv = [p["id"] for p in x["list"] if not p["me"]][0]; mid = c.post(f"/api/games/{g}/score", headers=H(81), json={"rival": riv, "me": 3, "his": 1}).json()["matches"][0]["id"]
        assert c.get(f"/api/story/{mid}", headers=H(81)).status_code == 404
        c.post(f"/api/admin/matches/{mid}", headers=ADM, json={"a": 3, "b": 1})
        u = c.get(f"/api/story/{mid}", headers=H(81)).json()["url"]; q = c.get(u); assert q.status_code == 200 and q.content[:2] == b"\xff\xd8" and c.get(u.replace("-", "-0", 1)).status_code == 404
        assert c.get(f"/api/story/{mid}", headers=ADM).status_code == 404
        p = c.get(f"/api/player/e{riv}", headers=H(81)).json(); assert p["vs"]["won"] == 1 and not p["me"] and "id" not in p and p["form"] == [0]
        assert c.get("/api/admin/cash", headers=H(81)).status_code == 403
        m.core.now = lambda: t0 + 97300; m.core.tick()
        k = c.get("/api/admin/cash", headers=ADM).json(); mineg = [x for x in k["debts"] if any(q["start"] == t0 + 90000 for q in x["games"])]; assert len(mineg) == 3
        k2 = c.post(f"/api/admin/cash/{mineg[0]['key']}", headers=ADM).json(); assert len(k2["debts"]) == len(k["debts"]) - 1
    finally: m.core.now = real
