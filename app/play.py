"""What grows out of the games: rounds at the tables, the player's card, awards, the organiser's cash desk."""
import random

from .core import Err
from .texts import loc

EARLY = 900      # pairs may be drawn a quarter of an hour before the start

# award -> (what is counted, how much is needed)
AWARDS = [("win1", "won", 1), ("dry", "dry", 1), ("w3", "best", 3), ("g10", "games", 10), ("riv5", "rivals", 5), ("win10", "won", 10), ("row3", "row", 3), ("g50", "games", 50)]


class Play:
    def __init__(self, core, club, rng=None):
        self.c, self.d, self.club, self.rng = core, core.d, club, rng or random.Random()

    # ---------- rounds: everyone gets a table in turn and a new opponent every time
    def can_deal(self, g):
        return g["type"] == "practice" and g["status"] == "open" and g["start"] - EARLY <= self.c.now() < g["end"]

    def deal(self, gid, tables):
        with self.d.tx():
            g = self.c.game(gid)
            if not self.can_deal(g):
                raise Err("closed")
            ids = [e["user"] for e in self.c.people(gid, "main") if e["came"] != 0]
            if len(ids) < 2:
                raise Err("few")
            past = self.d.all("select n,a,b from rounds where game=?", gid)
            played, today, last = dict.fromkeys(ids, 0), {}, max((r["n"] for r in past), default=0)
            sat = set(ids) - {u for r in past if r["n"] == last for u in (r["a"], r["b"])} if past else set()
            for r in past:
                for u in (r["a"], r["b"]):
                    if u in played:
                        played[u] += 1
                k = frozenset((r["a"], r["b"]))
                today[k] = today.get(k, 0) + 1
            order = ids[:]
            self.rng.shuffle(order)
            order.sort(key=lambda u: (played[u], u not in sat))      # those who played less go first, then those who have just rested
            chosen = order[:min(tables, len(ids) // 2) * 2]
            ever, force = {}, {u: self.force(u) for u in chosen}
            marks = ",".join("?" * len(chosen))
            for m in self.d.all(f"select a,b from matches where state='ok' and a in ({marks}) and b in ({marks})", *chosen, *chosen):
                k = frozenset((m["a"], m["b"]))
                ever[k] = ever.get(k, 0) + 1

            def cost(a, b):
                k = frozenset((a, b))
                return today.get(k, 0) * 100 + min(ever.get(k, 0), 5) * 3 + abs(force[a] - force[b]) * 8
            best = None
            for _ in range(60):
                p = chosen[:]
                self.rng.shuffle(p)
                better = True
                while better:      # swap partners between tables while it helps
                    better = False
                    for i in range(0, len(p), 2):
                        for j in range(i + 2, len(p), 2):
                            now = cost(p[i], p[i + 1]) + cost(p[j], p[j + 1])
                            for x, y in ((i + 1, j), (i + 1, j + 1)):
                                p[x], p[y] = p[y], p[x]
                                if cost(p[i], p[i + 1]) + cost(p[j], p[j + 1]) < now - 1e-9:
                                    better, now = True, cost(p[i], p[i + 1]) + cost(p[j], p[j + 1])
                                else:
                                    p[x], p[y] = p[y], p[x]
                s = sum(cost(p[i], p[i + 1]) for i in range(0, len(p), 2))
                if best is None or s < best[0]:
                    best = (s, p)
            for i in range(0, len(best[1]), 2):
                self.d.x("insert into rounds(game,n,tbl,a,b,created) values(?,?,?,?,?,?)", gid, last + 1, i // 2 + 1, best[1][i], best[1][i + 1], self.c.now())

    def undo(self, gid):
        self.d.x("delete from rounds where game=? and n=(select max(n) from rounds where game=?)", gid, gid)

    def force(self, uid):
        """0..1: the club rating when it is known, otherwise the share of won matches, pulled to the middle while there are few of them."""
        p = self.rating(uid)
        if p and p["rating"]:
            return max(0, min(1, (p["rating"] - 80) / 240))
        r = self.record(uid)
        return (r["won"] + 2) / (r["won"] + r["lost"] + 4)

    # ---------- numbers of one player
    def record(self, uid):
        r = self.d.one("select count(*) n,coalesce(sum((a=? and sa>sb) or (b=? and sb>sa)),0) w from matches where state='ok' and ? in (a,b)", uid, uid, uid)
        return {"won": r["w"], "lost": r["n"] - r["w"]}

    def stats(self, uid):
        rows = self.d.all("select g.start from entries e join games g on g.id=e.game where e.user=? and e.state='main' and g.status='done' and coalesce(e.came,1)=1", uid)
        weeks = {int((r["start"] - 345600) // 604800) for r in rows}
        w, n = int((self.c.now() - 345600) // 604800), 0
        if w not in weeks:
            w -= 1
        while w in weeks:
            n, w = n + 1, w - 1
        return {"games": len(rows), "weeks": n, "best": self._run(sorted(weeks))}

    @staticmethod
    def _run(xs):
        best = n = 0
        prev = None
        for x in xs:
            n = n + 1 if prev is not None and x == prev + 1 else 1
            best, prev = max(best, n), x
        return best

    def awards(self, uid):
        ms = self.d.all("select a,b,sa,sb from matches where state='ok' and ? in (a,b) order by done,id", uid)
        row = top = 0
        rivals, dry = set(), 0
        for m in ms:
            my, his = (m["sa"], m["sb"]) if m["a"] == uid else (m["sb"], m["sa"])
            rivals.add(m["b"] if m["a"] == uid else m["a"])
            row = row + 1 if my > his else 0
            top, dry = max(top, row), dry or int(my >= 3 and his == 0)
        have = self.stats(uid) | self.record(uid) | {"rivals": len(rivals), "dry": dry, "row": top}
        return [{"k": k, "v": min(have[f], n), "n": n} for k, f, n in AWARDS]

    # ---------- the player's place in the club's own rating
    def rating(self, uid):
        pid = self.d.val("select club from users where id=?", uid)
        return next((p for p in self.club.get()["players"] if p["id"] == pid), None) if pid else None

    def line(self, uid):
        p = self.rating(uid)
        if not p:
            return None
        h = self.d.all("select day,rating from ratings where pid=? order by day desc limit 60", p["id"])
        return {k: p[k] for k in ("id", "name", "rank", "rating", "tours", "won", "lost")} | {"line": [[x["day"], x["rating"]] for x in reversed(h)]}

    def claim(self, uid, pid):
        if pid:
            if not any(p["id"] == pid for p in self.club.get()["players"]):
                raise Err("not_found")
            if self.d.val("select 1 from users where club=? and id!=?", pid, uid):
                raise Err("taken")
        self.d.x("update users set club=? where id=?", pid, uid)

    # ---------- a card is asked for by what the reader sees (a sign-up, a request, a side of a match): Telegram ids stay on the server
    def find(self, ref, uid):
        kind, num = ref[:1], ref[1:].rstrip("ab")
        if not num.isdigit():
            raise Err("not_found")
        n = int(num)
        if kind == "e":
            x = self.d.val("select user from entries where id=?", n)
        elif kind == "s":
            x = self.d.val("select user from seeks where id=? and active=1", n)
        elif kind == "m" and ref[-1] in "ab":
            x = self.d.val(f"select {ref[-1]} from matches where id=? and state!='off'", n)
        else:
            x = None
        if x is None or x < 0:
            raise Err("not_found")
        return x

    # ---------- cash desk: who has paid and who still owes, for games already played
    def cash(self):
        rows = self.d.all("select e.id,e.paid,g.id game,g.start,g.fee,g.title,g.type,u.id uid,u.name,u.photo from entries e join games g on g.id=e.game join users u on u.id=e.user "
                          "where g.status='done' and g.fee>0 and e.state='main' and coalesce(e.came,1)=1 order by g.start desc,e.id")
        months, debts = {}, {}
        for r in rows:
            m = months.setdefault(loc(r["start"]).strftime("%Y-%m"), {"got": 0, "owe": 0, "games": set()})
            m["games"].add(r["game"])
            m["got" if r["paid"] else "owe"] += r["fee"]
            if not r["paid"]:
                x = debts.setdefault(r["uid"], {"key": r["id"], "name": r["name"], "photo": r["photo"], "hue": r["uid"] % 6, "sum": 0, "games": []})
                x["sum"] += r["fee"]
                x["games"].append({"id": r["id"], "start": r["start"], "fee": r["fee"], "title": r["title"], "type": r["type"]})
        return {"months": [{"m": k, "got": v["got"], "owe": v["owe"], "games": len(v["games"])} for k, v in months.items()],
                "debts": sorted(debts.values(), key=lambda x: (-x["sum"], x["name"]))}
