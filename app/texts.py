"""Everything the bot says, in three languages. {g} is the game line, {who} a name, {t} a clock time."""
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Belgrade")
LANGS = ("ru", "en", "sr")
WD = {"ru": "пн вт ср чт пт сб вс", "en": "Mon Tue Wed Thu Fri Sat Sun", "sr": "pon uto sre čet pet sub ned"}
MO = {"ru": "янв фев мар апр мая июн июл авг сен окт ноя дек", "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",
      "sr": "jan feb mar apr maj jun jul avg sep okt nov dec"}
KIND = {"practice": ("Практика", "Practice", "Praksa"), "tournament": ("Турнир", "Tournament", "Turnir")}

T = {
 "ask": ("Придёте? {g}.\nОтветьте до {t}, иначе место может уйти резерву.",
         "Are you coming? {g}.\nPlease answer by {t}, or your spot may go to the reserve list.",
         "Dolazite li? {g}.\nOdgovorite do {t}, inače mesto može dobiti neko iz rezerve."),
 "nudge": ("Ждём ваш ответ до {t}: {g}. Придёте?", "Still waiting for your answer by {t}: {g}. Are you coming?",
           "Čekamo vaš odgovor do {t}: {g}. Dolazite li?"),
 "yes": ("Участие подтверждено. Ждём вас: {g}.", "You're confirmed. See you there: {g}.", "Dolazak je potvrđen. Vidimo se: {g}."),
 "joined": ("Вы записаны: {g}. В {t} спросим, придёте ли вы.", "You're in: {g}. At {t} we'll ask you to confirm.",
            "Prijavljeni ste: {g}. U {t} pitaćemo da li dolazite."),
 "joined_now": ("Вы записаны: {g}. Ждём вас.", "You're in: {g}. See you there.", "Prijavljeni ste: {g}. Vidimo se."),
 "reserve": ("Вы в резерве, место в очереди: {n}. {g}. Напишем, когда освободится место.",
             "You're on the reserve list, number {n}. {g}. We'll message you when a spot opens.",
             "Na rezervnoj ste listi, broj {n}. {g}. Javićemo kada se oslobodi mesto."),
 "left": ("Запись отменена: {g}.", "Your sign-up is cancelled: {g}.", "Prijava je otkazana: {g}."),
 "offer": ("Освободилось место! {g}.\nВы в резерве с {ts}, подошла ваша очередь. Подтвердите участие до {t}.",
           "A spot has opened! {g}.\nYou joined the reserve on {ts} and you're next. Please confirm by {t}.",
           "Oslobodilo se mesto! {g}.\nNa rezervnoj ste listi od {ts} i vi ste na redu. Potvrdite dolazak do {t}."),
 "in": ("Освободилось место, вы в игре: {g}. В {t} спросим, придёте ли вы.",
        "A spot has opened and you're in: {g}. At {t} we'll ask you to confirm.",
        "Oslobodilo se mesto i vi igrate: {g}. U {t} pitaćemo da li dolazite."),
 "shift": ("Очередь сдвинулась. Теперь вы в резерве под номером {n}: {g}.", "The queue has moved. You're now number {n} in reserve: {g}.",
           "Red se pomerio. Sada ste broj {n} u rezervi: {g}."),
 "lost": ("Подтверждения до {t} не было, место передано резерву: {g}.", "We had no confirmation by {t}, so your spot went to the reserve list: {g}.",
          "Nismo dobili potvrdu do {t}, mesto je dobio neko iz rezerve: {g}."),
 "late": ("Время ответа вышло, но место пока за вами: {g}. Подтвердите, пока его не занял резерв.",
          "The deadline has passed, but the spot is still yours for now: {g}. Confirm before someone from reserve takes it.",
          "Rok je istekao, ali mesto je zasad vaše: {g}. Potvrdite pre nego što ga zauzme neko iz rezerve."),
 "expired": ("Время на ответ вышло, место предложено следующему: {g}.", "Your time to answer has run out, the spot goes to the next person: {g}.",
             "Vreme za odgovor je isteklo, mesto ide sledećem: {g}."),
 "replaced": ("Админ передал ваше место другому игроку: {g}.", "The organiser gave your spot to another player: {g}.",
              "Organizator je vaše mesto dao drugom igraču: {g}."),
 "removed": ("Админ отменил вашу запись: {g}.", "The organiser removed your sign-up: {g}.", "Organizator je otkazao vašu prijavu: {g}."),
 "cancel": ("Игра отменена: {g}.", "The game is cancelled: {g}.", "Termin je otkazan: {g}."),
 "moved": ("Игра изменилась. Было: {old}.\nСтало: {g}.", "The game has changed. Before: {old}.\nNow: {g}.", "Termin je promenjen. Bilo je: {old}.\nSada je: {g}."),
 "remind": ("Скоро игра: {g}. {addr}", "Your game is coming up: {g}. {addr}", "Uskoro igrate: {g}. {addr}"),
 "new": ("Новая игра: {g}. Мест: {n}.", "New game: {g}. Spots: {n}.", "Novi termin: {g}. Mesta: {n}."),
 "seek": ("{who} хочет с вами сыграть. Ваш пост: «{x}»", "{who} wants to play with you. Your post: “{x}”", "{who} želi da igra s vama. Vaša objava: „{x}“"),
 "seek0": ("{who} хочет с вами сыграть. Это отклик на вашу заявку.", "{who} wants to play with you. It's a reply to your request.", "{who} želi da igra s vama. To je odgovor na vašu prijavu za partnera."),
 "a_wait": ("{g}. Подтвердили {y} из {n}. Не ответили: {who}. В резерве: {r}.", "{g}. Confirmed {y} of {n}. No answer: {who}. In reserve: {r}.",
            "{g}. Potvrdilo {y} od {n}. Bez odgovora: {who}. U rezervi: {r}."),
 "a_all": ("{g}. Все подтвердили: {y} из {n}.", "{g}. Everyone confirmed: {y} of {n}.", "{g}. Svi su potvrdili: {y} od {n}."),
 "a_yes": ("{who}: участие подтверждено. {g}, подтвердили {y} из {n}.", "{who} confirmed. {g}, {y} of {n} confirmed.", "{who}: dolazak potvrđen. {g}, potvrdilo {y} od {n}."),
 "a_left": ("{who}: запись отменена. {g}. {next}", "{who} cancelled. {g}. {next}", "{who}: prijava otkazana. {g}. {next}"),
 "a_in": ("{who} из резерва (запись {ts}) теперь в игре: {g}. {next}", "{who} from reserve (joined {ts}) is now in: {g}. {next}",
          "{who} iz rezerve (prijava {ts}) sada igra: {g}. {next}"),
 "a_wait_t": ("Ждём подтверждение до {t}.", "Waiting for confirmation until {t}.", "Čekamo potvrdu do {t}."),
 "a_nores": ("Резерв пуст, место свободно.", "The reserve list is empty, the spot is free.", "Rezerva je prazna, mesto je slobodno."),
 "a_auto": ("Место предложено: {who} из резерва, запись {ts}. Ждём подтверждение до {t}.", "The spot is offered to {who} from reserve, joined {ts}. Waiting for confirmation until {t}.",
            "Mesto je ponuđeno: {who} iz rezerve, prijava {ts}. Čekamo potvrdu do {t}."),
 "a_auto0": ("Место занимает {who} из резерва, запись {ts}.", "{who} from reserve takes the spot, joined {ts}.", "Mesto dobija {who} iz rezerve, prijava {ts}."),
 "a_count": ("Подтвердили {y} из {n}.", "Confirmed {y} of {n}.", "Potvrdilo {y} od {n}."),
 "a_full": ("Все подтвердили: {y} из {n}.", "Everyone confirmed: {y} of {n}.", "Svi su potvrdili: {y} od {n}."),
 "a_rest": ("Подтвердили {y} из {n}. Ещё не ответили: {who}. В резерве: {r}.", "Confirmed {y} of {n}. Also no answer: {who}. In reserve: {r}.", "Potvrdilo {y} od {n}. Bez odgovora još: {who}. U rezervi: {r}."),
 "a_silent": ("Ещё не подтвердили: {who}.", "Also not confirmed: {who}.", "Nisu potvrdili još: {who}."),
 "c_early": ("Подтверждать пока рано, время игры изменилось", "Too early to confirm, the game time has changed", "Još je rano za potvrdu, vreme termina je promenjeno"),
 "c_often": ("Слишком часто. Попробуйте через час", "Too many times. Try again in an hour", "Prečesto. Pokušajte ponovo za sat vremena"),
 "a_pick": ("Выберите замену. Первый по времени: {who}, запись {ts}.", "Pick a replacement. First in line: {who}, joined {ts}.",
            "Izaberite zamenu. Prvi po vremenu: {who}, prijava {ts}."),
 "a_late": ("Время вышло: {g}. Не подтвердили: {who}. {next}", "Time is up: {g}. Not confirmed: {who}. {next}", "Vreme je isteklo: {g}. Nisu potvrdili: {who}. {next}"),
 "a_late_auto": ("Места предложены резерву: {who}. Ждём подтверждение до {t}.", "The spots are offered to the reserve: {who}. Waiting for confirmation until {t}.", "Mesta su ponuđena rezervi: {who}. Čekamo potvrdu do {t}."),
 "a_late_keep": ("Резерва не хватает, места пока за ними.", "There aren't enough reserves, so they keep their spots for now.", "Nema dovoljno rezervi, mesta su zasad njihova."),
 "a_exp": ("{who} из резерва не ответил вовремя: {g}. {next}", "{who} from reserve didn't answer in time: {g}. {next}", "{who} iz rezerve: nema odgovora na vreme. {g}. {next}"),
 "hello": ("Привет! Это бот клуба TTCB. Здесь запись на практики и турниры по настольному теннису в Белграде.\nЗа несколько часов до игры я спрошу, придёте ли вы.",
           "Hi! This is the TTCB club bot. Sign up here for table tennis practices and tournaments in Belgrade.\nA few hours before each game I'll ask if you're coming.",
           "Zdravo! Ovo je bot kluba TTCB. Ovde se prijavljujete za prakse i turnire u stonom tenisu u Beogradu.\nNekoliko sati pre termina pitaću da li dolazite."),
 "made": ("Теперь вы админ клуба. Создание игр, игроки и локации: откройте приложение, Профиль, Админка.", "You are now a club organiser. To manage games, players and locations, open the app, then Profile, Admin.", "Sada ste organizator kluba. Za termine, igrače i lokacije otvorite aplikaciju, zatim Profil, Admin."),
 "short": ("Запись на настольный теннис в Белграде: практики, турниры, поиск партнёра", "Table tennis in Belgrade: practices, tournaments, partners", "Stoni tenis u Beogradu: prakse, turniri, partneri"),
 "count": ("Идут {y} из {n}. В резерве: {r}.", "Going: {y} of {n}. In reserve: {r}.", "Igra {y} od {n}. U rezervi: {r}."),
 "play": ("Как сыграли? Запишите счёт матчей: {g}.", "How did it go? Add your match scores: {g}.", "Kako je bilo? Upišite rezultate mečeva: {g}."),
 "m_ask": ("{who} записывает счёт: {s}. Верно?\nБез ответа до {t} он засчитается.", "{who} entered the score: {s}. Is it right?\nWith no answer by {t} it will count.",
           "{who} upisuje rezultat: {s}. Da li je tačno?\nBez odgovora do {t} rezultat se računa."),
 "m_ask2": ("{who} указывает другой счёт: {s}. Верно?\nБез ответа до {t} он засчитается.", "{who} gives another score: {s}. Is it right?\nWith no answer by {t} it will count.",
            "{who} navodi drugi rezultat: {s}. Da li je tačno?\nBez odgovora do {t} rezultat se računa."),
 "m_no": ("Укажите верный счёт до {t}. Сейчас записано: {s}.", "Enter the right score by {t}. Now it says: {s}.", "Upišite tačan rezultat do {t}. Sada piše: {s}."),
 "m_ok": ("Счёт засчитан: {s}.", "Score counted: {s}.", "Rezultat je upisan: {s}."),
 "m_set": ("Счёт от админа: {s}.", "The organiser set the score: {s}.", "Organizator je upisao rezultat: {s}."),
 "m_adm": ("Спорный счёт. {g}.\n{x}", "Disputed score. {g}.\n{x}", "Sporan rezultat. {g}.\n{x}"),
 "m_one": ("{who}: {s}", "{who}: {s}", "{who}: {s}"), "m_not": ("{who} не соглашается", "{who} disagrees", "{who} se ne slaže"),
 "b_right": ("Верно", "Correct", "Tačno"), "b_wrong": ("Нет", "No", "Ne"), "b_score": ("Записать счёт", "Add a score", "Upiši rezultat"), "b_fix": ("Указать счёт", "Enter the score", "Upiši rezultat"),
 "c_told": ("Готово, игрок получит ваш отклик", "Done, the player will get your reply", "Gotovo, igrač će dobiti vaš odgovor"), "c_own": ("Это ваша заявка", "This is your own request", "Ovo je vaša prijava"), "c_gone": ("Заявка уже закрыта", "This request is closed", "Prijava je zatvorena"),
 "b_open": ("Открыть приложение", "Open the app", "Otvori aplikaciju"),
 "b_yes": ("Приду", "I'm coming", "Dolazim"), "b_no": ("Не смогу", "Can't make it", "Ne mogu"),
 "b_join": ("Записаться", "Sign up", "Prijavi se"), "b_res": ("В резерв", "Join reserve", "U rezervu"),
 "b_write": ("Написать", "Message", "Piši"),
 "c_start": ("Сначала нажмите «Старт» в боте", "Press Start in the bot first", "Prvo pritisnite Start u botu"),
 "c_over": ("Эта кнопка уже не действует", "This button no longer works", "Ovo dugme više ne važi"),
 "c_ok": ("Готово", "Done", "Gotovo"), "c_already": ("Вы уже записаны", "You're already signed up", "Već ste prijavljeni"),
 "e_closed": ("Запись на эту игру закрыта", "Sign-up for this game is closed", "Prijava za ovaj termin je zatvorena"),
}


def t(lang, key, **k):
    i = LANGS.index(lang) if lang in LANGS else 0
    return T[key][i].format(**k)


def loc(ts):
    return datetime.fromtimestamp(ts, TZ)


def hm(ts):
    return loc(ts).strftime("%H:%M")


def span(g):
    e = g.get("end")
    return hm(g["start"]) + (f"–{hm(e)}" if e else "")


def day(lang, ts):
    lang = lang if lang in LANGS else "ru"
    d = loc(ts)
    return f"{WD[lang].split()[d.weekday()]}, {d.day} {MO[lang].split()[d.month - 1]}"


def stamp(lang, ts):
    lang = lang if lang in LANGS else "ru"
    d = loc(ts)
    return f"{d.day} {MO[lang].split()[d.month - 1]}, {d:%H:%M}"


def kind(lang, g):
    return g["title"] or KIND[g["type"]][LANGS.index(lang) if lang in LANGS else 0]


def line(lang, g):
    return f"{kind(lang, g)}, {day(lang, g['start'])}, {span(g)}, {g['loc_name']}"
