"""Rating and tournaments of the club, mirrored from its own site. Read only: the site stays the only place where they are kept.
Only what the site shows to every visitor on its public pages is taken, without dates of birth and other personal details."""
import asyncio
import json
import logging
import re
import time

import httpx

log = logging.getLogger("ttcb.club")
EVERY = 300


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:80]


def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def player(p):
    won, lost = num(p.get("won")) or 0, num(p.get("lost")) or 0
    return {"id": str(p["id"]), "name": clean(p.get("name")), "rank": num(p.get("rank")), "rating": num(p.get("rating")), "trend": p.get("trend") if p.get("trend") in ("up", "down") else "",
            "move": num(p.get("rankChange")) or 0, "tours": num(p.get("tournaments")) or 0, "won": won, "lost": lost}


def tour(t):
    d, m, y = clean(t["date"]).split(".")
    done = t.get("publicStatus") == "completed" or t.get("status") == "done"
    top = [{"name": clean(x.get("name")), "rating": num(x.get("rating")), "id": str(x.get("id") or "")} for x in (t.get("topThree") or [])[:3]] if done else []
    return {"id": str(t["id"]), "name": clean(t.get("name")), "day": f"{int(y):04}-{int(m):02}-{int(d):02}", "n": num(t.get("filledPlayers")) or num(t.get("players")) or 0,
            "cap": num(t.get("capacity")) or 0, "free": num(t.get("freeSlots")), "done": done, "top": top}


class Club:
    def __init__(self, db, site):
        self.d, self.site, self.lists = db, site.rstrip("/"), {}
        self.h = httpx.AsyncClient(timeout=20, headers={"User-Agent": "TTCB club app"})

    def get(self):
        return json.loads(self.d.get("club", "null")) or {"ts": 0, "players": [], "tours": []}

    async def _json(self, path):
        r = await self.h.get(self.site + path)
        r.raise_for_status()
        return r.json()

    @staticmethod
    def _each(rows, f):
        out = []
        for x in rows if isinstance(rows, list) else []:
            try:
                out.append(f(x))
            except (KeyError, ValueError, TypeError, AttributeError):
                continue      # one broken row must not hide the rest
        return out

    async def pull(self):
        p, t = await asyncio.gather(self._json("/api/players"), self._json("/api/tournaments"))
        p, t = self._each(p, player), self._each(t, tour)
        if not p or not t:      # never replace good data with an empty answer
            raise ValueError("empty answer")
        p.sort(key=lambda x: (x["rank"] is None, x["rank"] or 0, -(x["rating"] or 0)))
        t = [x for x in t if x["n"] or not x["done"]]
        t.sort(key=lambda x: x["day"], reverse=True)
        day = time.strftime("%Y-%m-%d")
        with self.d.tx():      # one point a day: the line of the rating grows from the day the app started to look
            for x in p:
                if x["rating"] is not None:
                    self.d.x("insert into ratings values(?,?,?,?) on conflict(pid,day) do update set rating=excluded.rating,rank=excluded.rank", x["id"], day, x["rating"], x["rank"])
        self.d.put("club", json.dumps({"ts": time.time(), "players": p, "tours": t}, ensure_ascii=False))

    async def roster(self, tid):
        t = next((x for x in self.get()["tours"] if x["id"] == tid), None)
        if not t:
            return None
        ts, rows = self.lists.get(tid, (0, None))
        if rows is None or time.time() - ts > EVERY:
            try:
                rows = self._each([x for x in await self._json(f"/api/tournaments/{tid}/roster") if not x.get("empty")],
                                  lambda x: {"id": str(x.get("id") or ""), "name": clean(x["name"]), "rank": num(x.get("rank")), "rating": num(x.get("rating"))})
                self.lists[tid] = (time.time(), rows)
            except (httpx.HTTPError, ValueError, TypeError, AttributeError) as e:
                log.warning("roster: %s", type(e).__name__)
        return {**t, "list": rows, "url": f"{self.site}/Tournament_Detail.html?id={tid}"}

    async def run(self):
        while True:
            try:
                await self.pull()
            except (httpx.HTTPError, ValueError, TypeError) as e:
                log.warning("club site: %s", type(e).__name__)
            await asyncio.sleep(EVERY)
