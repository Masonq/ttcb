"""Club rules: sign-up, reserve queue, confirmation, replacement. No Telegram and no HTTP here:
messages go to the outbox table, app/bot.py delivers them."""
import json
import logging
import time
from datetime import timedelta
from html import escape

from .cards import DUEL, LOOK
from .texts import hm, line, loc, stamp, t

log = logging.getLogger("ttcb.core")
H = 3600
OFFER = 20           # minutes a reserve player has to confirm, unless the game says otherwise
REPLY = 600          # seconds to answer about a score, then it counts
ARGUE = 1800         # seconds to enter another score after saying no
WINDOW = H           # asked at start-ask, answers are due one hour later
LAST = 300           # in the last minutes before the start nobody is moved in automatically: there is no time to answer
OFTEN = 5            # the same action on one game within an hour


class Err(Exception):
    pass


class Line:
    """The game in one line, in the reader's language; keeps the game itself for the picture."""

    def __init__(self, g):
        self.g = g

    def __call__(self, lang):
        return line(lang, self.g)


class Core:
    def __init__(self, db, now=time.time):
        self.d, self.now = db, now

    # ---------- reading
    def game(self, gid):
        g = self.d.one("select g.*,l.name loc_name,l.address loc_addr,l.map loc_map from games g join locations l on l.id=g.loc where g.id=?", gid)
        if not g:
            raise Err("not_found")
        return g

    def people(self, gid, state):
        order = "e.pos,e.id" if state == "main" else "e.ts,e.id"
        return self.d.all(f"select e.*,u.name,u.username,u.photo,u.lang,u.dm from entries e join users u on u.id=e.user where e.game=? and e.state=? order by {order}", gid, state)

    def mine(self, gid, uid):
        return self.d.one("select e.*,u.name,u.lang from entries e join users u on u.id=e.user where e.game=? and e.user=? and e.state!='out'", gid, uid)

    def ask_at(self, g):
        return g["start"] - g["ask"] * H

    def is_open(self, g):
        return g["status"] == "open" and self.now() < g["start"]

    # ---------- messages
    def say(self, uid, key, kb=None, admin=0, entry=None, match=None, duel=None, tail=None, **k):
        """kb: list of rows, each a list of [text_key, action] pairs; texts are resolved in the reader's language.
        tail: what an organiser would get as a second message about the same event, added to their own."""
        if uid < 0:      # guest added by the organiser, has no Telegram
            return
        lang = self.d.val("select lang from users where id=?", uid) or "ru"
        a = {n: (v(lang) if callable(v) else v) for n, v in k.items()}
        html = t(lang, key, **{n: f"<b>{escape(str(v))}</b>" if n in ("g", "old", "who", "s") else escape(str(v)) for n, v in a.items()})
        more = tail(lang) if tail and self.boss(uid) else ""
        if more:
            html += "\n\n" + escape(more)
        card = ""
        if key in DUEL and duel:
            card = {"key": key, "duel": duel}
        elif key in LOOK and "g" in k:
            card = {"key": key, **{x: k["g"].g[x] for x in ("type", "title", "start", "end", "loc_name")}}
        elif key in ("seek", "seek0"):
            card = {"key": "seek", "who": k["who"]}
        elif key == "made":
            card = {"key": key}
        card = card and json.dumps(card, ensure_ascii=False)
        rows = [[{"text": t(lang, x), "do": y} for x, y in row] for row in kb or []]
        self.d.x("insert into outbox(user,text,kb,created,admin,entry,html,card,match) values(?,?,?,?,?,?,?,?,?)", uid, t(lang, key, **a) + (more and "\n\n" + more), json.dumps(rows, ensure_ascii=False) if rows else "", self.now(), admin, entry, html, card, match)

    # ---------- a reply to someone who looks for a partner, from the app or from the club chat
    def reply(self, sid, uid):
        s = self.d.one("select * from seeks where id=? and active=1 and created>?", sid, self.now() - 14 * 24 * H)
        if not s:
            raise Err("gone")
        if s["user"] == uid:
            raise Err("own")
        if self.d.val("select 1 from replies where seek=? and user=?", sid, uid):
            return
        u = self.d.one("select name,username from users where id=?", uid)
        with self.d.tx():
            self.d.x("insert into replies values(?,?)", sid, uid)
            self.d.x("update seeks set dirty=1 where id=? and msg is not null", sid)
            kb = [[["b_write", f"url:https://t.me/{u['username']}"]]] if u["username"] else None
            self.say(s["user"], "seek" if s["text"] else "seek0", kb, who=u["name"], **({"x": s["text"][:120]} if s["text"] else {}))
            if not u["username"]:      # without a nick the name itself opens the chat
                n = escape(u["name"])
                self.d.x("update outbox set html=replace(html,?,?) where id=(select max(id) from outbox where user=?)", f"<b>{n}</b>", f'<b><a href="tg://user?id={uid}">{n}</a></b>', s["user"])

    def boss(self, uid):
        return bool(self.d.val("select admin from users where id=?", uid))

    def admins(self, key, kb=None, skip=(), **k):
        """skip: organisers who already have their own message about it."""
        for u in self.d.all("select id from users where admin=1"):
            if u["id"] not in skip:
                self.say(u["id"], key, kb, admin=1, **k)

    @staticmethod
    def _g(g):
        return Line(g)

    def _open(self, g):
        return [[["b_open", f"open:{g['id']}"]]]

    def _yn(self, e):
        return [[["b_no", f"n:{e}"], ["b_yes", f"y:{e}"]]]

    def touch(self, gid):
        self.d.x("update games set dirty=1 where id=?", gid)

    # ---------- queue mechanics
    def _shift(self, g, before):
        """Tell the people whose number in the reserve queue became smaller."""
        after = {e["user"]: i for i, e in enumerate(self.people(g["id"], "reserve"), 1)}
        for i, e in enumerate(before, 1):
            n = after.get(e["user"])
            if n and n < i:
                self.say(e["user"], "shift", self._open(g), g=self._g(g), n=n)

    def _until(self, g):
        """When a player from the reserve has to answer; None while nobody is asked yet."""
        now = self.now()
        return max(min(now + (g["offer"] or OFFER) * 60, g["start"] - 60), now + 60) if g["asked"] else None

    def _auto(self, g):
        return self.is_open(g) and g["auto"] and self.now() < g["start"] - LAST

    def _enter(self, g, e, pos=None, by=None, quiet=False):
        """Reserve entry e takes a place in the game. quiet: the organisers have read it in the previous message."""
        gid = g["id"]
        if pos is None:
            pos = (self.d.val("select max(pos) from entries where game=? and state='main'", gid) or 0) + 1
        live = g["asked"]
        guest = e["user"] < 0
        until = None if guest else self._until(g)
        self.d.x("update entries set state='main',pos=?,confirm=?,offer=?,late=0 where id=?", pos, ("yes" if guest else "wait") if live else "", until, e["id"])
        if until:
            self.say(e["user"], "offer", self._yn(e["id"]), entry=e["id"], g=self._g(g), ts=lambda l: stamp(l, e["ts"]), t=hm(until))
        else:
            self.say(e["user"], "in", self._open(g), g=self._g(g), t=hm(self.ask_at(g)))
        if not quiet:
            self.admins("a_in", self._open(g), skip=(e["user"], by), who=e["name"], ts=lambda l: stamp(l, e["ts"]), g=self._g(g), next=lambda l: t(l, "a_wait_t", t=hm(until)) if until else "")
        self.touch(gid)

    def _out(self, e, why):
        self.d.x("update entries set state='out',why=?,offer=null where id=?", why, e["id"])
        self.touch(e["game"])

    def fill(self, gid, quiet=False):
        """Give free places to the reserve, first come first served."""
        g = self.game(gid)
        if not self._auto(g):
            return
        before = self.people(gid, "reserve")
        while self.d.val("select count(*) from entries where game=? and state='main'", gid) < g["seats"]:
            r = self.people(gid, "reserve")
            if not r:
                break
            self._enter(g, r[0], quiet=quiet)
            quiet = False      # only the first one has been named
        self._shift(g, before)

    def _next(self, g):
        r = self.people(g["id"], "reserve")

        def f(l):
            if not r:
                return t(l, "a_nores")
            a = {"who": r[0]["name"], "ts": stamp(l, r[0]["ts"])}
            if not self._auto(g):
                return t(l, "a_pick", **a)
            return t(l, "a_auto", t=hm(self._until(g)), **a) if g["asked"] and r[0]["user"] > 0 else t(l, "a_auto0", **a)
        return f

    # ---------- player actions
    def join(self, gid, uid, by_admin=False):
        with self.d.tx():
            g, now = self.game(gid), self.now()
            if not self.is_open(g):
                raise Err("closed")
            if self.mine(gid, uid):
                raise Err("already")
            if self.d.val("select count(*) from entries where game=? and user=? and ts>?", gid, uid, now - H) >= OFTEN:
                raise Err("often")
            main, res = self.people(gid, "main"), self.people(gid, "reserve")
            full = len(main) >= g["seats"]
            late = [e for e in main if e["late"]] if g["auto"] and not res else []
            state = "main" if not full and not res else "reserve"
            # inside the confirmation window signing up is itself a confirmation
            yes = "yes" if g["asked"] and state == "main" else ""
            pos = (max([e["pos"] for e in main], default=0) + 1) if state == "main" else 0
            eid = self.d.x("insert into entries(game,user,ts,state,pos,confirm,reminded) values(?,?,?,?,?,?,?)", gid, uid, now, state, pos, yes, int(self._soon(g, uid))).lastrowid
            self.touch(gid)
            if state == "main":
                self.say(uid, "joined_now" if g["asked"] else "joined", self._open(g), g=self._g(g), t=hm(self.ask_at(g)))
            elif full and late:
                # someone never confirmed and the reserve was empty: the newcomer takes that place
                old = late[-1]
                self._out(old, "late")
                self.say(old["user"], "lost", self._open(g), g=self._g(g), t=hm(g["deadline"]))
                self.d.x("update entries set state='main',pos=?,confirm='yes' where id=?", old["pos"], eid)
                self.say(uid, "joined_now", self._open(g), g=self._g(g))
            else:
                self.say(uid, "reserve", self._open(g), g=self._g(g), n=len(res) + 1)
            return eid

    def leave(self, gid, uid, by_admin=False):
        with self.d.tx():
            g, e = self.game(gid), self.mine(gid, uid)
            if not e:
                raise Err("not_in")
            if not self.is_open(g):
                raise Err("closed")
            before = self.people(gid, "reserve")
            self._out(e, "removed" if by_admin else "left")
            nxt = self._next(g) if e["state"] == "main" and not by_admin else None
            self.say(uid, "removed" if by_admin else "left", self._open(g), tail=nxt, g=self._g(g))
            if e["state"] == "main":
                if not by_admin:
                    self.admins("a_left", self._open(g), skip=(uid,), who=e["name"], g=self._g(g), next=nxt)
                self.fill(gid, quiet=not by_admin)
            else:
                self._shift(g, before)

    def _soon(self, g, uid):
        """The reminder is near or already due: whoever has just answered needs no second message."""
        return self.now() >= g["start"] - (self.d.val("select remind_h from users where id=?", uid) or 2) * H - 1800

    def confirm(self, eid, uid=None):
        """uid is None when the organiser confirms for a player."""
        with self.d.tx():
            e = self.d.one("select e.*,u.name from entries e join users u on u.id=e.user where e.id=?", eid)
            if not e or (uid is not None and e["user"] != uid):
                raise Err("not_found")
            g = self.game(e["game"])
            if e["state"] != "main" or not self.is_open(g):
                raise Err("closed")
            if e["confirm"] == "yes":
                return g["id"]
            if not g["asked"]:      # an old button after the game was moved
                raise Err("early")
            self.d.x("update entries set confirm='yes',offer=null,late=0,reminded=? where id=?", int(self._soon(g, e["user"])), eid)
            self.touch(g["id"])
            m = self.people(g["id"], "main")
            y = sum(p["confirm"] == "yes" for p in m)
            self.say(e["user"], "yes", self._open(g), tail=lambda l: t(l, "a_full" if y == len(m) == g["seats"] else "a_count", y=y, n=g["seats"]), g=self._g(g))
            if uid is not None:
                if y == len(m) == g["seats"]:
                    self.admins("a_all", self._open(g), skip=(uid,), g=self._g(g), y=y, n=g["seats"])
                else:
                    self.admins("a_yes", self._open(g), skip=(uid,), who=e["name"], g=self._g(g), y=y, n=g["seats"])
            return g["id"]

    # ---------- organiser actions
    def promote(self, res_id, out_id=None, by=None):
        """Put a chosen reserve player in: into a free place or instead of out_id."""
        with self.d.tx():
            e = self.d.one("select e.*,u.name from entries e join users u on u.id=e.user where e.id=?", res_id)
            if not e or e["state"] != "reserve":
                raise Err("not_found")
            g = self.game(e["game"])
            if not self.is_open(g):
                raise Err("closed")
            before, pos = self.people(g["id"], "reserve"), None
            if out_id:
                o = self.d.one("select * from entries where id=? and game=? and state='main'", out_id, g["id"])
                if not o:
                    raise Err("not_found")
                self._out(o, "replaced")
                self.say(o["user"], "replaced", self._open(g), g=self._g(g))
                pos = o["pos"]
            elif len(self.people(g["id"], "main")) >= g["seats"]:
                raise Err("full")
            self._enter(g, e, pos, by)
            self._shift(g, before)

    @staticmethod
    def _span(f):
        if not 600 <= f["end"] - f["start"] <= 12 * H:
            raise Err("span")

    def create(self, f, by):
        with self.d.tx():
            if f["start"] < self.now() + 600:
                raise Err("past")
            self._span(f)
            gid = self.d.x("insert into games(type,title,loc,start,\"end\",seats,fee,ask,auto,repeat,created,by,offer) values(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           f["type"], f["title"], f["loc"], f["start"], f["end"], f["seats"], f["fee"], f["ask"], f["auto"], f["repeat"], self.now(), by, f.get("offer", OFFER)).lastrowid
            g = self.game(gid)
            for u in self.d.all("select id from users where n_new=1 and dm=1 and id>0 and id!=?", by):
                self.say(u["id"], "new", [[["b_join", f"j:{gid}"], ["b_open", f"open:{gid}"]]], g=self._g(g), n=g["seats"])
            return gid

    def edit(self, gid, f):
        with self.d.tx():
            old = self.game(gid)
            if not self.is_open(old):
                raise Err("closed")
            if f["start"] < self.now() + 600:
                raise Err("past")
            self._span(f)
            self.d.x("update games set type=?,title=?,loc=?,start=?,\"end\"=?,seats=?,fee=?,ask=?,auto=?,repeat=?,offer=?,dirty=1 where id=?",
                     f["type"], f["title"], f["loc"], f["start"], f["end"], f["seats"], f["fee"], f["ask"], f["auto"], f["repeat"], f.get("offer", old["offer"]), gid)
            g = self.game(gid)
            if (g["start"], g["end"], g["loc"]) != (old["start"], old["end"], old["loc"]):
                for e in self.people(gid, "main") + self.people(gid, "reserve"):
                    self.say(e["user"], "moved", self._open(g), old=self._g(old), g=self._g(g))
            if g["start"] != old["start"] or (g["ask"] != old["ask"] and not old["asked"]):
                # a new time needs new answers
                self.d.x("update games set asked=0,deadline=null,nudged=0,closed=0,reminded=0 where id=?", gid)
                self.d.x("update entries set confirm='',offer=null,late=0,reminded=0 where game=? and state='main'", gid)
            # fewer seats: the latest sign-ups go to the reserve, keeping their sign-up time
            m = sorted(self.people(gid, "main"), key=lambda e: e["ts"])
            for e in m[g["seats"]:]:
                self.d.x("update entries set state='reserve',confirm='',offer=null,late=0 where id=?", e["id"])
            if m[g["seats"]:]:
                r = [x["id"] for x in self.people(gid, "reserve")]
                for e in m[g["seats"]:]:
                    self.say(e["user"], "reserve", self._open(g), g=self._g(g), n=r.index(e["id"]) + 1)
            self.fill(gid)

    def cancel(self, gid):
        with self.d.tx():
            g = self.game(gid)
            if g["status"] != "open":
                raise Err("closed")
            self.d.x("update games set status='cancelled',repeat=0,dirty=1 where id=?", gid)
            for e in self.people(gid, "main") + self.people(gid, "reserve"):
                self.say(e["user"], "cancel", g=self._g(g))

    def guest(self, gid, name):
        with self.d.tx():
            uid = min(self.d.val("select min(id) from users") or 0, 0) - 1
            self.d.x("insert into users(id,name,created) values(?,?,?)", uid, name, self.now())
            return self.join(gid, uid, True)

    # ---------- match scores: one player writes, the other confirms, the organiser settles a dispute
    def match(self, mid):
        m = self.d.one("select m.*,x.name an,y.name bn from matches m join users x on x.id=m.a join users y on y.id=m.b where m.id=? and m.state!='off'", mid)
        if not m:
            raise Err("not_found")
        return m

    def can_score(self, g):
        return g["type"] == "practice" and g["status"] != "cancelled" and g["start"] <= self.now() < g["end"] + 24 * H

    @staticmethod
    def _res(sa, sb):
        if sa == sb or not (0 <= sa <= 9 and 0 <= sb <= 9):
            raise Err("draw")

    @staticmethod
    def _s(m, sa=None, sb=None):
        return f"{m['an']} {m['sa'] if sa is None else sa}:{m['sb'] if sb is None else sb} {m['bn']}"

    def _tell(self, uid, key, m, kb=None, admin=0, **k):
        self.say(uid, key, kb, admin=admin, match=m["id"], duel=[m["an"], m["bn"], m["sa"], m["sb"]], **({"s": self._s(m)} | k))

    def _question(self, mid):
        m = self.match(mid)
        self._tell(m["turn"], "m_ask2" if m["round"] else "m_ask", m, [[["b_wrong", f"x:{mid}"], ["b_right", f"v:{mid}"]]], who=m["an"] if m["by"] == m["a"] else m["bn"], t=hm(m["until"]))

    def _count(self, mid, tell, key="m_ok"):
        self.d.x("update matches set state='ok',turn=null,until=null,done=? where id=?", self.now(), mid)
        m = self.match(mid)
        for u in tell:
            self._tell(u, key, m, [[["b_open", f"open:{m['game']}"]]])

    def _dispute(self, mid):
        self.d.x("update matches set state='dispute',turn=null,until=null where id=?", mid)
        m = self.match(mid)
        g, name = self.game(m["game"]), lambda u: m["an"] if u == m["a"] else m["bn"]
        other = m["b"] if m["by"] == m["a"] else m["a"]

        def x(l):
            one = t(l, "m_one", who=name(m["by"]), s=f"{m['sa']}:{m['sb']}")
            return one + "\n" + (t(l, "m_one", who=name(other), s=f"{m['pa']}:{m['pb']}") if m["pa"] is not None else t(l, "m_not", who=name(other)))
        for u in self.d.all("select id from users where admin=1"):
            self._tell(u["id"], "m_adm", m, [[["b_fix", f"open:m{mid}"]]], admin=1, g=self._g(g), x=x)

    def score(self, gid, uid, rival, mine, his):
        """uid writes the result of a match with rival: sets won by each."""
        with self.d.tx():
            g = self.game(gid)
            if not self.can_score(g):
                raise Err("closed")
            if uid == rival or not all((self.mine(gid, u) or {}).get("state") == "main" for u in (uid, rival)):
                raise Err("not_in")
            self._res(mine, his)
            if self.d.val("select count(*) from matches where game=? and state='off' and a=? and created>?", gid, uid, self.now() - H) >= OFTEN:
                raise Err("often")
            live = self.d.one("select * from matches where game=? and state in ('wait','no') and ((a=? and b=?) or (a=? and b=?))", gid, uid, rival, rival, uid)
            if live:
                if live["turn"] == uid:      # both wrote at the same time: this is the answer
                    self.counter(live["id"], uid, mine, his)
                    return live["id"]
                raise Err("pending")
            now, until = self.now(), self.now() + REPLY
            mid = self.d.x("insert into matches(game,a,b,sa,sb,state,by,turn,until,created) values(?,?,?,?,?,'wait',?,?,?,?)", gid, uid, rival, mine, his, uid, rival, until, now).lastrowid
            if rival < 0:
                self._count(mid, [])
            else:
                self._question(mid)
            return mid

    def _mine(self, mid, uid, *states):
        m = self.match(mid)
        if m["state"] not in states or m["turn"] != uid:
            raise Err("closed" if uid in (m["a"], m["b"]) else "not_found")
        return m

    def agree(self, mid, uid):
        with self.d.tx():
            m = self._mine(mid, uid, "wait", "no")
            self._count(mid, [m["by"]])

    def disagree(self, mid, uid, tell=True):
        with self.d.tx():
            m = self._mine(mid, uid, "wait")
            if m["round"]:
                return self._dispute(mid)
            until = self.now() + ARGUE
            self.d.x("update matches set state='no',until=? where id=?", until, mid)
            if tell:
                self._tell(uid, "m_no", m, [[["b_fix", f"open:m{mid}"]]], t=hm(until))

    def counter(self, mid, uid, mine, his):
        """The other player answers with a score of their own."""
        with self.d.tx():
            m = self._mine(mid, uid, "wait", "no")
            self._res(mine, his)
            sa, sb = (mine, his) if uid == m["a"] else (his, mine)
            if (sa, sb) == (m["sa"], m["sb"]):
                return self._count(mid, [m["by"]])
            self.d.x("update matches set pa=sa,pb=sb,sa=?,sb=?,by=?,turn=?,state='wait',round=round+1,until=? where id=?", sa, sb, uid, m["by"], self.now() + REPLY, mid)
            if m["round"]:
                self._dispute(mid)
            else:
                self._question(mid)

    def withdraw(self, mid, uid):
        with self.d.tx():
            m = self.match(mid)
            if m["by"] != uid or m["state"] not in ("wait", "no") or m["round"]:
                raise Err("closed")
            self.d.x("update matches set state='off',turn=null where id=?", mid)

    def set_score(self, mid, sa, sb):
        """The organiser's word is final."""
        with self.d.tx():
            m = self.match(mid)
            self._res(sa, sb)
            if m["state"] == "ok" and (sa, sb) == (m["sa"], m["sb"]):
                return
            self.d.x("update matches set sa=?,sb=? where id=?", sa, sb, mid)
            self._count(mid, [m["a"], m["b"]], "m_set")

    def drop_score(self, mid):
        self.match(mid)
        self.d.x("update matches set state='off',turn=null,until=null where id=?", mid)

    # ---------- clock
    def tick(self):
        now = self.now()
        for m in self.d.all("select id,state,a,b from matches where state in ('wait','no') and until<=?", now):
            self._try(lambda: self._count(m["id"], [m["a"], m["b"]]) if m["state"] == "wait" else self._dispute(m["id"]))
        for row in self.d.all("select id from games where status='open'"):
            self._try(lambda: self._tick(self.game(row["id"]), now))
        self.d.x("delete from outbox where sent!=0 and created<?", now - 90 * 24 * H)

    def _try(self, f):
        """One broken row must not stop the clock for all the others."""
        try:
            with self.d.tx():
                f()
        except Exception:
            log.exception("tick")

    def _tick(self, g, now):
        gid = g["id"]
        if now >= g["start"]:
            if now < g["end"]:
                return      # being played right now
            if g["repeat"]:
                self._again(g)
            self.d.x("update games set status='done',repeat=0,dirty=1 where id=?", gid)
            m = self.people(gid, "main")
            if g["type"] == "practice" and len(m) > 1 and now < g["end"] + H:
                for e in m:
                    if not self.d.val("select 1 from matches where game=? and ? in (a,b) and state!='off'", gid, e["user"]):
                        self.say(e["user"], "play", [[["b_score", f"open:s{gid}"]]], g=self._g(g))
            return
        if not g["asked"] and now >= self.ask_at(g):
            dl = min(max(self.ask_at(g) + WINDOW, now + 1800), g["start"] - 600)
            self.d.x("update games set asked=1,deadline=? where id=?", dl, gid)
            g = self.game(gid)
            m = self.people(gid, "main")
            for e in m:
                guest = e["user"] < 0
                self.d.x("update entries set confirm=? where id=?", "yes" if guest else "wait", e["id"])
                self.say(e["user"], "ask", self._yn(e["id"]), entry=e["id"], g=self._g(g), t=hm(dl))
            self.touch(gid)
            return
        if not g["asked"]:
            return
        # reserve players who did not answer in time
        for e in self.people(gid, "main"):
            if e["confirm"] == "wait" and e["offer"] and now >= e["offer"]:
                self._out(e, "expired")
                nxt = self._next(g)
                self.say(e["user"], "expired", self._open(g), tail=nxt, g=self._g(g))
                self.admins("a_exp", self._open(g), skip=(e["user"],), who=e["name"], g=self._g(g), next=nxt)
                self.fill(gid, quiet=True)
        wait = [e for e in self.people(gid, "main") if e["confirm"] == "wait" and not e["offer"]]
        if not g["nudged"] and now >= g["deadline"] - 1800:
            self.d.x("update games set nudged=1 where id=?", gid)
            if wait and now < g["deadline"] - 300:
                y, r = sum(e["confirm"] == "yes" for e in self.people(gid, "main")), len(self.people(gid, "reserve"))
                for e in wait:
                    rest = ", ".join(x["name"] for x in wait if x["id"] != e["id"])
                    self.say(e["user"], "nudge", self._yn(e["id"]), entry=e["id"], tail=lambda l: t(l, "a_rest", y=y, n=g["seats"], who=rest, r=r) if rest else t(l, "a_count", y=y, n=g["seats"]), g=self._g(g), t=hm(g["deadline"]))
                self.admins("a_wait", self._open(g), skip={e["user"] for e in wait}, g=self._g(g), y=y, n=g["seats"], who=", ".join(e["name"] for e in wait), r=r)
        if not g["closed"] and now >= g["deadline"]:
            self.d.x("update games set closed=1 where id=?", gid)
            if wait:
                self._close(g, wait)
        for e in self.people(gid, "main"):
            if e["confirm"] == "yes" and not e["reminded"] and e["user"] > 0:
                u = self.d.one("select n_remind,remind_h from users where id=?", e["user"])
                if now >= g["start"] - u["remind_h"] * H:
                    self.d.x("update entries set reminded=1 where id=?", e["id"])
                    if u["n_remind"]:
                        self.say(e["user"], "remind", self._open(g), g=self._g(g), addr=g["loc_addr"])

    def _close(self, g, wait):
        gid = g["id"]
        res = self.people(gid, "reserve")
        # the latest sign-ups lose the place first if the reserve is shorter than the list of silent players
        gone = sorted(wait, key=lambda e: -e["ts"])[:len(res)] if self._auto(g) else []
        keep = [e for e in wait if e not in gone]

        def nxt(l):
            if not self._auto(g):
                return self._next(g)(l) if res else t(l, "a_late_keep")
            return " ".join(([t(l, "a_late_auto", who=", ".join(r["name"] for r in res[:len(gone)]), t=hm(self._until(g)))] if gone else []) + ([t(l, "a_late_keep")] if keep else []))

        def tail(e):
            rest = ", ".join(x["name"] for x in wait if x["id"] != e["id"])
            return lambda l: (t(l, "a_silent", who=rest) + " " + nxt(l)) if rest else ""
        self.admins("a_late", self._open(g), skip={e["user"] for e in wait}, g=self._g(g), who=", ".join(e["name"] for e in wait), next=nxt)
        for e, r in zip(gone, res):
            self._out(e, "late")
            self.say(e["user"], "lost", self._open(g), tail=tail(e), g=self._g(g), t=hm(g["deadline"]))
            self._enter(g, r, e["pos"], quiet=True)
        self._shift(g, res)
        for e in keep:
            self.d.x("update entries set late=1 where id=?", e["id"])
            self.say(e["user"], "late", self._yn(e["id"]), entry=e["id"], tail=tail(e), g=self._g(g))

    def _again(self, g):
        """Weekly game: same local time next week (survives the clock change)."""
        d, k, nx = loc(g["start"]), 0, 0
        while nx <= self.now() + 600:      # after a long stop of the server the series goes on from the nearest week
            k += 7
            nx = (d.replace(tzinfo=None) + timedelta(days=k)).replace(tzinfo=d.tzinfo).timestamp()
        self.create({**{x: g[x] for x in ("type", "title", "loc", "seats", "fee", "ask", "auto", "offer")}, "repeat": 1, "start": nx, "end": nx + g["end"] - g["start"]}, g["by"] or 0)
