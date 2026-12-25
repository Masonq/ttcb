/* Interface texts: [ru, en, sr]. */
const LG=['ru','en','sr'],LOC={ru:'ru-RU',en:'en-GB',sr:'sr-Latn-RS'};let lang='ru';
const TX={
games:['Игры','Games','Termini'],city:['Белград, настольный теннис','Table tennis in Belgrade','Stoni tenis u Beogradu'],
pals:['Партнёры','Partners','Partneri'],palsub:['Игра вне практик','Outside of practices','Igra van praksi'],
mine:['Мои игры','My games','Moji termini'],
all:['Все','All','Svi'],practice:['Практика','Practice','Praksa'],tournament:['Турнир','Tournament','Turnir'],
today:['Сегодня','Today','Danas'],tomorrow:['Завтра','Tomorrow','Sutra'],free0:['Бесплатно','Free','Besplatno'],
youin:['Вы идёте','You’re in','Igrate'],yourres:['Резерв: {n}','Reserve: {n}','Rezerva: {n}'],coming:['Придёте?','Coming?','Dolazite?'],
hasres:['Есть резерв','Reserve open','Ima rezerve'],full:['Мест нет,<br>есть резерв','Full,<br>reserve open','Popunjeno,<br>ima rezerve'],
live:['Идёт сейчас','On now','Upravo traje'],till:['до {t}','until {t}','do {t}'],e_span:['Проверьте время окончания','Check the end time','Proverite vreme završetka'],
nogames:['Игр пока нет','No games yet','Još nema termina'],
pick:['Выбрать игру','Find a game','Izaberi termin'],ahead:['Впереди: {n}','Upcoming: {n}','Predstoji: {n}'],nothing:['Пока ничего не выбрано','Nothing planned yet','Još ništa nije izabrano'],
played:['Уже сыграли','Played','Odigrano'],
route:['Маршрут','Directions','Putanja'],invite:['Позвать','Invite','Pozovi'],cal:['В календарь','Calendar','U kalendar'],
invtext:['{g}. Играешь?','{g}. Are you in?','{g}. Igraš?'],cash:['Наличными админу','Cash to the organiser','Gotovina organizatoru'],
cfat:['Подтверждение в {t}','Confirmation at {t}','Potvrda u {t}'],cfsub:['Без ответа до {t} место уйдёт резерву','No answer by {t}, and the spot goes to reserve','Bez odgovora do {t} mesto dobija rezerva'],
cfon:['Идёт подтверждение','Confirmation is on','Potvrda je u toku'],cfonsub:['Ответы до {t}','Answers by {t}','Odgovori do {t}'],
askh:['Придёте {d} в {t}?','Coming {d} at {t}?','Dolazite {d} u {t}?'],asks:['Ответьте до {t}, иначе место уйдёт резерву','Answer by {t}, or the spot goes to reserve','Odgovorite do {t}, inače mesto dobija rezerva'],
askl:['Время вышло, место пока за вами','Time is up, the spot is still yours for now','Vreme je isteklo, mesto je zasad vaše'],
okh:['Вы подтвердили, ждём вас','You’re confirmed, see you there','Potvrdili ste, vidimo se'],
going:['Идут','Going:','Igra'],of:['из','of','od'],res:['Резерв','Reserve','Rezerva'],bytime:['по времени записи','by sign-up time','po vremenu prijave'],nores:['Пока никого','Nobody yet','Još nikog'],
next:['следующий','next','sledeći'],open:['свободно','free','slobodno'],you:['Вы','You','Vi'],
join:['Записаться','Sign up','Prijavi se'],joinres:['Записаться в резерв','Join the reserve','Prijavi se u rezervu'],yes:['Приду','I’m coming','Dolazim'],no:['Не смогу','Can’t make it','Ne mogu'],
cancel:['Вы идёте. Отменить','You’re in. Cancel','Igrate. Otkaži'],exit:['Вы {n}-й в резерве. Выйти','No. {n} in reserve. Leave','Rezerva broj {n}. Izađi'],sure:['Точно отменить?','Really cancel?','Stvarno otkazati?'],closed:['Запись закрыта','Sign-up closed','Prijava zatvorena'],
t_in:['Вы записаны','You’re in','Prijavljeni ste'],t_res:['Вы в резерве, номер {n}','You’re number {n} in reserve','U rezervi ste, broj {n}'],t_yes:['Отлично, ждём вас','Great, see you there','Odlično, vidimo se'],t_left:['Запись отменена','Sign-up cancelled','Prijava otkazana'],t_swap:['Место предложено резерву','The spot was offered to reserve','Mesto je ponuđeno rezervi'],
adm:['Вид админа','Admin view','Admin'],st_yes:['придёт','coming','dolazi'],st_wait:['ждём ответа','no answer yet','čekamo odgovor'],st_offer:['из резерва, ждём','from reserve, waiting','iz rezerve, čekamo'],st_late:['не подтвердил(а)','not confirmed','bez potvrde'],
paid:['Оплачено','Paid','Plaćeno'],unpaid:['Не оплачено','Not paid','Nije plaćeno'],
del:['Удалить','Delete','Obriši'],play:['Сыграем','Let’s play','Igrajmo'],write:['Написать','Message','Piši'],told:['Автор получил сообщение','The author has been notified','Autor je obavešten'],repl:['Откликов: {n}','Replies: {n}','Odgovora: {n}'],noseek:['Пока никто не ищет партнёра','No one is looking yet','Još niko ne traži partnera'],
prof:['Профиль','Profile','Profil'],notif:['Уведомления','Notifications','Obaveštenja'],n1:['Напомнить об игре','Remind me before a game','Podseti me na termin'],n1h:['За сколько до начала','How long before','Koliko ranije'],before:['за {n}','{n} before','{n} ranije'],n2:['Появилась новая игра','A new game is added','Dodat je novi termin'],
bot:['Уведомления','Notifications','Obaveštenja'],nomsg:['Пока пусто','Nothing yet','Još nema ničega'],toadm:['Админу','For organisers','Organizatoru'],
e_closed:['Запись на эту игру закрыта','Sign-up for this game is closed','Prijava za ovaj termin je zatvorena'],e_already:['Вы уже записаны','You’re already signed up','Već ste prijavljeni'],e_not_found:['Не нашли. Обновляем','Not found. Refreshing','Nije pronađeno. Osvežavamo'],e_not_in:['Вас нет в списке','You’re not on the list','Niste na spisku'],e_full:['Мест нет. Сначала выберите, кого заменить','No free spots. First choose who to replace','Nema mesta. Prvo izaberite koga menjate'],e_past:['Это время уже прошло','That time has passed','To vreme je prošlo'],e_too_many:['Можно держать не больше трёх объявлений','You can have up to three posts','Možete imati najviše tri objave'],e_nick:['Нужен ник вида @name','Enter a username like @name','Unesite korisničko ime, npr. @name'],e_already_admin:['Этот человек уже админ','Already an admin','Već je admin'],e_net:['Нет связи. Попробуйте ещё раз','No connection. Please try again','Nema veze. Pokušajte ponovo'],
news:['Новости клуба','Club news','Vesti kluba'],allnews:['Все','All','Sve'],more:['Читать дальше','Read more','Pročitaj još'],inch:['Открыть в канале','Open in channel','Otvori na kanalu'],
mkseek:['Подать заявку','Post a request','Objavi prijavu'],newseek:['Ищу партнёра','Find a partner','Tražim partnera'],
whenwhere:['Когда и где','When and where','Kada i gde'],weekdays:['Будни','Weekdays','Radni dani'],weekend:['Выходные','Weekend','Vikend'],anytime:['Весь день','Any time','Ceo dan'],anyday:['Любой день','Any day','Bilo koji dan'],pm:['Утром','Morning','Pre podne'],pd:['Днём','Afternoon','Popodne'],pe:['Вечером','Evening','Uveče'],anyloc:['Где угодно','Anywhere','Bilo gde'],lev:['Ваш уровень','Your level','Vaš nivo'],l1:['Начинаю','Beginner','Početnik'],l2:['Средний','Intermediate','Srednji'],l3:['Сильный','Advanced','Napredni'],cmt:['Комментарий','Comment','Komentar'],cmtph:['Хочу потренировать подачу','Working on my serve','Vežbam servis'],pubseek:['Опубликовать заявку','Post the request','Objavi prijavu'],t_seek:['Заявка опубликована','Request posted','Prijava je objavljena'],
others:['Кто ищет партнёра','Who’s looking','Ko traži partnera'],
back:['Назад','Back','Nazad'],outside:['Откройте приложение через бота в Telegram','Open the app from the Telegram bot','Otvorite aplikaciju preko Telegram bota'],openbot:['Открыть бота','Open the bot','Otvori bota']};
const PLU={hours:{ru:['час','часа','часов'],en:['hour','hours','hours'],sr:['sat','sata','sati']},games:{ru:['игра сыграна','игры сыграно','игр сыграно'],en:['game played','games played','games played'],sr:['odigran termin','odigrana termina','odigranih termina']},spots:{ru:['место','места','мест'],en:['spot','spots','spots'],sr:['mesto','mesta','mesta']},weeks:{ru:['неделя подряд','недели подряд','недель подряд'],en:['week in a row','weeks in a row','weeks in a row'],sr:['nedelja zaredom','nedelje zaredom','nedelja zaredom']}};
const t=(k,v={})=>TX[k][LG.indexOf(lang)].replace(/\{(\w+)\}/g,(_,x)=>v[x]??'');
const plu=(k,n,l=lang)=>{const c=new Intl.PluralRules(l=='sr'?'sr':l).select(n);return PLU[k][l][c=='one'?0:c=='few'?1:2]};
/* All times are Belgrade times, wherever the phone is. */
const TZ='Europe/Belgrade',f_=(ts,o,l=lang)=>new Intl.DateTimeFormat(LOC[l],{timeZone:TZ,...o}).format(ts*1000);
const hm=ts=>f_(ts,{hour:'2-digit',minute:'2-digit',hourCycle:'h23'},'en'),key=ts=>new Intl.DateTimeFormat('en-CA',{timeZone:TZ}).format(ts*1000);
const dnum=ts=>+key(ts).slice(8),wd=(ts,w='short',l=lang)=>f_(ts,{weekday:w},l).replace('.',''),cap=s=>s[0].toUpperCase()+s.slice(1);
const rel=ts=>{const n=Date.now()/1000;return key(ts)==key(n)?t('today'):key(ts)==key(n+86400)?t('tomorrow'):''};
const dlong=ts=>f_(ts,{day:'numeric',month:'long'}),dshort=ts=>f_(ts,{day:'numeric',month:'short'}).replace('.','');
const zoned=(day,time)=>{const g=Date.parse(day+'T'+time+':00Z')/1000,off=x=>Date.parse(key(x)+'T'+hm(x)+':00Z')/1000-x,a=g-off(g);return g-off(a)};
