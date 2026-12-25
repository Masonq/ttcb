"""SQLite store. One process, one connection: every handler runs on the event loop,
so code between two awaits is atomic and needs no extra locks."""
import os
import sqlite3

SCHEMA = """
create table if not exists users(
  id integer primary key, name text not null, username text default '', photo text default '',
  lang text default 'ru', dm integer default 0, n_remind integer default 1, n_new integer default 1,
  admin integer default 0, seen real default 0, created real);
create table if not exists locations(
  id integer primary key, name text not null, address text default '', map text default '',
  active integer default 1, sort integer default 0);
create table if not exists games(
  id integer primary key, type text not null, title text default '', loc integer not null references locations(id),
  start real not null, seats integer not null, fee integer default 0, ask integer default 4, auto integer default 1,
  repeat integer default 0, status text default 'open', asked integer default 0, deadline real, nudged integer default 0,
  closed integer default 0, reminded integer default 0, msg integer, dirty integer default 1, created real, by integer);
create table if not exists entries(
  id integer primary key, game integer not null references games(id), user integer not null references users(id),
  ts real not null, state text not null, pos integer default 0, confirm text default '', offer real,
  late integer default 0, paid integer default 0, came integer, why text default '');
create unique index if not exists one_entry on entries(game,user) where state!='out';
create index if not exists by_game on entries(game,state);
create table if not exists seeks(
  id integer primary key, user integer not null, text text not null, whenx text default '', created real, active integer default 1);
create table if not exists news(id integer primary key, ts real, text text, photos text default '[]', video integer default 0);
create table if not exists replies(seek integer, user integer, primary key(seek,user));
create table if not exists outbox(
  id integer primary key, user integer not null, text text not null, kb text default '', created real,
  sent integer default 0, tries integer default 0, admin integer default 0, entry integer, html text default '', card text default '');
create index if not exists out_pending on outbox(sent,id);
create table if not exists matches(
  id integer primary key, game integer not null references games(id), a integer not null, b integer not null,
  sa integer not null, sb integer not null, state text not null, by integer, turn integer, until real, round integer default 0,
  pa integer, pb integer, created real, done real);
create index if not exists match_game on matches(game,state);
create index if not exists match_a on matches(a,state);
create index if not exists match_b on matches(b,state);
create table if not exists rounds(
  id integer primary key, game integer not null references games(id), n integer not null, tbl integer not null, a integer not null, b integer not null, created real);
create index if not exists round_game on rounds(game,n);
create table if not exists ratings(pid text, day text, rating integer, rank integer, primary key(pid,day));
create table if not exists invites(username text primary key, created real);
create table if not exists kv(k text primary key, v text);
"""


class DB:
    def __init__(self, path):
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.c = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.c.row_factory = sqlite3.Row
        self.c.execute("pragma journal_mode=wal")
        self.c.execute("pragma foreign_keys=on")
        self.c.executescript(SCHEMA)
        have = {r[1] for r in self.c.execute("pragma table_info(seeks)")}
        for col in ("days", "parts", "level"):
            if col not in have:
                self.c.execute(f"alter table seeks add column {col} text default ''")
        if "loc" not in have:
            self.c.execute("alter table seeks add column loc integer")
        have = {r[1] for r in self.c.execute("pragma table_info(outbox)")}
        for col in ("html", "card"):
            if col not in have:
                self.c.execute(f"alter table outbox add column {col} text default ''")
        if "end" not in {r[1] for r in self.c.execute("pragma table_info(games)")}:
            self.c.execute("alter table games add column \"end\" real")
            self.c.execute("update games set \"end\"=start+case type when 'tournament' then 14400 else 7200 end")
        for table, col, kind in (("games", "offer", "integer default 20"), ("users", "remind_h", "integer default 2"), ("entries", "reminded", "integer default 0"), ("outbox", "match", "integer"), ("users", "anim", "integer"), ("users", "club", "text"), ("seeks", "msg", "integer"), ("seeks", "dirty", "integer default 0"), ("seeks", "chat", "integer")):
            if col not in {r[1] for r in self.c.execute(f"pragma table_info({table})")}:
                self.c.execute(f"alter table {table} add column {col} {kind}")
        if "art" not in {r[1] for r in self.c.execute("pragma table_info(games)")}:
            self.c.execute("alter table games add column art text default ''")
        if not self.one("select 1 from locations"):
            q = "https://www.google.com/maps/search/?api=1&query="
            for i, (n, a, s, act) in enumerate([
                ("bgSpin 2", "Dragoslava Srejovića 2", "Table+tennis+club+bgSpin+2+Beograd", 1),
                ("Kocić", "Viline vode 47", "Stonoteniski+centar+Kocic+SDPS+Beograd", 1),
                ("Šumice", "Ustanička 125/1", "Sumice+Sports+Center+Beograd", 1),
                ("Podrum", "Hadži-Đerina 12", "Podrum+bilijar+stoni+tenis+Beograd", 0),
            ]):
                self.x("insert into locations(name,address,map,active,sort) values(?,?,?,?,?)", n, a, q + s, act, i)

    def x(self, sql, *a):
        return self.c.execute(sql, a)

    def all(self, sql, *a):
        return [dict(r) for r in self.c.execute(sql, a)]

    def one(self, sql, *a):
        r = self.c.execute(sql, a).fetchone()
        return dict(r) if r else None

    def val(self, sql, *a):
        r = self.c.execute(sql, a).fetchone()
        return r[0] if r else None

    def tx(self):
        return _Tx(self.c)

    def get(self, k, d=None):
        v = self.val("select v from kv where k=?", k)
        return d if v is None else v

    def put(self, k, v):
        self.x("insert into kv values(?,?) on conflict(k) do update set v=excluded.v", k, str(v))


class _Tx:
    depth = 0

    def __init__(self, c):
        self.c = c

    def __enter__(self):
        if _Tx.depth == 0:
            self.c.execute("begin immediate")
        _Tx.depth += 1

    def __exit__(self, t, *_):
        _Tx.depth -= 1
        if _Tx.depth == 0:
            self.c.execute("rollback" if t else "commit")
