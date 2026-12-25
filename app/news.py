"""Club news: public posts of the Telegram channel, read from its web preview. Photos are kept locally,
because Telegram's image links expire."""
import asyncio
import json
import logging
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import httpx
from PIL import Image

log = logging.getLogger("ttcb.news")
VOID = {"br", "img", "hr", "input", "source", "meta", "link", "path"}
SEP = re.compile(r"\n[^\w\n]*(?:↔\ufe0f?[ ]*){2,}[^\w\n]*(?=\n|$)|\n[ ]*[-—–_=]{3,}[ ]*(?=\n|$)")


EMO = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\u2190-\u21FF\u203C\u2049\u3030\u303D\u3297\u3299\u20E3\uFE0F\u200D\U000E0020-\U000E007F]")


def tidy(s):
    """No emoji in the app. Medals and keycaps that number a list become plain numbers."""
    for a, b in (("🥇", "1. "), ("🥈", "2. "), ("🥉", "3. ")):
        s = s.replace(a, b)
    s = re.sub("([0-9])\uFE0F?\u20E3", r"\1. ", s)
    s = EMO.sub("", s)
    s = re.sub("(\x02[^\x03]*\x03)([ ]+)", r"\2\1", s)          # a space inside a link goes outside
    s = re.sub("([ ]+)\x04", "\x04\\1", s)
    s = re.sub("\x02[^\x03]*\x03\x04", "", s)                  # a link that was only an emoji
    s = "\n".join(re.sub(" {2,}", " ", x).strip() for x in s.split("\n"))
    return re.sub("\n{3,}", "\n\n", s).strip()


class Post(HTMLParser):
    """Text with links kept as \\x02url\\x03label\\x04, photo urls, date."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.photos, self.ts, self.video, self.stack = [], [], 0, "", []

    @property
    def intext(self):
        return any(x == "text" for _, x in self.stack)

    def handle_starttag(self, tag, a):
        a = dict(a)
        cls = a.get("class") or ""
        mark = ""
        if any(x == "skip" for _, x in self.stack):
            mark = "skip"
        elif "tgme_widget_message_reply" in cls or "link_preview" in cls:
            mark = "skip"
        elif "js-message_text" in cls:
            mark = "text"
        if mark != "skip":
            st = a.get("style") or ""
            if "message_photo_wrap" in cls or "message_video_thumb" in cls:
                m = re.search(r"url\('([^']+)'\)", st)
                if m:
                    self.photos.append(m[1])
            if tag == "video" and "message_video" in cls and a.get("src"):
                self.video = a["src"]
            if tag == "time" and a.get("datetime") and not self.ts:
                self.ts = datetime.fromisoformat(a["datetime"]).timestamp()
            if self.intext:
                if tag == "br":
                    self.text.append("\n")
                if tag == "a" and (a.get("href") or "").startswith(("https://", "http://")):
                    self.text.append("\x02" + a["href"] + "\x03")
                    mark = "a"
        if tag not in VOID:
            self.stack.append((tag, mark))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if self.stack[i][1] == "a":
                    self.text.append("\x04")
                del self.stack[i:]
                break

    def handle_data(self, s):
        if self.intext and not any(x == "skip" for _, x in self.stack):
            self.text.append(s)


def parse(html):
    out = []
    for b in html.split('<div class="tgme_widget_message_wrap')[1:]:
        m = re.search(r'data-post="[^"/]+/(\d+)', b)
        if not m or "service_message" in b[:600]:
            continue
        p = Post()
        p.feed('<div class="' + b)
        text = re.sub(r"\n{3,}", "\n\n", "".join(p.text).replace("\xa0", " ")).strip()
        if text or p.photos:
            out.append({"id": int(m[1]), "ts": p.ts, "text": text, "photos": p.photos[:6], "video": p.video})
    return out


def split(text):
    """The club writes Russian and English in one post. Returns (ru, en); equal when there is one language."""
    parts = [x.strip() for x in SEP.split("\n" + text) if x.strip()]
    ru = [x for x in parts if len(re.findall("[а-яё]", x, re.I)) > len(re.findall("[a-z]", re.sub("\x02.*?\x03", "", x), re.I))]
    en = [x for x in parts if x not in ru]
    r, e = "\n\n".join(ru), "\n\n".join(en)
    return (r or e), (e or r)


class News:
    def __init__(self, db, folder, channel):
        self.d, self.dir, self.ch = db, Path(folder), channel
        self.dir.mkdir(parents=True, exist_ok=True)
        self.sizes = {}
        self.h = httpx.AsyncClient(timeout=25, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (TTCB club app)"})

    async def clip(self, url, pid):
        """The channel's own video, up to 15 MB; anything bigger stays a picture."""
        f = self.dir / f"{pid}.mp4"
        host = urlparse(url).hostname or ""
        if f.exists() or not url.startswith("https://") or not host.endswith((".telesco.pe", ".cdn-telegram.org")):
            return
        part = f.with_suffix(".part")
        async with self.h.stream("GET", url) as r:
            size = 0
            with open(part, "wb") as o:
                async for b in r.aiter_bytes():
                    size += len(b)
                    if size > 15_000_000:
                        break
                    o.write(b)
        if r.status_code == 200 and size <= 15_000_000:
            part.rename(f)
        else:
            part.unlink(missing_ok=True)

    async def photo(self, url, name):
        host = urlparse(url).hostname or ""
        if not url.startswith("https://") or not host.endswith((".telesco.pe", ".cdn-telegram.org")):
            return None
        f = self.dir / name
        if not f.exists():
            r = await self.h.get(url)
            if r.status_code != 200 or len(r.content) > 5_000_000 or r.content[:2] != b"\xff\xd8":
                return None
            f.write_bytes(r.content)
        return name

    def size(self, name):
        if name not in self.sizes:
            try:
                with Image.open(self.dir / name) as im:
                    self.sizes[name] = im.size
            except OSError:
                return None
        return self.sizes[name]

    async def pull(self, pages=1):
        before = ""
        for _ in range(pages):
            r = await self.h.get(f"https://t.me/s/{self.ch}{before}")
            posts = parse(r.text) if r.status_code == 200 else []
            for p in posts:
                old = self.d.one("select photos from news where id=?", p["id"])
                names = json.loads(old["photos"]) if old else []
                if len(names) != len(p["photos"]):
                    names = [x for i, u in enumerate(p["photos"]) if (x := await self.photo(u, f"{p['id']}_{i}.jpg"))]
                if p["video"]:
                    try:
                        await self.clip(p["video"], p["id"])
                    except httpx.HTTPError:
                        pass
                self.d.x("insert into news(id,ts,text,photos,video) values(?,?,?,?,?) on conflict(id) do update set text=excluded.text,photos=excluded.photos", p["id"], p["ts"], p["text"], json.dumps(names), int(bool(p["video"])))
            if posts:      # a post deleted in the channel disappears here too
                lo, hi = posts[0]["id"], posts[-1]["id"]
                ids = ",".join(str(p["id"]) for p in posts)
                self.d.x(f"delete from news where id between ? and ? and id not in ({ids})", lo, hi)
                before = f"?before={lo}"
            else:
                break

    async def run(self):
        while True:
            try:
                await self.pull(1 if self.d.val("select count(*) from news") else 3)
            except Exception as e:
                log.warning("channel: %s", type(e).__name__)
            await asyncio.sleep(600)

    def list(self, lang, n=30):
        out = []
        for r in self.d.all("select * from news order by id desc limit ?", n):
            ru, en = split(r["text"])
            out.append({"id": r["id"], "ts": r["ts"], "text": tidy(ru if lang == "ru" else en), "photos": [[x, *z] for x in json.loads(r["photos"]) if (z := self.size(x))], "video": f"{r['id']}.mp4" if r["video"] and (self.dir / f"{r['id']}.mp4").exists() else "", "url": f"https://t.me/{self.ch}/{r['id']}"})
        return out
