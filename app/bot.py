"""Telegram side: long polling, buttons, outbox delivery and the live post in the club chat."""
import asyncio
import json
import logging
from html import escape

import httpx

from .core import Err
from .texts import KIND, T, day, hm, line, t

log = logging.getLogger("ttcb.bot")


class Bot:
    def __init__(self, core, token, app_url, owners):
        self.c, self.d = core, core.d
        self.base = f"https://api.telegram.org/bot{token}/"
        self.app_url, self.owners = app_url, owners
        self.h = httpx.AsyncClient(timeout=httpx.Timeout(20, read=65))
        self.name = self.d.get("bot", "")
        self.last_edit = {}

    async def api(self, m, **k):
        try:
            r = (await self.h.post(self.base + m, json=k)).json()
        except (httpx.HTTPError, ValueError) as e:
            # never log the exception text: it can carry the URL with the token
            return {"ok": False, "error_code": 0, "description": type(e).__name__}
        if not r.get("ok") and r.get("error_code") not in (403, 429):
            log.warning("%s: %s", m, r.get("description"))
        return r

    # ---------- keyboards
    def kb(self, rows, lang="ru"):
        out = []
        for row in rows:
            line_ = []
            for b in row:
                do = b["do"]
                if do.startswith("open:"):
                    line_.append({"text": b["text"], "web_app": {"url": f"{self.app_url}/?g={do[5:]}"}})
                elif do.startswith("url:"):
                    line_.append({"text": b["text"], "url": do[4:]})
                else:
                    line_.append({"text": b["text"], "callback_data": do})
            out.append(line_)
        return {"inline_keyboard": out}

    # ---------- users
    def user(self, f, dm=None):
        """Create or refresh a user from Telegram data that Telegram itself has vouched for."""
        name = " ".join(x for x in (f.get("first_name", ""), f.get("last_name", "")) if x).strip()[:64] or "Player"
        un, lc = f.get("username", "") or "", (f.get("language_code") or "")[:2]
        lang = "ru" if lc in ("ru", "uk", "be", "kk") else "sr" if lc in ("sr", "hr", "bs") else "en" if lc else "ru"
        own = int(un.lower() in self.owners if un else 0)
        self.d.x("insert into users(id,name,username,photo,lang,admin,created) values(?,?,?,?,?,?,?) "
                 "on conflict(id) do update set name=excluded.name,username=excluded.username,"
                 "photo=case when excluded.photo!='' then excluded.photo else photo end,admin=max(admin,excluded.admin)",
                 f["id"], name, un, f.get("photo_url", "") or "", lang, own, self.c.now())
        if dm is not None:
            self.d.x("update users set dm=? where id=?", dm, f["id"])
        return self.d.one("select * from users where id=?", f["id"])

    # ---------- updates
    async def setup(self):
        me = await self.api("getMe")
        if not me.get("ok"):
            return False
        self.name = me["result"]["username"]
        self.d.put("bot", self.name)
        await self.api("deleteWebhook", drop_pending_updates=False)
        await self.api("setChatMenuButton", menu_button={"type": "web_app", "text": "TTCB", "web_app": {"url": self.app_url + "/"}})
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
            return
        m = u.get("message") or {}
        txt, f, chat = m.get("text", ""), m.get("from"), m.get("chat", {})
        if not f or f.get("is_bot"):
            return
        if chat.get("type") == "private":
            me = self.user(f, 1)
            arg = txt.split(" ", 1)[1].strip() if txt.startswith("/start ") else ""
            if arg[:1] == "g" and arg[1:].isdigit():
                try:
                    g = self.c.game(int(arg[1:]))
                except Err:
                    g = None
                if g:
                    rows = [[{"text": t(me["lang"], "b_open"), "do": f"open:{g['id']}"}]]
                    if self.c.is_open(g) and not self.c.mine(g["id"], me["id"]):
                        rows.insert(0, [{"text": t(me["lang"], "b_join"), "do": f"j:{g['id']}"}])
                    return await self.api("sendMessage", chat_id=f["id"], text=line(me["lang"], g), reply_markup=self.kb(rows))
            langs = [{"text": n, "callback_data": "l:" + k} for k, n in (("ru", "Русский"), ("en", "English"), ("sr", "Srpski"))]
            k = self.kb([[{"text": t(me["lang"], "b_open"), "do": "open:0"}]])
            k["inline_keyboard"].append(langs)
            return await self.api("sendMessage", chat_id=f["id"], text=t(me["lang"], "hello"), reply_markup=k)
        # in the club chat: an organiser writes /here and the bot posts games there from now on
        if chat.get("type") in ("group", "supergroup") and txt.split("@")[0].strip() == "/here":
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

        if act == "l" and arg in ("ru", "en", "sr"):
            self.d.x("update users set lang=? where id=?", arg, uid)
            await ans("c_ok")
            k = self.kb([[{"text": t(arg, "b_open"), "do": "open:0"}]])
            return await self.api("editMessageText", chat_id=uid, message_id=q["message"]["message_id"], text=t(arg, "hello"), reply_markup=k)
        if not arg.isdigit():
            return await ans()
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
        except Err as e:
            await ans({"already": "c_already", "closed": "e_closed"}.get(str(e), "c_over"), show_alert=True)
        else:
            await ans("c_ok")
        if private:
            await self.api("editMessageReplyMarkup", chat_id=uid, message_id=q["message"]["message_id"], reply_markup={"inline_keyboard": []})

    # ---------- delivery
    async def deliver(self):
        while True:
            m = self.d.one("select o.*,u.dm from outbox o join users u on u.id=o.user where o.sent=0 order by o.id limit 1")
            if not m:
                await asyncio.sleep(.7)
                continue
            if not m["dm"]:
                self.d.x("update outbox set sent=2 where id=?", m["id"])   # stays readable in the app
                continue
            k = {"reply_markup": self.kb(json.loads(m["kb"]))} if m["kb"] else {}
            r = await self.api("sendMessage", chat_id=m["user"], text=m["text"], **k)
            if r.get("ok"):
                self.d.x("update outbox set sent=1 where id=?", m["id"])
            elif r.get("error_code") == 429:
                await asyncio.sleep(r.get("parameters", {}).get("retry_after", 3) + 1)
                continue
            elif r.get("error_code") == 403:
                self.d.x("update users set dm=0 where id=?", m["user"])
            elif m["tries"] >= 4 or r.get("error_code") == 400:
                self.d.x("update outbox set sent=3 where id=?", m["id"])
            else:
                self.d.x("update outbox set tries=tries+1 where id=?", m["id"])
                await asyncio.sleep(3)
            await asyncio.sleep(.05)

    # ---------- live post in the chat
    def _thread(self):
        th = int(self.d.get("thread", 0))
        return {"message_thread_id": th} if th else {}

    def post(self, g):
        main, res = self.c.people(g["id"], "main"), self.c.people(g["id"], "reserve")
        name = g["title"] or KIND[g["type"]][0]
        s = f"<b>{escape(name)}</b>\n{day('ru', g['start'])}, {hm(g['start'])}\n<a href=\"{escape(g['loc_map'], True)}\">{escape(g['loc_name'])}</a>, {escape(g['loc_addr'])}\n"
        s += (f"{g['fee']} RSD наличными на месте" if g["fee"] else "Бесплатно") + f"\n\n<b>Идут {len(main)} из {g['seats']}</b>\n"
        s += "\n".join(f"{i}. {escape(e['name'])}" + (" ✓" if e["confirm"] == "yes" and g["asked"] else "") for i, e in enumerate(main, 1))
        if res:
            s += "\n\n<b>Резерв</b>\n" + "\n".join(f"{i}. {escape(e['name'])}" for i, e in enumerate(res, 1))
        if g["status"] == "cancelled":
            s = f"<b>Игра отменена</b>\n\n<s>{escape(name)}, {day('ru', g['start'])}, {hm(g['start'])}</s>"
        rows = []
        if self.c.is_open(g):
            full = len(main) >= g["seats"] or res
            rows = [[{"text": T["b_res" if full else "b_join"][0], "callback_data": f"j:{g['id']}"}], [{"text": "Подробнее", "url": f"https://t.me/{self.name}?start=g{g['id']}"}]]
        return s[:4000], {"inline_keyboard": rows}

    async def posts(self):
        while True:
            await asyncio.sleep(3)
            chat = self.d.get("chat")
            if not chat or not self.name:
                continue
            for row in self.d.all("select id from games where dirty=1 and (status='open' or msg is not null)"):
                g = self.c.game(row["id"])
                self.d.x("update games set dirty=0 where id=?", g["id"])
                text, kb = self.post(g)
                k = dict(chat_id=int(chat), text=text, parse_mode="HTML", reply_markup=kb, link_preview_options={"is_disabled": True})
                if g["msg"]:
                    r = await self.api("editMessageText", message_id=g["msg"], **k)
                    if r.get("error_code") == 400 and "not found" in r.get("description", ""):
                        self.d.x("update games set msg=null,dirty=1 where id=?", g["id"])
                else:
                    r = await self.api("sendMessage", **k, **self._thread())
                    if r.get("ok"):
                        self.d.x("update games set msg=? where id=?", r["result"]["message_id"], g["id"])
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
