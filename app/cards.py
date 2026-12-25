"""Pictures for the bot's messages: a rendered background plus the time, date and place of the game."""
import hashlib
import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .texts import LANGS, day, hm, kind

ART = Path(__file__).parent / "art"
INK, WHITE, PINK = "#171717", "#ffffff", "#F64A96"
VER = "3"

# message key -> background ("game": by type of the game), label ru / en / sr
LOOK = {
    "ask": ("pink", "Придёте?", "Coming?", "Dolazite?"), "nudge": ("pink", "Ждём ответ", "Answer needed", "Čekamo odgovor"),
    "yes": ("game", "Ждём вас", "See you there", "Vidimo se"), "joined": ("game", "Вы записаны", "You’re in", "Prijavljeni ste"),
    "joined_now": ("game", "Вы записаны", "You’re in", "Prijavljeni ste"), "in": ("game", "Вы в игре", "You’re in", "Igrate"),
    "offer": ("orange", "Есть место", "A spot for you", "Ima mesta"), "reserve": ("ink", "Вы в резерве", "In reserve", "U rezervi"),
    "late": ("pink", "Ещё можно успеть", "Still time", "Još stignete"), "lost": ("ink", "Место ушло резерву", "Spot given away", "Mesto je dato"),
    "remind": ("game", "Скоро игра", "Starting soon", "Uskoro"), "new": ("game", "Новая игра", "New game", "Novi termin"),
    "moved": ("orange", "Изменения", "Changed", "Promena"), "cancel": ("ink", "Отменена", "Cancelled", "Otkazano"),
    "left": ("ink", "Запись отменена", "Cancelled", "Otkazano"), "post": ("game", "", "", ""),
    "shift": ("ink", "Очередь сдвинулась", "Queue moved", "Red se pomerio"), "expired": ("ink", "Время вышло", "Time is up", "Vreme je isteklo"),
    "replaced": ("ink", "Замена", "Replaced", "Zamena"), "removed": ("ink", "Запись отменена", "Cancelled", "Otkazano"),
    "play": ("orange", "Как сыграли?", "How did it go?", "Kako je bilo?"),
    "a_wait": ("orange", "Ждём ответы", "Waiting", "Čekamo odgovore"), "a_all": ("game", "Все придут", "Everyone’s in", "Svi dolaze"),
    "a_yes": ("game", "Подтверждение", "Confirmed", "Potvrda"), "a_left": ("ink", "Минус игрок", "One out", "Otkazivanje"),
    "a_in": ("game", "Замена из резерва", "From reserve", "Iz rezerve"), "a_late": ("orange", "Время вышло", "Time is up", "Vreme je isteklo"),
    "a_exp": ("ink", "Нет ответа", "No answer", "Bez odgovora"), "off": ("ink", "Отменена", "Cancelled", "Otkazano"),
}


def font(size, w):
    f = ImageFont.truetype(str(ART / "onest.ttf"), size)
    f.set_variation_by_axes([w])
    return f


@lru_cache(8)
def back(name):
    return Image.open(ART / f"{name}.jpg").convert("RGB")


@lru_cache(2)
def logo(size):
    im = Image.open(ART / "avatar.jpg").convert("RGB")
    w = im.width
    im = im.crop((w // 9, w // 9, w - w // 9, w - w // 9)).resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    return im, m.resize((size, size), Image.LANCZOS)


def fit(d, text, size, w, width, low=30):
    f = font(size, w)
    while size > low and d.textlength(text, font=f) > width:
        size -= 2
        f = font(size, w)
    return f


def paint(bg, label, big, lines):
    im = back(bg).copy()
    d = ImageDraw.Draw(im)
    ink = INK if bg in ("pink", "orange") else WHITE
    lg, m = logo(96)
    im.paste(lg, (56, 52), m)
    if label:
        f = font(34, 640)
        w = d.textlength(label, font=f)
        d.rounded_rectangle((172, 68, 172 + w + 52, 132), 32, fill=INK if ink == INK else PINK)
        d.text((198, 100), label, font=f, fill=WHITE if ink == INK else INK, anchor="lm")
    y = 664
    for i, s in enumerate(reversed(lines)):
        top = i == len(lines) - 1
        f = fit(d, s, 46 if top else 38, 640 if top else 500, 610)
        d.text((60, y), s, font=f, fill=ink, anchor="ls")
        y -= 58
    if big:
        f = fit(d, big, 210, 760, 640, 90)
        d.text((52, y - max(18, f.getbbox(big, anchor="ls")[3] - 14)), big, font=f, fill=ink, anchor="ls")      # room for the tails of letters
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90, subsampling=0)
    return b.getvalue()


def game_card(key, lang, g):
    """g needs type, title, start, loc_name. Returns (cache key, function that makes the jpeg)."""
    bg, *lab = LOOK[key]
    if bg == "game":
        bg = "indigo" if g["type"] == "tournament" else "pink"
    lang = lang if lang in LANGS else "ru"
    a = (bg, lab[LANGS.index(lang)], hm(g["start"]), (kind(lang, g), day(lang, g["start"]) + (f", {('до', 'until', 'do')[LANGS.index(lang)]} {hm(g['end'])}" if g.get("end") else ""), g["loc_name"]))
    return hashlib.sha256(repr((VER, a)).encode()).hexdigest()[:24], lambda: paint(a[0], a[1], a[2], list(a[3]))


def hello_card(lang):
    s = {"ru": ["Играем в Белграде", "Практики и турниры"], "en": ["We play in Belgrade", "Practices and tournaments"], "sr": ["Igramo u Beogradu", "Prakse i turniri"]}[lang if lang in LANGS else "ru"]
    return hashlib.sha256(repr((VER, s)).encode()).hexdigest()[:24], lambda: paint("ink", "", "TTCB", s)


def seek_card(lang, name):
    s = {"ru": "Новый отклик", "en": "New reply", "sr": "Novi odgovor"}[lang if lang in LANGS else "ru"]
    return hashlib.sha256(repr((VER, s, name)).encode()).hexdigest()[:24], lambda: paint("indigo", s, name.split(" ")[0][:14], [name[:30]])


# a match: the numbers lie on the two drops. key -> background, label
DUEL = {
    "m_ask": ("duel", "Верный счёт?", "Is this right?", "Da li je tačno?"), "m_ask2": ("clash", "Другой счёт", "Another score", "Drugi rezultat"),
    "m_no": ("clash", "Какой счёт верный?", "What was it?", "Koji je rezultat?"), "m_ok": ("win", "Счёт засчитан", "Score counted", "Rezultat upisan"),
    "m_set": ("win", "Счёт от админа", "Set by organiser", "Upisao organizator"), "m_adm": ("clash", "Спорный счёт", "Disputed score", "Sporan rezultat"),
}


def paint_score(bg, label, a, b, sa, sb):
    won = bg == "win"
    left = sa > sb
    im = back(("winl" if left else "winr") if won else bg).copy()
    d = ImageDraw.Draw(im)
    ink = WHITE if bg == "duel" else INK
    lg, m = logo(96)
    im.paste(lg, (56, 40), m)
    f = font(34, 640)
    w = d.textlength(label, font=f)
    d.rounded_rectangle((172, 56, 172 + w + 52, 120), 32, fill=PINK if bg == "duel" else INK)
    d.text((198, 88), label, font=f, fill=INK if bg == "duel" else WHITE, anchor="lm")
    far, off = {"duel": 245, "clash": 302, "win": 0}[bg], {"duel": 371, "clash": 371, "win": 378}[bg]
    xs = ((417, 921) if left else (359, 863)) if won else (640 - far, 640 + far)
    for x, s, n, big, dark in ((xs[0], sa, a, left, False), (xs[1], sb, b, not left, False)):
        small = won and not big
        d.text((x, off), str(s), font=font(150 if small else 240, 760), fill=WHITE if small else INK, anchor="mm")
        d.text((x, 640), n, font=fit(d, n, 46, 660, 470), fill=ink, anchor="mm")
    b_ = io.BytesIO()
    im.save(b_, "JPEG", quality=90, subsampling=0)
    return b_.getvalue()


def brief(name):
    """First name, and the initial of the second one."""
    x = name.split()
    return (x[0][:16] + (f" {x[1][0]}." if len(x) > 1 else "")) if x else "?"


def score_card(key, lang, a, b, sa, sb):
    bg, *lab = DUEL[key]
    v = (bg, lab[LANGS.index(lang) if lang in LANGS else 0], brief(a), brief(b), sa, sb)
    return hashlib.sha256(repr((VER, v)).encode()).hexdigest()[:24], lambda: paint_score(*v)


STORY = {"ru": ("Победа", "Хорошая игра"), "en": ("Victory", "Good game"), "sr": ("Pobeda", "Dobra igra")}


@lru_cache(12)
def paint_story(lang, me, rival, my, his, start, place, bot):
    """The result as a full screen picture for Telegram stories: the author on the upper drop, the winner on the bigger one."""
    win = my > his
    im = back("swin" if win else "slose").copy()
    d = ImageDraw.Draw(im)
    ink = INK if win else WHITE
    lg, m = logo(120)
    im.paste(lg, (90, 236), m)
    d.text((236, 296), STORY[lang][not win], font=font(76, 720), fill=ink, anchor="lm")
    for (x, y, r), s, n, big in (((-.06, .19, .41) if win else (-.14, .34, .26), my, me, win), ((.17, -.40, .26) if win else (.05, -.22, .41), his, rival, not win)):
        cx, cy, rad = 540 + x * 960, 960 - y * 960, r * 960
        col = WHITE if win and not big else INK
        d.text((cx, cy - rad * .13), str(s), font=font(int(rad * 1.12), 760), fill=col, anchor="mm")
        d.text((cx, cy + rad * .52), brief(n), font=fit(d, brief(n), 50 if big else 40, 660, rad * 1.45, 24), fill=col, anchor="mm")
    d.text((90, 1668), day(lang, start), font=font(46, 640), fill=ink, anchor="lm")
    d.text((90, 1732), place + (f", @{bot}" if bot else ""), font=font(40, 520), fill=ink, anchor="lm")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=91, subsampling=0)
    return b.getvalue()


def week_card(games, players, matches, labels):
    """Three numbers of the week, each on its own drop."""
    v = (games, players, matches, tuple(labels))

    def make():
        im = back("week").copy()
        d = ImageDraw.Draw(im)
        lg, m = logo(96)
        im.paste(lg, (56, 40), m)
        d.text((176, 88), "Итоги недели", font=font(46, 680), fill=WHITE, anchor="lm")
        for x, y, n, s, size, w in ((270, 356, games, labels[0], 150, 250), (650, 326, players, labels[1], 190, 290), (1014, 360, matches, labels[2], 150, 240)):
            d.text((x, y), str(n), font=fit(d, str(n), size, 760, w, 80), fill=INK, anchor="mm")
            d.text((x, y + size * .68), s, font=font(34, 620), fill=INK, anchor="mm")
        b = io.BytesIO()
        im.save(b, "JPEG", quality=90, subsampling=0)
        return b.getvalue()
    return hashlib.sha256(repr((VER, "week", v)).encode()).hexdigest()[:24], make


def look_card(name, lines):
    """A request for a partner in the club chat."""
    v = (name.split(" ")[0][:14], tuple(lines))
    return hashlib.sha256(repr((VER, "look", v)).encode()).hexdigest()[:24], lambda: paint("indigo", "Ищу партнёра", v[0], list(v[1]))
