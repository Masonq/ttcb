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
    "left": ("ink", "Запись отменена", "Cancelled", "Otkazano"), "post": ("game", "", "", ""), "off": ("ink", "Отменена", "Cancelled", "Otkazano"),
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
        d.text((52, y - 18), big, font=fit(d, big, 210, 760, 640, 90), fill=ink, anchor="ls")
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
