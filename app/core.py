"""Club rules: sign-up, reserve queue, confirmation, replacement. No Telegram and no HTTP here:
messages go to the outbox table, app/bot.py delivers them."""
import json
import time
from datetime import timedelta
from html import escape

from .cards import LOOK
from .texts import hm, line, loc, stamp, t

H = 3600
OFFER = 20           # minutes a reserve player has to confirm, unless the game says otherwise
WINDOW = H           # asked at start-ask, answers are due one hour later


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
    def say(self, uid, key, kb=None, admin=0, entry=None, **k):
        """kb: list of rows, each a list of [text_key, action] pairs; texts are resolved in the reader's language."""
        if uid < 0:      # guest added by the organiser, has no Telegram
            return
        lang = self.d.val("select lang from users where id=?", uid) or "ru"
        a = {n: (v(lang) if callable(v) else v) for n, v in k.items()}
        html = t(lang, key, **{n: f"<b>{escape(str(v))}</b>" if n in ("g", "old", "who") else escape(str(v)) for n, v in a.items()})
        card = ""
        if key in LOOK and "g" in k:
            card = {"key": key, **{x: k["g"].g[x] for x in ("type", "title", "start", "end", "loc_name")}}
        elif key in ("seek", "seek0"):
            card = {"key": "seek", "who": k["who"]}
        card = card and json.dumps(card, ensure_ascii=False)
        rows = [[{"text": t(lang, x), "do": y} for x, y in row] for row in kb or []]
        self.d.x("insert into outbox(user,text,kb,created,admin,entry,html,card) values(?,?,?,?,?,?,?,?)", uid, t(lang, key, **a), json.dumps(rows, ensure_ascii=False) if rows else "", self.now(), admin, entry, html, card)

    def admins(self, key, kb=None, **k):
        for u in self.d.all("select id from users where admin=1"):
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

    def _enter(self, g, e, pos=None):
        """Reserve entry e takes a place in the game."""
        gid, now = g["id"], self.now()
        if pos is None:
            pos = (self.d.val("select max(pos) from entries where game=? and state='main'", gid) or 0) + 1
        live = g["asked"]
        guest = e["user"] < 0
        until = min(now + (g["offer"] or OFFER) * 60, g["start"] - 60) if live and not guest else None
        self.d.x("update entries set state='main',pos=?,confirm=?,offer=?,late=0 where id=?", pos, ("yes" if guest else "wait") if live else "", until, e["id"])
        if until:
            self.say(e["user"], "offer", self._yn(e["id"]), entry=e["id"], g=self._g(g), ts=lambda l: stamp(l, e["ts"]), t=hm(until))
        else:
            self.say(e["user"], "in", self._open(g), g=self._g(g), t=hm(self.ask_at(g)))
        self.admins("a_in", self._open(g), who=e["name"], ts=lambda l: stamp(l, e["ts"]), g=self._g(g), next=lambda l: t(l, "a_wait_t", t=hm(until)) if until else "")
        self.touch(gid)

    def _out(self, e, why):
        self.d.x("update entries set state='out',why=?,offer=null where id=?", why, e["id"])
        self.touch(e["game"])

    def fill(self, gid):
        """Give free places to the reserve, first come first served."""
        g = self.game(gid)
        if not (self.is_open(g) and g["auto"]):
            return
        before = self.people(gid, "reserve")
        while self.d.val("select count(*) from entries where game=? and state='main'", gid) < g["seats"]:
            r = self.people(gid, "reserve")
            if not r:
                break
            self._enter(g, r[0])
        self._shift(g, before)

    def _next(self, g):
        r = self.people(g["id"], "reserve")

        def f(l):
            if not r:
                return t(l, "a_nores")
            return t(l, "a_auto") if g["auto"] else t(l, "a_pick", who=r[0]["name"], ts=stamp(l, r[0]["ts"]))
        return f

    # ---------- player actions
    def join(self, gid, uid, by_admin=False):
        with self.d.tx():
            g, now = self.game(gid), self.now()
            if not self.is_open(g):
                raise Err("closed")
            if self.mine(gid, uid):
                raise Err("already")
            main, res = self.people(gid, "main"), self.people(gid, "reserve")
            full = len(main) >= g["seats"]
            late = [e for e in main if e["late"]] if g["auto"] and not res else []
            state = "main" if not full and not res else "reserve"
            # inside the confirmation window signing up is itself a confirmation
            yes = "yes" if g["asked"] and state == "main" else ""
            pos = (max([e["pos"] for e in main], default=0) + 1) if state == "main" else 0
            eid = self.d.x("insert into entries(game,user,ts,state,pos,confirm) values(?,?,?,?,?,?)", gid, uid, now, state, pos, yes).lastrowid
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
            self.say(uid, "removed" if by_admin else "left", self._open(g), g=self._g(g))
            if e["state"] == "main":
                if not by_admin:
                    self.admins("a_left", self._open(g), who=e["name"], g=self._g(g), next=self._next(g))
                self.fill(gid)
            else:
                self._shift(g, before)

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
            # whoever answers inside their own reminder window needs no second message
            soon = self.now() >= g["start"] - (self.d.val("select remind_h from users where id=?", e["user"]) or 2) * H
            self.d.x("update entries set confirm='yes',offer=null,late=0,reminded=? where id=?", int(soon), eid)
            self.touch(g["id"])
            self.say(e["user"], "yes", self._open(g), g=self._g(g))
            m = self.people(g["id"], "main")
            y = sum(p["confirm"] == "yes" for p in m)
            if uid is not None:
                if y == len(m) == g["seats"]:
                    self.admins("a_all", self._open(g), g=self._g(g), y=y, n=g["seats"])
                else:
                    self.admins("a_yes", self._open(g), who=e["name"], g=self._g(g), y=y, n=g["seats"])
            return g["id"]

    # ---------- organiser actions
    def promote(self, res_id, out_id=None):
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
            self._enter(g, e, pos)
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

    # ---------- clock
    def tick(self):
        now = self.now()
        for row in self.d.all("select id from games where status='open'"):
            with self.d.tx():
                self._tick(self.game(row["id"]), now)

    def _tick(self, g, now):
        gid = g["id"]
        if now >= g["start"]:
            if now < g["end"]:
                return      # being played right now
            if g["repeat"]:
                self._again(g)
            self.d.x("update games set status='done',repeat=0,dirty=1 where id=?", gid)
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
                self.say(e["user"], "expired", self._open(g), g=self._g(g))
                self.admins("a_exp", self._open(g), who=e["name"], g=self._g(g), next=self._next(g))
                self.fill(gid)
        wait = [e for e in self.people(gid, "main") if e["confirm"] == "wait" and not e["offer"]]
        if not g["nudged"] and now >= g["deadline"] - 1800:
            self.d.x("update games set nudged=1 where id=?", gid)
            if wait and now < g["deadline"] - 300:
                for e in wait:
                    self.say(e["user"], "nudge", self._yn(e["id"]), entry=e["id"], g=self._g(g), t=hm(g["deadline"]))
                m = self.people(gid, "main")
                self.admins("a_wait", self._open(g), g=self._g(g), y=sum(e["confirm"] == "yes" for e in m), n=g["seats"], who=", ".join(e["name"] for e in wait), r=len(self.people(gid, "reserve")))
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
        gone = sorted(wait, key=lambda e: -e["ts"])[:len(res)] if g["auto"] else []
        keep = [e for e in wait if e not in gone]

        def nxt(l):
            if not g["auto"]:
                return self._next(g)(l) if res else t(l, "a_late_keep")
            return " ".join(([t(l, "a_late_auto")] if gone else []) + ([t(l, "a_late_keep")] if keep else []))
        self.admins("a_late", self._open(g), g=self._g(g), who=", ".join(e["name"] for e in wait), next=nxt)
        for e, r in zip(gone, res):
            self._out(e, "late")
            self.say(e["user"], "lost", self._open(g), g=self._g(g), t=hm(g["deadline"]))
            self._enter(g, r, e["pos"])
        self._shift(g, res)
        for e in keep:
            self.d.x("update entries set late=1 where id=?", e["id"])
            self.say(e["user"], "late", self._yn(e["id"]), entry=e["id"], g=self._g(g))

    def _again(self, g):
        """Weekly game: same local time next week (survives the clock change)."""
        d = loc(g["start"])
        nx = (d.replace(tzinfo=None) + timedelta(days=7)).replace(tzinfo=d.tzinfo).timestamp()
        if nx > self.now() + 600:
            self.create({**{k: g[k] for k in ("type", "title", "loc", "seats", "fee", "ask", "auto", "offer")}, "repeat": 1, "start": nx, "end": nx + g["end"] - g["start"]}, g["by"] or 0)
