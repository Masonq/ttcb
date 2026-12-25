"""Holes found in the review of 25 Dec: double messages for a playing organiser, lost messages, spam, ownership."""
import asyncio
import pytest
from app.bot import Bot
from app.core import Err
from tests.test_core import W, START


def boss(w, u=1):
    w.d.x("update users set admin=1 where id=?", u)


def test_playing_organiser_gets_one_message_per_event():
    w = W(seats=3); boss(w); w.join(1, 2, 3, 4)
    w.at(15); w.d.x("delete from outbox")
    w.conf(1)
    assert len(w.msgs(1)) == 1 and "Участие подтверждено" in w.msgs(1)[0] and "Подтвердили 1 из 3" in w.msgs(1)[0]
    assert len(w.msgs(99)) == 1
    w.conf(2)
    assert len(w.msgs(1)) == 2 and "Подтвердили" not in w.msgs(2)[-1]


def test_silent_organiser_gets_one_message():
    w = W(seats=3); boss(w); w.join(1, 2, 3, 4)
    w.at(15); w.d.x("delete from outbox")
    w.at(15, 31)
    assert len(w.msgs(1)) == 1 and "Ещё не ответили: P2, P3" in w.msgs(1)[0]
    w.at(16, 1)
    assert len(w.msgs(1)) == 2 and "P2, P3" in w.msgs(1)[1]
    assert len(w.msgs(99)) == 2 and "P4" in w.msgs(99)[1]


def test_leaving_names_the_replacement_once():
    w = W(seats=2); boss(w); w.join(1, 2, 3); w.at(15); w.d.x("delete from outbox")
    w.c.leave(w.g, 1)
    assert len(w.msgs(1)) == 1 and "P3 из резерва" in w.msgs(1)[0] and "15:20" in w.msgs(1)[0]
    assert len(w.msgs(99)) == 1 and "P3 из резерва" in w.msgs(99)[0]


def test_no_reminder_right_after_an_answer():
    w = W(); w.join(1); w.d.x("update users set remind_h=3 where id=1")
    w.at(15); w.at(15, 33); w.conf(1); n = len(w.msgs(1)); w.at(16)
    assert len(w.msgs(1)) == n
    w.at(16, 5); w.join(2); w.d.x("update users set remind_h=2 where id=2"); w.at(17)
    assert "Скоро игра" in w.msgs(2)[-1]


def test_no_early_confirmation_and_no_offer_in_the_last_minutes():
    w = W(seats=1); w.join(1, 2)
    with pytest.raises(Err, match="early"): w.conf(1)
    w.at(15); w.conf(1); w.t = START - 200; w.c.leave(w.g, 1)
    assert w.main() == [] and w.res() == [2]


def test_sign_up_spam():
    w = W()
    for _ in range(5): w.join(1); w.c.leave(w.g, 1)
    with pytest.raises(Err, match="often"): w.join(1)


def test_weekly_series_survives_a_long_stop():
    w = W(repeat=1); w.t = START + 16 * 86400; w.c.tick()
    assert w.d.val("select start from games where status='open'") == START + 21 * 86400


def test_one_broken_game_does_not_stop_the_rest():
    w = W(); w.join(1); g2 = w.c.create({"type": "practice", "title": "", "loc": 1, "start": START, "end": START + 7200, "seats": 2, "fee": 0, "ask": 4, "auto": 1, "repeat": 0}, 99)
    w.c.join(g2, 2); real = w.c._tick
    w.c._tick = lambda g, n: 1 / 0 if g["id"] == w.g else real(g, n)
    w.at(15)
    assert w.c.game(g2)["asked"]


def test_owner_is_pinned_to_the_account():
    w = W(); b = Bot(w.c, "x", "http://a", {"boss"})
    assert b.user({"id": 50, "first_name": "B", "username": "Boss"})["admin"] == 1
    assert b.user({"id": 51, "first_name": "X", "username": "boss"})["admin"] == 0
    assert b.is_owner(50) and not b.is_owner(51)
    assert w.d.val("select username from users where id=50") == ""


def run(b, sec=.3):
    async def f():
        try: await asyncio.wait_for(b.deliver(), sec)
        except asyncio.TimeoutError: pass
    asyncio.run(f())


def test_outage_does_not_lose_messages_and_long_text_goes_without_picture(monkeypatch):
    w = W(); b = Bot(w.c, "x", "http://a", set()); got = []
    async def pic(m, card, **k): got.append("pic"); return {"ok": False, "error_code": 0}
    async def api(m, **k): got.append(m); return {"ok": True, "result": {}}
    b.pic, b.api = pic, api
    w.join(1); w.d.x("update outbox set tries=9"); run(b)
    assert got == ["pic"] and w.d.val("select sent from outbox") == 0
    w.d.x("update outbox set text=?", "x" * 1500); run(b)
    assert got[-1] == "sendMessage" and w.d.val("select sent from outbox") == 1


def test_broken_message_does_not_stop_delivery():
    w = W(); b = Bot(w.c, "x", "http://a", set())
    async def pic(*a, **k): raise KeyError("boom")
    b.pic = pic; w.join(1); run(b)
    assert w.d.val("select sent from outbox") == 3


def test_club_chat_is_followed():
    w = W(); b = Bot(w.c, "x", "http://a", set()); w.d.put("chat", -5)
    asyncio.run(b.on({"message": {"chat": {"id": -5, "type": "group"}, "migrate_to_chat_id": -1005}}))
    assert w.d.get("chat") == "-1005"
    asyncio.run(b.on({"my_chat_member": {"chat": {"id": -1005, "type": "supergroup"}, "from": {"id": 1}, "new_chat_member": {"status": "kicked"}}}))
    assert not w.d.get("chat")
