import json
import pytest
from datetime import datetime
from app.core import Core, Err
from app.db import DB
from app.texts import TZ, T

START = datetime(2026, 12, 29, 19, 0, tzinfo=TZ).timestamp()


class W:
    def __init__(s, seats=3, players=6, **k):
        s.t = START - 86400
        s.d = DB(":memory:")
        s.c = Core(s.d, lambda: s.t)
        s.d.x("insert into users(id,name,admin,dm) values(99,'Admin',1,1)")
        for i in range(1, players + 1):
            s.d.x("insert into users(id,name,dm) values(?,?,1)", i, f"P{i}")
        s.g = s.c.create({"type": "practice", "title": "", "loc": 1, "start": START, "end": START + 7200, "seats": seats, "fee": 500, "ask": 4, "auto": 1, "repeat": 0, **k}, 99)
        s.d.x("delete from outbox")

    def join(s, *ids):
        for i in ids:
            s.t += 60
            s.c.join(s.g, i)

    def at(s, h, m=0):
        s.t = datetime(2026, 12, 29, h, m, tzinfo=TZ).timestamp()
        s.c.tick()

    def main(s): return [e["user"] for e in s.c.people(s.g, "main")]
    def res(s): return [e["user"] for e in s.c.people(s.g, "reserve")]
    def conf(s, u): return s.c.confirm(s.c.mine(s.g, u)["id"], u)
    def msgs(s, u): return [m["text"] for m in s.d.all("select text from outbox where user=? order by id", u)]


def test_texts_complete():
    import re
    for k, v in T.items():
        assert len(v) == 3, k
        assert len({tuple(sorted(set(re.findall(r"{(\w+)}", x)))) for x in v}) == 1, k


def test_queue_order_and_early_leave():
    w = W(); w.join(1, 2, 3, 4, 5)
    assert w.main() == [1, 2, 3] and w.res() == [4, 5]
    w.c.leave(w.g, 2)
    assert w.main() == [1, 3, 4] and w.res() == [5]
    assert "вы в игре" in w.msgs(4)[-1] and "номером 1" in w.msgs(5)[-1]
    with pytest.raises(Err): w.c.join(w.g, 1)


def test_full_confirmation_day():
    w = W(); w.join(1, 2, 3, 4, 5, 6)
    w.at(14, 59); assert not any("Придёте" in x for x in w.msgs(1))
    w.at(15); assert "до 16:00" in w.msgs(1)[-1]
    w.conf(1); w.c.leave(w.g, 2)                       # says no -> 4 gets an offer
    assert w.main() == [1, 3, 4] and "Подтвердите участие до 15:20" in w.msgs(4)[-1]
    assert w.c.mine(w.g, 4)["confirm"] == "wait"
    w.at(15, 10); w.conf(4)
    w.at(15, 30); assert "Ждём ваш ответ" in w.msgs(3)[-1]
    w.at(16)                                           # 3 is silent -> 5
    assert w.main() == [1, 5, 4] or w.main() == [1, 4, 5]
    assert "передано резерву" in w.msgs(3)[-1]
    w.at(16, 21)                                       # 5 is silent -> 6
    assert 5 not in w.main() and 6 in w.main() and "следующему" in w.msgs(5)[-1]
    w.conf(6)
    a = " ".join(w.msgs(99))
    for x in ("P2: запись отменена", "P4 из резерва", "Не подтвердили: P3", "P5 из резерва не ответил", "Все подтвердили: 3 из 3"):
        assert x in a, x
    w.d.x("update users set remind_h=1 where id=6")
    w.at(17); assert "Скоро игра" in w.msgs(1)[-1] and "Скоро игра" not in w.msgs(6)[-1]
    w.at(18); assert "Скоро игра" in w.msgs(6)[-1]; n = len(w.msgs(6)); w.at(18, 5); assert len(w.msgs(6)) == n
    w.at(20); assert w.c.game(w.g)["status"] == "open"
    with pytest.raises(Err): w.c.join(w.g, 2)
    w.at(21); assert w.c.game(w.g)["status"] == "done"


def test_silent_player_keeps_place_until_someone_comes():
    w = W(); w.join(1, 2, 3); w.at(15); w.conf(1); w.conf(2); w.at(16)
    assert 3 in w.main() and "место пока за вами" in w.msgs(3)[-1]
    w.join(4)
    assert sorted(w.main()) == [1, 2, 4] and w.c.mine(w.g, 4)["confirm"] == "yes"


def test_shorter_reserve_replaces_latest():
    w = W(); w.join(1, 2, 3, 4); w.at(15); w.at(16)
    assert sorted(w.main()) == [1, 2, 4]
    assert w.c.mine(w.g, 1)["late"] == 1


def test_manual_mode():
    w = W(auto=0); w.join(1, 2, 3, 4, 5); w.at(15); w.c.leave(w.g, 1)
    assert w.main() == [2, 3] and "Первый по времени: P4" in w.msgs(99)[-1]
    w.join(6); assert w.res() == [4, 5, 6]              # nobody jumps the queue
    w.c.promote(w.c.mine(w.g, 5)["id"]); assert w.main() == [2, 3, 5]
    w.conf(5); w.at(16); assert w.main() == [2, 3, 5]
    w.c.promote(w.c.mine(w.g, 4)["id"], w.c.mine(w.g, 2)["id"])
    assert w.main() == [4, 3, 5] and "Админ передал" in w.msgs(2)[-1]


def test_edit_and_cancel():
    w = W(); w.join(1, 2, 3, 4)
    f = {"type": "practice", "title": "", "loc": 2, "start": START, "end": START + 7200, "seats": 2, "fee": 0, "ask": 3, "auto": 1, "repeat": 0}
    w.c.edit(w.g, f)
    assert w.main() == [1, 2] and w.res() == [3, 4] and "Kocić" in w.msgs(1)[-1]
    w.c.edit(w.g, {**f, "seats": 4}); assert w.main() == [1, 2, 3, 4]
    w.c.cancel(w.g); assert "Игра отменена" in w.msgs(4)[-1]
    with pytest.raises(Err): w.c.join(w.g, 5)


def test_move_after_asked_asks_again():
    w = W(); w.join(1); w.at(15); w.conf(1)
    g = w.c.game(w.g)
    w.c.edit(w.g, {**{k: g[k] for k in ("type", "title", "loc", "seats", "fee", "ask", "auto", "repeat")}, "start": START + 86400, "end": START + 90000})
    assert w.c.mine(w.g, 1)["confirm"] == ""
    w.t = START + 86400 - 4 * 3600; w.c.tick()
    assert "Придёте" in w.msgs(1)[-1]


def test_weekly_and_guest_and_window_join():
    w = W(repeat=1); w.join(1); w.c.guest(w.g, "Гость")
    w.at(15); assert w.c.people(w.g, "main")[1]["confirm"] == "yes"
    w.join(2); assert w.c.mine(w.g, 2)["confirm"] == "yes"
    w.at(21)
    n = w.d.one("select * from games where status='open'")
    assert n["start"] == START + 7 * 86400 and n["end"] == n["start"] + 7200 and n["repeat"] == 1


def test_short_notice_game():
    w = W(); w.t = START - 5400
    g = w.c.create({"type": "practice", "title": "", "loc": 1, "start": START, "end": START + 7200, "seats": 2, "fee": 0, "ask": 4, "auto": 1, "repeat": 0}, 99)
    w.c.tick(); w.c.join(g, 1)
    assert w.c.mine(g, 1)["confirm"] == "yes"


def test_languages_and_foreign_button():
    w = W(); w.d.x("update users set lang='sr' where id=1"); w.join(1, 2); w.at(15)
    assert "Dolazite li" in w.msgs(1)[-1]
    kb = json.loads(w.d.val("select kb from outbox where user=1 order by id desc limit 1"))
    assert kb[0][1]["text"] == "Dolazim"
    with pytest.raises(Err): w.c.confirm(w.c.mine(w.g, 1)["id"], 2)


def test_offer_minutes_and_reminder_after_answer():
    w = W(offer=45, seats=1); w.join(1, 2); w.at(15); w.c.leave(w.g, 1)
    assert "до 15:45" in w.msgs(2)[-1]
    w.d.x("update users set remind_h=6 where id=2"); w.conf(2); n = len(w.msgs(2)); w.at(16, 30); assert len(w.msgs(2)) == n
