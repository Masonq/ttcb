"""The week of the club in one post: Sunday evening, club chat."""
from datetime import timedelta
from html import escape

from .texts import day, line, loc

HOUR = 19      # Sunday, club time


def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    return few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


class Week:
    def __init__(self, core, club):
        self.c, self.d, self.club = core, core.d, club

    def due(self):
        """The mark of this week when it is time to post and nothing has been posted yet."""
        n = loc(self.c.now())
        key = "%d-%d" % n.isocalendar()[:2]
        return key if n.weekday() == 6 and n.hour >= HOUR and self.d.get("digest", "1") == "1" and self.d.get("digest_week") != key else None

    def build(self):
        """(text, numbers for the picture) or None when nothing happened."""
        now = self.c.now()
        n = loc(now)
        start = (n.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None) - timedelta(days=n.weekday())).replace(tzinfo=n.tzinfo).timestamp()
        games = self.d.all("select id from games where status='done' and start>=? and start<=?", start, now)
        ids = ",".join(str(g["id"]) for g in games) or "0"
        came = self.d.all(f"select u.id,u.name,count(*) n from entries e join users u on u.id=e.user where e.game in ({ids}) and e.state='main' and coalesce(e.came,1)=1 group by u.id order by n desc,u.name")
        ms = self.d.all(f"select m.*,x.name an,y.name bn from matches m join users x on x.id=m.a join users y on y.id=m.b where m.game in ({ids}) and m.state='ok' order by m.done,m.id")
        a, b = loc(start).date().isoformat(), n.date().isoformat()
        cups = [t for t in self.club.get()["tours"] if t["done"] and t["top"] and a <= t["day"] <= b]
        if not games and not cups:
            return None
        rows, name = [], lambda s: f"<b>{escape(s)}</b>"
        for t in cups[:2]:
            rows.append(f"{escape(t['name'])}: {name(t['top'][0]['name'])}")
        real = [x for x in came if x["id"] > 0]
        if real and real[0]["n"] > 1:
            top = [x for x in real if x["n"] == real[0]["n"]]
            if len(top) <= 3:
                k = top[0]["n"]
                rows.append(f"Чаще всех играли: {', '.join(name(x['name']) for x in top)}, {k} {plural(k, 'игра', 'игры', 'игр')}")
        won, run, best = {}, {}, (0, "")
        for m in ms:
            w, l = ((m["a"], m["an"]), (m["b"], m["bn"])) if m["sa"] > m["sb"] else ((m["b"], m["bn"]), (m["a"], m["an"]))
            won[w] = won.get(w, 0) + 1
            run[w], run[l] = run.get(w, 0) + 1, 0
            best = max(best, (run[w], w[1]), key=lambda x: x[0])
        if won:
            k = max(won.values())
            top = [p[1] for p, v in won.items() if v == k]
            if k > 1 and len(top) <= 3:
                rows.append(f"Больше всех побед: {', '.join(map(name, top))}, {k}")
        if best[0] >= 3:
            rows.append(f"Лучшая серия: {name(best[1])}, {best[0]} {plural(best[0], 'победа', 'победы', 'побед')} подряд")
        tight = [m for m in ms if abs(m["sa"] - m["sb"]) == 1 and m["sa"] + m["sb"] >= 5]
        if tight:
            m = max(tight, key=lambda m: (m["sa"] + m["sb"], m["id"]))
            rows.append(f"Матч недели: {name(m['an'])} {m['sa']}:{m['sb']} {name(m['bn'])}")
        ahead = [self.c.game(g["id"]) for g in self.d.all("select id from games where status='open' and start>? and start<? order by start limit 3", now, now + 8 * 86400)]
        text = f"<b>Неделя клуба, {day('ru', start).split(', ')[1]} – {day('ru', now).split(', ')[1]}</b>\n\n" + "\n".join(rows)
        if ahead:
            text += "\n\n<b>Впереди</b>\n" + "\n".join(escape(line("ru", g)) for g in ahead)
        k, p, q = len(games), len(came), len(ms)
        return text.strip(), (k, p, q, (plural(k, "игра", "игры", "игр"), plural(p, "игрок", "игрока", "игроков"), plural(q, "матч", "матча", "матчей")))
