"""Telegram side: long polling, buttons, outbox delivery and the live post in the club chat."""
import asyncio
import json
import logging
import re
from datetime import date, datetime
from html import escape

import httpx

STYLE = {"s": "success", "v": "success", "x": "danger", "y": "success", "j": "success", "n": "danger", "open": "primary"}

from . import cards
from .core import Err
from .texts import KIND, T, TZ, day, line, loc, span, t

log = logging.getLogger("ttcb.bot")


class Bot:
    def __init__(self, core, token, app_url, owners):
        self.c, self.d = core, core.d
        self.base = f"https://api.telegram.org/bot{token}/"
        self.app_url, self.owners = app_url, owners
        self.h = httpx.AsyncClient(timeout=httpx.Timeout(20, read=65))
        self.name = self.d.get("bot", "")
        self.week = None      # set by the app: builds the post about the week

    async def api(self, m, **k):
        try:
            r = (await self.h.post(self.base + m, json=k)).json()
        except (httpx.HTTPError, ValueError) as e:
            # never log the exception text: it can carry the URL with the token
            return {"ok": False, "error_code": 0, "description": type(e).__name__}
        if not r.get("ok") and r.get("error_code") not in (403, 429):
            log.warning("%s: %s", m, r.get("description"))
        return r

    async def pic(self, method, card, **k):
        """Send or replace a picture. Telegram keeps the file, so each card is uploaded once."""
        key, make = card
        fid = self.d.get("pic:" + key)
        edit = method == "editMessageMedia"
        for _ in range(2):
            ref = fid or "attach://p"
            body = dict(k)
            if edit:
                body["media"] = {"type": "photo", "media": ref, "caption": body.pop("caption"), "parse_mode": body.pop("parse_mode", "HTML")}
            else:
                body["photo"] = ref
            if fid:
                r = await self.api(method, **body)
                if r.get("ok") or r.get("error_code") != 400 or "file" not in r.get("description", ""):
                    return r
                fid = None      # Telegram has forgotten the file, upload again
                continue
            try:
                r = (await self.h.post(self.base + method, data={a: b if isinstance(b, str) else json.dumps(b) for a, b in body.items()}, files={"p": ("ttcb.jpg", make(), "image/jpeg")})).json()
            except (httpx.HTTPError, ValueError) as e:
                return {"ok": False, "error_code": 0, "description": type(e).__name__}
            if r.get("ok"):
                self.d.put("pic:" + key, r["result"]["photo"][-1]["file_id"])
            elif r.get("error_code") not in (403, 429):
                log.warning("%s: %s", method, r.get("description"))
            return r
        return r

    # ---------- keyboards
    def kb(self, rows, lang="ru"):
        out = []
        for row in rows:
            line_ = []
            for b in row:
                do = b["do"]
                if do.startswith("open:"):
                    line_.append({"style": "primary", "text": b["text"], "web_app": {"url": f"{self.app_url}/?g={do[5:]}"}})
                elif do.startswith("url:"):
                    line_.append({"text": b["text"], "url": do[4:]})
                else:
                    line_.append({"text": b["text"], "callback_data": do, **({"style": STYLE[do[0]]} if do[0] in STYLE else {})})
            out.append(line_)
        return {"inline_keyboard": out}

    # ---------- users
    def user(self, f, dm=None):
        """Create or refresh a user from Telegram data that Telegram itself has vouched for."""
        name = " ".join(x for x in (f.get("first_name", ""), f.get("last_name", "")) if x).strip()[:64] or "Player"
        un, lc = f.get("username", "") or "", (f.get("language_code") or "")[:2]
        lang = "ru" if lc in ("ru", "uk", "be", "kk") else "sr" if lc in ("sr", "hr", "bs") else "en" if lc else "ru"
        # a Telegram name can be given up and taken by someone else, so the owner is remembered by the number at first sight
        pin = "owner:" + un.lower()
        own = int(bool(un) and un.lower() in self.owners and self.d.get(pin, str(f["id"])) == str(f["id"]))
        if own and not self.d.get(pin):
            self.d.put(pin, f["id"])
        if un:
            self.d.x("update users set username='' where username=? collate nocase and id!=?", un, f["id"])
        inv = bool(un and self.d.x("delete from invites where username=?", un.lower()).rowcount)
        self.d.x("insert into users(id,name,username,photo,lang,admin,created) values(?,?,?,?,?,?,?) "
                 "on conflict(id) do update set name=excluded.name,username=excluded.username,"
                 "photo=case when excluded.photo!='' then excluded.photo else photo end,lang=case when ? then excluded.lang else lang end,admin=max(admin,excluded.admin)",
                 f["id"], name, un, f.get("photo_url", "") or "", lang, int(own or inv), self.c.now(), bool(lc))
        if dm is not None:
            self.d.x("update users set dm=? where id=?", dm, f["id"])
        if inv:
            self.c.say(f["id"], "made", [[["b_open", "open:0"]]])
        return self.d.one("select * from users where id=?", f["id"])

    def is_owner(self, uid):
        return any(self.d.get("owner:" + x) == str(uid) for x in self.owners)

    # ---------- updates
    async def setup(self):
        me = await self.api("getMe")
        if not me.get("ok"):
            return False
        self.name = me["result"]["username"]
        self.d.put("bot", self.name)
        await self.api("deleteWebhook", drop_pending_updates=False)
        await self.api("setChatMenuButton", menu_button={"type": "web_app", "text": "TTCB", "web_app": {"url": self.app_url + "/"}})
        for l in ("", "ru", "sr", "en"):
            lang = {"": "en"}.get(l, l)
            await self.api("setMyDescription", description=t(lang, "hello"), **({"language_code": l} if l else {}))
            await self.api("setMyShortDescription", short_description=t(lang, "short"), **({"language_code": l} if l else {}))
        if not self.d.get("avatar"):
            try:
                r = (await self.h.post(self.base + "setMyProfilePhoto", data={"photo": json.dumps({"type": "static", "photo": "attach://p"})}, files={"p": ("a.jpg", (cards.ART / "avatar.jpg").read_bytes(), "image/jpeg")})).json()
                if r.get("ok"):
                    self.d.put("avatar", 1)
                else:
                    log.warning("avatar: %s", r.get("description"))
            except (httpx.HTTPError, ValueError):
                pass
        await self.api("setMyCommands", commands=[{"command": "start", "description": "TTCB"}], scope={"type": "all_private_chats"})
        return True

    async def poll(self):
        while not await self.setup():
            log.error("getMe failed, check BOT_TOKEN; retry in 15 s")
            await asyncio.sleep(15)
        log.info("bot @%s is up", self.name)
        while True:
            r = await self.api("getUpdates", offset=int(self.d.get("offset", 0)), timeout=50, allowed_updates=["message", "callback_query", "my_chat_member"])
            if not r.get("ok"):
                await asyncio.sleep(3)
                continue
            for u in r["result"]:
                self.d.put("offset", u["update_id"] + 1)
                try:
                    await self.on(u)
                except Exception:
                    log.exception("update failed")

    async def on(self, u):
        if "callback_query" in u:
            return await self.press(u["callback_query"])
        if "my_chat_member" in u:
            m = u["my_chat_member"]
            if m["chat"]["type"] == "private":
                self.user(m["from"], int(m["new_chat_member"]["status"] == "member"))
            elif str(m["chat"]["id"]) == self.d.get("chat") and m["new_chat_member"]["status"] in ("left", "kicked"):
                self.d.put("chat", "")      # taken out of the club chat: the organiser sees the hint about /here again
            return
        m = u.get("message") or {}
        txt, f, chat = m.get("text", ""), m.get("from"), m.get("chat", {})
        if m.get("migrate_to_chat_id") and str(chat.get("id")) == self.d.get("chat"):
            self.d.put("chat", m["migrate_to_chat_id"])      # the group became a supergroup and got a new number
            return
        here = chat.get("type") in ("group", "supergroup") and txt.split("@")[0].strip() == "/here"
        if here and m.get("sender_chat"):
            await self.api("sendMessage", chat_id=chat["id"], text="Напишите /here от своего имени: сейчас вы пишете анонимно, и я не вижу, что вы админ клуба.")
            return
        if not f or f.get("is_bot"):
            return
        if chat.get("type") == "private":
            me = self.user(f, 1)
            arg = txt.split(" ", 1)[1].strip() if txt.startswith("/start ") else ""
            if re.fullmatch(r"g\d{1,12}", arg, re.A):
                try:
                    g = self.c.game(int(arg[1:]))
                except Err:
                    g = None
                if g:
                    rows = [[{"text": t(me["lang"], "b_open"), "do": f"open:{g['id']}"}]]
                    if self.c.is_open(g) and not self.c.mine(g["id"], me["id"]):
                        rows.insert(0, [{"text": t(me["lang"], "b_join"), "do": f"j:{g['id']}"}])
                    n, r = len(self.c.people(g["id"], "main")), len(self.c.people(g["id"], "reserve"))
                    return await self.pic("sendPhoto", cards.game_card("post" if g["status"] != "cancelled" else "off", me["lang"], g), chat_id=f["id"], parse_mode="HTML",
                                          caption=f"<b>{escape(line(me['lang'], g))}</b>\n{t(me['lang'], 'count', y=n, n=g['seats'], r=r)}", reply_markup=self.kb(rows))
            k = self.kb([[{"text": t(me["lang"], "b_open"), "do": "open:0"}]])
            return await self.pic("sendPhoto", cards.hello_card(me["lang"]), chat_id=f["id"], caption=t(me["lang"], "hello"), reply_markup=k)
        # in the club chat: an organiser writes /here and the bot posts games there from now on
        if here:
            me = self.user(f)
            if me["admin"]:
                self.d.put("chat", chat["id"])
                self.d.put("thread", m.get("message_thread_id") or 0 if m.get("is_topic_message") else 0)
                self.d.x("update games set msg=null,dirty=1 where status='open'")
                await self.api("sendMessage", chat_id=chat["id"], text="Готово. Новые игры буду публиковать здесь.", **self._thread())

    async def press(self, q):
        uid, data = q["from"]["id"], q.get("data", "")
        me = self.user(q["from"])
        lang, private = me["lang"], q.get("message", {}).get("chat", {}).get("type") == "private"
        act, _, arg = data.partition(":")

        async def ans(key=None, **k):
            await self.api("answerCallbackQuery", callback_query_id=q["id"], **({"text": t(lang, key)} if key else {}), **k)

        if not re.fullmatch(r"\d{1,12}", arg, re.A):
            return await ans()
        if act == "s":      # "let's play" under a request in the club chat
            try:
                self.c.reply(int(arg), uid)
            except Err as e:
                return await ans({"own": "c_own"}.get(str(e), "c_gone"), show_alert=True)
            return await ans("c_told", show_alert=True)
        try:
            if act == "j":
                if private:
                    self.d.x("update users set dm=1 where id=?", uid)
                elif not me["dm"]:
                    # the bot may not write first, so send the player through Start
                    return await ans(url=f"https://t.me/{self.name}?start=g{arg}")
                self.c.join(int(arg), uid)
            elif act == "y":
                self.c.confirm(int(arg), uid)
            elif act == "n":
                e = self.d.one("select * from entries where id=? and user=? and state='main'", int(arg), uid)
                if not e:
                    raise Err("closed")
                self.c.leave(e["game"], uid)
            elif act == "v":
                self.c.agree(int(arg), uid)
            elif act == "x":
                self.c.disagree(int(arg), uid)
        except Err as e:
            await ans({"already": "c_already", "closed": "e_closed", "early": "c_early", "often": "c_often"}.get(str(e), "c_over"), show_alert=True)
        else:
            await ans("c_ok")
        if private:
            await self.api("editMessageReplyMarkup", chat_id=uid, message_id=q["message"]["message_id"], reply_markup={"inline_keyboard": []})

    # ---------- delivery
    async def deliver(self):
        while True:
            try:
                await self._deliver()
            except Exception:      # a message that cannot be built must not silence the bot
                log.exception("delivery failed")
                self.d.x("update outbox set sent=3 where id=(select min(id) from outbox where sent=0)")
                await asyncio.sleep(3)

    async def _deliver(self):
        while True:
            m = self.d.one("select o.*,u.dm from outbox o join users u on u.id=o.user where o.sent=0 order by o.id limit 1")
            if not m:
                await asyncio.sleep(.7)
                continue
            if not m["dm"]:
                self.d.x("update outbox set sent=2 where id=?", m["id"])   # stays readable in the app
                continue
            k = {"reply_markup": self.kb(json.loads(m["kb"]))} if m["kb"] else {}
            body = m["html"] or escape(m["text"])
            if m["card"] and len(m["text"]) < 1000:      # the text under a picture is limited to 1024 characters
                g = json.loads(m["card"])
                lang = self.d.val("select lang from users where id=?", m["user"])
                card = cards.score_card(g["key"], lang, *g["duel"]) if "duel" in g else cards.seek_card(lang, g["who"]) if g["key"] == "seek" else cards.hello_card(lang) if g["key"] == "made" else cards.game_card(g["key"], lang, g)
                r = await self.pic("sendPhoto", card, chat_id=m["user"], caption=body, parse_mode="HTML", **k)
            else:
                r = await self.api("sendMessage", chat_id=m["user"], text=body, parse_mode="HTML", **k)
            if r.get("ok"):
                self.d.x("update outbox set sent=1 where id=?", m["id"])
            elif r.get("error_code") == 429:
                await asyncio.sleep(r.get("parameters", {}).get("retry_after", 3) + 1)
                continue
            elif r.get("error_code") == 403:
                self.d.x("update users set dm=0 where id=?", m["user"])
            elif r.get("error_code") == 400 or m["created"] < self.c.now() - 3 * 3600:
                self.d.x("update outbox set sent=3 where id=?", m["id"])
            else:      # no connection or Telegram is down: keep the message and try again, more and more rarely
                self.d.x("update outbox set tries=tries+1 where id=?", m["id"])
                await asyncio.sleep(min(60, 3 * 2 ** min(m["tries"], 5)))
            await asyncio.sleep(.05)

    # ---------- live post in the chat
    def _thread(self):
        th = int(self.d.get("thread", 0))
        return {"message_thread_id": th} if th else {}

    def post(self, g):
        main, res = self.c.people(g["id"], "main"), self.c.people(g["id"], "reserve")
        off = g["status"] == "cancelled"
        head = f"<b>{escape(g['title'] or KIND[g['type']][0])}</b>\n{day('ru', g['start'])}, {span(g)}\n<a href=\"{escape(g['loc_map'], True)}\">{escape(g['loc_name'])}</a>, {escape(g['loc_addr'])}\n"
        head += f"{g['fee']} RSD наличными на месте" if g["fee"] else "Бесплатно"
        if off:
            return "<b>Игра отменена</b>", {"inline_keyboard": []}, cards.game_card("off", "ru", g)

        def lists(short, most):
            def block(title, p, tick):
                nm = [(e["name"].split(" ")[0] if short else e["name"])[:28] + (" ✓" if tick and e["confirm"] == "yes" else "") for e in p]
                tail = f"\nи ещё {len(nm) - most}" if len(nm) > most else ""
                body = "\n".join(f"{i}. {escape(x)}" for i, x in enumerate(nm[:most], 1)) + tail
                return f"\n\n<b>{title}</b>" + (f"\n<blockquote expandable>{body}</blockquote>" if nm else "")
            return block(f"Идут {len(main)} из {g['seats']}", main, g["asked"]) + (block("Резерв", res, 0) if res else "")
        for short, most in ((0, 99), (1, 99), (1, 25), (1, 12)):      # a caption holds 1024 characters
            text = head + lists(short, most)
            if len(re.sub("<[^>]+>", "", text)) < 960:
                break
        rows = []
        if self.c.is_open(g):
            full = len(main) >= g["seats"] or res
            rows = [[{"text": T["b_res" if full else "b_join"][0], "callback_data": f"j:{g['id']}", "style": "primary" if full else "success"}], [{"text": "Подробнее", "url": f"https://t.me/{self.name}?start=g{g['id']}"}]]
        return text, {"inline_keyboard": rows}, cards.game_card("post", "ru", g)

    # ---------- requests for a partner in the chat
    def look(self, s):
        """Caption, keyboard and picture; a closed request keeps only a short line."""
        today = loc(self.c.now()).date().isoformat()
        days = [x for x in (s["days"] or "").split(",") if x]
        if not s["active"] or s["created"] < self.c.now() - 14 * 86400 or days and days[-1] < today:
            return "<b>Заявка закрыта</b>", {"inline_keyboard": []}, None
        d_ = [date.fromisoformat(x) for x in days if x >= today]
        if not days:
            when = "любой день"
        elif len(d_) > 2 and all(x.weekday() < 5 for x in d_):
            when = "будни"
        elif len(d_) > 1 and all(x.weekday() > 4 for x in d_):
            when = "выходные"
        else:
            when = ", ".join(day("ru", datetime(x.year, x.month, x.day, 12, tzinfo=TZ).timestamp()) for x in d_)
        part = {"m": "утром", "d": "днём", "e": "вечером"}
        when += (", " + ", ".join(part[x] for x in s["parts"])) if s["parts"] else ""
        place = s["loc_name"] or "где угодно"
        level = {"1": "начинающий", "2": "средний уровень", "3": "сильный уровень"}.get(s["level"], "")
        n = self.d.val("select count(*) from replies where seek=?", s["id"])
        cap = f"<b>{escape(s['name'])} ищет партнёра</b>\n{when[0].upper() + when[1:]}\n{escape(place[0].upper() + place[1:])}" + (f"\n{level[0].upper() + level[1:]}" if level else "") + (f"\n\n{escape(s['text'])}" if s["text"] else "") + (f"\n\nОткликнулись: {n}" if n else "")
        kb = [[{"text": "Сыграем", "callback_data": f"s:{s['id']}", "style": "success"}], [{"text": "Открыть приложение", "url": f"https://t.me/{self.name}?start=pals"}]]
        return cap, {"inline_keyboard": kb}, cards.look_card(s["name"], [when[0].upper() + when[1:34], place[0].upper() + place[1:]])

    async def looks(self, chat):
        q = "select s.*,u.name,l.name loc_name from seeks s join users u on u.id=s.user left join locations l on l.id=s.loc where "
        old = loc(self.c.now()).date().isoformat()
        for s in self.d.all(q + "s.msg is not null and s.active=1 and (s.created<? or s.days!='' and substr(s.days,-10)<?)", self.c.now() - 14 * 86400, old):
            self.d.x("update seeks set active=0,dirty=1 where id=?", s["id"])
        for s in self.d.all(q + "s.dirty=1 and (s.msg is not null or s.active=1 and s.chat=1)"):
            self.d.x("update seeks set dirty=0 where id=?", s["id"])
            cap, kb, card = self.look(s)
            if s["msg"]:
                r = await self.api("editMessageCaption", chat_id=int(chat), message_id=s["msg"], caption=cap, parse_mode="HTML", reply_markup=kb)
            elif card:
                r = await self.pic("sendPhoto", card, chat_id=int(chat), caption=cap, parse_mode="HTML", reply_markup=kb, **self._thread())
                if r.get("ok"):
                    self.d.x("update seeks set msg=? where id=?", r["result"]["message_id"], s["id"])
            else:
                continue
            if r.get("error_code") in (0, 429):
                self.d.x("update seeks set dirty=1 where id=?", s["id"])
                await asyncio.sleep(r.get("parameters", {}).get("retry_after", 5) + 1)
            await asyncio.sleep(1.1)

    # ---------- the week of the club
    async def digest(self, chat, **k):
        w = self.week and self.week.build()
        if not w:
            return None
        r = await self.pic("sendPhoto", cards.week_card(*w[1]), chat_id=chat, caption=w[0], parse_mode="HTML",
                           reply_markup={"inline_keyboard": [[{"text": "Открыть приложение", "url": f"https://t.me/{self.name}?start=week"}]]}, **k)
        return r.get("ok") or None if r.get("error_code") not in (0, 429) else False

    async def weekly(self, chat):
        key = self.week and self.week.due()
        if not key:
            return
        self.d.put("digest_week", key)      # marked first: a restart in between must not post twice
        if await self.digest(int(chat), **self._thread()) is False:
            self.d.put("digest_week", "")
            await asyncio.sleep(20)

    async def posts(self):
        while True:
            try:
                await self._posts()
            except Exception:
                log.exception("game post failed")

    async def _posts(self):
        while True:
            await asyncio.sleep(3)
            chat = self.d.get("chat")
            if not chat or not self.name:
                continue
            try:
                await self.looks(chat)
                await self.weekly(chat)
            except Exception:
                log.exception("chat post failed")
            for row in self.d.all("select id from games where dirty=1 and (status='open' or msg is not null)"):
                g = self.c.game(row["id"])
                self.d.x("update games set dirty=0 where id=?", g["id"])
                text, kb, card = self.post(g)
                k = dict(chat_id=int(chat), caption=text, parse_mode="HTML", reply_markup=kb)
                if not g["msg"]:
                    r = await self.pic("sendPhoto", card, **k, **self._thread())
                    if r.get("ok"):
                        self.d.x("update games set msg=?,art=? where id=?", r["result"]["message_id"], card[0], g["id"])
                elif g["art"] == card[0]:
                    r = await self.api("editMessageCaption", message_id=g["msg"], **k)
                else:
                    r = await self.pic("editMessageMedia", card, message_id=g["msg"], **k)
                    if r.get("ok"):
                        self.d.x("update games set art=? where id=?", card[0], g["id"])
                if r.get("error_code") == 400 and "not found" in r.get("description", ""):
                    self.d.x("update games set msg=null,dirty=1 where id=?", g["id"])
                if r.get("error_code") in (0, 429):
                    self.d.x("update games set dirty=1 where id=?", g["id"])
                    await asyncio.sleep(r.get("parameters", {}).get("retry_after", 5) + 1)
                await asyncio.sleep(1.1)

    async def clock(self):
        while True:
            try:
                self.c.tick()
            except Exception:
                log.exception("tick failed")
            await asyncio.sleep(15)
