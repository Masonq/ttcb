import asyncio
import pytest
from app.club import Club
from app.db import DB

P = [{"id": "a", "name": "A\u2028B", "rank": 2, "rating": 250, "trend": "up", "rankChange": -1, "tournaments": 3, "won": 5, "lost": 2, "birth": "01.01.1990"}, {"id": "b", "name": "C", "rank": 1, "rating": None}, {"name": "no id"}, {"id": "z", "name": "Z", "rank": None, "rating": 300}]
T = [{"id": "t1", "name": "Cup", "date": "05.12.2026", "publicStatus": "completed", "filledPlayers": 16, "topThree": [{"name": "C", "rating": 1}]}, {"id": "t2", "name": "Next", "date": "26.12.2026", "publicStatus": "scheduled", "capacity": 20, "filledPlayers": 19, "freeSlots": 1}, {"id": "t3", "name": "Bad", "date": "?"}]


def test_mirror():
    d = DB(":memory:"); c = Club(d, "https://s/"); ans = {"/api/players": P, "/api/tournaments": T, "/api/tournaments/t2/roster": [{"id": "a", "name": "A", "rating": 5}, {"empty": True}]}
    async def j(p): return ans[p]
    c._json = j; assert c.get()["players"] == []
    asyncio.run(c.pull()); k = c.get(); assert [p["id"] for p in k["players"]] == ["b", "a", "z"] and k["players"][1]["name"] == "A B" and "birth" not in str(k)
    assert [t["id"] for t in k["tours"]] == ["t2", "t1"] and k["tours"][1]["top"][0]["name"] == "C"
    r = asyncio.run(c.roster("t2")); assert len(r["list"]) == 1 and r["url"].endswith("id=t2"); assert asyncio.run(c.roster("../x")) is None
    ans["/api/players"] = []
    with pytest.raises(ValueError): asyncio.run(c.pull())
    assert len(c.get()["players"]) == 3
