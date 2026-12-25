/* TTCB mini app: data, screens and actions. Scene and drops live in scene.js. */
{
const tg=self.Telegram?.WebApp,TG=!!tg?.initData,app=$('#app'),V=document.body.dataset.v;
const ic=n=>`<svg class="i"><use href="#${n}"/></svg>`,esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const C=['#ffb3d3','#c9cff5','#ffd2a8','#e3dde0','#f7a1c5','#aeb8f0'],TABS=['games','pals','mine','me'];
const R_={h:2};let S=null,loc=0,stack=[],adm=false,openE=null,repl=null,busy=false,inbox=null,people=null,staff=null,Q=null,openN=new Set(),editL=null,tm;

/* ---------- server */
async function api(path,method='GET',body){
 let r;try{r=await fetch('/api/'+path,{method,headers:{'X-Init':tg?.initData||'','X-Dev':self.DEVUSER||'',...(body?{'Content-Type':'application/json'}:{})},body:body&&JSON.stringify(body)})}catch{throw{error:'net'}}
 if(r.status==401)throw{error:'auth'};const j=await r.json().catch(()=>({error:'net'}));if(!r.ok)throw{error:j.error||'net'};return j}
const oops=e=>{if(e?.error=='auth')return stub();if(!e?.error)console.error(e);const k='e_'+(e?.error||'net');say(t(TX[k]?k:'e_net'));tap('rigid');if(e?.error=='not_found')load()};
const norm=g=>({...g,t:+(g.type=='tournament'),name:g.title||t(g.type),n:g.seats,p:g.fee,live:g.asked,open:g.status=='open'&&g.start>Date.now()/1000,on:g.status=='open'&&g.start<=Date.now()/1000&&g.end>Date.now()/1000});
const full=g=>{const x=norm(g);S.games=S.games.map(o=>o.id==x.id?{...o,...x,list:undefined,res:undefined}:o);return x};
async function load(quiet){const j=await api('boot');const a=JSON.stringify({...j,now:0});if(quiet&&S&&S.raw==a)return;j.raw=a;const w=j.user.lang!=lang;lang=j.user.lang;j.games=j.games.map(norm);j.past=j.past.map(norm);S=j;if(w)words();render()}

/* ---------- helpers */
const low=s=>lang=='en'&&s!=t('today')&&s!=t('tomorrow')?s:s.toLowerCase();
const who=p=>p.me?t('you'):p.name.split(' ')[0],ava=p=>esc((p.name||'?').trim()[0]?.toUpperCase())+(p.photo?`<img class="av" alt="" src="${esc(p.photo)}">`:'');
document.addEventListener('error',e=>{if(e.target.matches?.('img.av'))e.target.remove()},true);
const when=ts=>dshort(ts)+', '+hm(ts),fee=n=>n?n+' RSD':t('free0'),dayOf=g=>rel(g.start)||cap(wd(g.start,'long'));
const link=g=>`https://t.me/${S.bot}?start=g${g.id}`,line=g=>`${g.name}, ${low(rel(g.start)||wd(g.start,'long'))} ${dlong(g.start)}, ${span(g)}, ${g.loc.name}`;
const go2=u=>{if(TG&&u.startsWith('https://t.me/'))tg.openTelegramLink(u);else if(TG)tg.openLink(u);else self.open(u,'_blank','noopener')};
function say(s){const x=$('#toast');x.textContent=s;x.classList.add('on');clearTimeout(tm);tm=setTimeout(()=>x.classList.remove('on'),3600)}
/* destructive buttons need a second tap within three seconds */
let armed=null;function arm(b,txt){if(armed==b.id+b.dataset.x){armed=null;return true}armed=b.id+b.dataset.x;b.textContent=txt||t('sure');tap('medium');setTimeout(()=>{if(armed==b.id+b.dataset.x){armed=null;if(b.isConnected)render()}},3000);return false}
const tag=g=>{const m=g.me;return m?m.state=='main'?m.confirm=='wait'?t('coming'):t('youin'):t('yourres',{n:m.pos}):''};
const chip=(k,s,on)=>`<button class="chip" data-k="${k}" aria-pressed="${!!on}">${s}</button>`,sw=(k,i,s,on)=>`<button class="set" role="switch" data-sw="${k}" aria-checked="${!!on}">${ic(i)}<span>${s}</span><liq-sw data-k="${k}"></liq-sw></button>`;
function words(){document.documentElement.lang=lang=='sr'?'sr-Latn':lang;$$('[data-i]').forEach(x=>x.textContent=t(x.dataset.i));$('#kt').placeholder=t('cmtph');
 $('#bb').ariaLabel=t('bot');$$('.back').forEach(b=>b.ariaLabel=t('back'));$$('#tabs button').forEach((b,i)=>b.ariaLabel=t(TABS[i]=='me'?'plays':TABS[i]))}

/* the top row melts away before it reaches the clock */
function fade(v){const s=v.scrollTop,H=HH;
 /* pulled down: the liquid stretches to the top edge; pulled up: the space below keeps the sheet's colour */
 cv.style.transform=s<0?`translateY(${s}px) scale(${1-s/H})`:'';app.classList.toggle('dn',s>0);
 const h=v.querySelector('.head').firstElementChild,o=Math.max(0,1-v.scrollTop/46);h.style.opacity=o;h.style.pointerEvents=o<.4?'none':''}

/* ---------- navigation */
function goTo(v,e,back){if(!back&&!TABS.includes(v))stack.push(view);if(TABS.includes(v))stack=[];
 const el=$('#v-'+v);view=v;$$('.view').forEach(x=>x.classList.toggle('on',x==el));if(cv.parentNode!=el)el.prepend(cv);el.scrollTop=0;fade(el);$('#cap').classList.remove('on');
 const tab=TABS.indexOf(v);$('#tabs').classList.toggle('off',tab<0);$('#cta').classList.toggle('on',v=='game'||v=='new'||v=='seek');
 if(tab>=0){tt=37+74*tab;if(calm){ta=tb=tt;blob()}$$('#tabs button').forEach((b,i)=>i==tab?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'))}
 if(TG)stack.length?tg.BackButton.show():tg.BackButton.hide();
 render();const p=e&&e.clientX!=null&&e.detail?at(e):[0,-1];scene({people:'me',locs:'pals',admin:'bot',staff:'me'}[v]||v,p);ex=.5;ev=calm?0:-170;edge()}
function goBack(e){const v=stack.pop()||'games';if(v=='game'&&cur)openGame(cur.id,e,true);else goTo(v,e,true)}
async function openGame(id,e,back){const s=S.games.find(g=>g.id==id)||S.past.find(g=>g.id==id);openE=repl=null;if(!back)adm=false;
 if(s){cur=cur?.id==id&&cur.list?cur:{...s,list:null,res:null};goTo('game',e,back)}
 try{const g=norm(await api('games/'+id));if(cur&&cur.id!=id&&view=='game')return;cur=g;if(view=='game'){render();scene('game')}else goTo('game',e,back)}catch(x){oops(x);if(view=='game'&&!cur?.list)goBack()}}

/* ---------- screens */
const span=g=>hm(g.start)+'–'+hm(g.end);
const row=g=>{const f=free(g);return`<button class="row" data-g="${g.id}"><span class="day"><strong>${dnum(g.start)}</strong>${wd(g.start)}</span><span><b>${esc(g.name)}</b><small>${span(g)}<br>${esc(g.loc.name)}, ${g.p?fee(g.p):low(fee(0))}</small></span><span class="left">${g.on?t('live'):!g.open?'':tag(g)||(f&&!g.r?`<strong>${f}</strong>${plu('spots',f)}`:t('full'))}</span></button>`};
const hero=g=>{const f=free(g);return`<button class="next ${g.t?'t':''}" data-g="${g.id}"><span class="bt"><b style="font-size:20px">${esc(g.name)}</b><span class="pill">${g.on?t('live'):tag(g)||(f&&!g.r?f+' '+plu('spots',f):t('hasres'))}</span></span><span class="big">${hm(g.start)}<i>${t('till',{t:hm(g.end)})}</i></span><span class="bt"><span>${dayOf(g)}, ${esc(g.loc.name)}</span><span>${fee(g.p)}</span></span></button>`};
const empty=s=>`<p class="mut" style="padding:30px 12px;text-align:center;font-size:16px">${s}</p>`;
function render(){if(!S)return;
 $('#bn').textContent=S.unread||'';
 if(view=='games'){const L=S.locs.filter(l=>l.active),sl=$('#locs').scrollLeft;$('#locs').innerHTML=chip(0,t('all'),!loc)+L.map(l=>chip(l.id,esc(l.name),loc==l.id)).join('');$('#locs').scrollLeft=sl;
  const l=S.games.filter(g=>(g.open||g.on)&&(!loc||g.loc.id==loc));const ns=$('.nw')?.scrollLeft||0;$('#list').innerHTML=(l.length?hero(l[0]):empty(t('nogames')))+strip()+l.slice(1).map(row).join('');if(ns)$('.nw').scrollLeft=ns}
 if(view=='pals')$('#pals').innerHTML=`<button class="next" data-n="seek" style="margin-bottom:0"><span class="bt"><span><b style="font-size:24px;display:block;line-height:1.2">${t('mkseek')}</b><span style="display:block;margin-top:6px">${t('mkseeks')}</span></span><span class="plus">${ic('plus')}</span></span></button><h2>${t('others')}</h2>`+(S.seeks.map(p=>`<div class="post"><div class="bt"><div class="who" style="--c:${C[p.hue]}"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><br><span class="mut">${p.level?t('l'+p.level):dshort(p.created)}</span></div></div></div><div class="wrap tags">${tags(p)}</div>${p.text?`<p>${esc(p.text)}</p>`:'<p></p>'}${p.mine?`<div class="bt"><span class="mut">${t('repl',{n:p.n})}</span><button class="mini" style="background:var(--sheet)" id="ds" data-x="${p.id}">${t('del')}</button></div>`:p.said?p.username?`<button class="play ok" data-w="${esc(p.username)}">${t('write')}</button>`:`<div class="play ok wa">${t('told')}</div>`:`<button class="play" data-p="${p.id}">${t('play')}</button>`}</div>`).join('')||empty(t('noseek')));
 if(view=='mine'){const m=S.games.filter(g=>g.me&&(g.open||g.on));$('#mc').textContent=m.length?t('ahead',{n:m.length}):t('nothing');
  $('#mine').innerHTML=(m.map(row).join('')||`<button class="next" data-v="games"><span class="bt"><b style="font-size:20px">${t('pick')}</b>${ic('chevron-right')}</span></button>`)+(S.past.length?`<h2>${t('played')}</h2>`+S.past.map(row).join(''):'')}
 if(view=='me'){const u=S.user;$('#un').textContent=u.name;$('#un').classList.toggle('long',u.name.length>11);const af=$('#v-me .logo');if(u.photo&&af.dataset.p!=u.photo){af.dataset.p=u.photo;const i=new Image;i.onload=()=>af.src=u.photo;i.src=u.photo}
  $('#me').innerHTML=`<div class="nums"><div><strong>${u.games}</strong>${plu('games',u.games)}</div><div><strong>${u.weeks}</strong>${plu('weeks',u.weeks)}</div></div><h2>${t('notif')}</h2>${sw('n_remind','bell',t('n1'),u.n_remind)}`;if(!SL.some(x=>x.held()))R_.h=u.remind_h;$('#l-r').textContent=t('n1h');$('#rb').classList.toggle('shut',!u.n_remind);SL.forEach(x=>x.v=='me'&&x.sync());
  $('#me2').innerHTML=sw('n_new','calendar-event',t('n2'),u.n_new)+
  (u.admin?`<button class="next" data-n="admin" style="margin:26px 0 0"><span class="bt"><span><b style="font-size:24px;display:block;line-height:1.2">Админка</b><span style="display:block;margin-top:6px">Игры, игроки, локации, админы</span></span><span class="plus">${ic('settings')}</span></span></button>`:'')}
 if(view=='admin')adminHome();if(view=='staff')staffList();if(view=='game'&&cur)game();if(view=='new')form();if(view=='seek')seekForm();if(view=='news')newsList();if(view=='bot')box();if(view=='people')ppl();if(view=='locs')locs();
 if(view!='game')$('#cta').classList.remove('duo');watch()}
function game(){const g=cur,m=g.me,main=m?.state=='main',ask=main&&m.confirm=='wait',dl=hm(g.deadline);
 $('#gt').textContent=span(g);$('#gs').textContent=`${g.name}, ${low(dayOf(g))} ${dlong(g.start)}`;$('#v-game').style.setProperty('--hc',g.t?'#fff':'#171717');
 const top=!g.open?'':ask?`<div class="ask"><b>${t('askh',{d:low(rel(g.start)||wd(g.start)),t:hm(g.start)})}</b>${m.late?t('askl'):t('asks',{t:hm(m.offer||g.deadline)})}</div>`:main&&g.live?`<div class="ask ok"><b>${t('okh')}</b>${t('oks')}</div>`:'';
 const info=g.open&&!main||g.open&&!g.live?`<div class="info">${ic('bell')}<div><b>${g.live?t('cfon'):t('cfat',{t:hm(g.start-g.ask*3600)})}</b><span class="mut">${t(g.live?'cfonsub':'cfsub',{t:dl})}</span></div></div>`:'';
 let h=top+`<div class="acts"><button data-u="${esc(g.loc.map)}"><i>${ic('route')}</i>${t('route')}</button><button data-a="inv"><i>${ic('user-plus')}</i>${t('invite')}</button><button data-a="cal"><i>${ic('calendar-event')}</i>${t('cal')}</button></div><div class="info">${ic('map-pin')}<div><b>${esc(g.loc.name)}</b><span class="mut">${esc(g.loc.addr)}</span></div></div><div class="info">${ic('cash')}<div><b>${fee(g.p)}</b><span class="mut">${t(g.p?'cash':'freein')}</span></div></div>${info}`;
 if(!g.list){$('#gb').innerHTML=h;const b=$('#go');b.className='';b.textContent='…';b.disabled=true;return}
 const was=game.id==g.id?game.k:g.k;game.id=g.id;game.k=g.k;
 h+=`<div class="h"><h2>${t('going')} ${was!=g.k&&!calm?`<span class="roll"><span>${was}<br>${g.k}</span></span>`:g.k} ${t('of')} ${g.n}</h2>${S.user.admin?`<button class="tgl" id="adm" role="switch" aria-checked="${adm}">${t('adm')}<liq-sw data-k="adm"></liq-sw></button>`:''}</div>`;
 if(adm)h+=g.list.map((p,i)=>rowA(p,i,g)).join('')+(free(g)?empty(`Свободно: ${free(g)}`):'')+(g.open?`<div class="adm-t"><button class="mini" data-a="guest">Добавить гостя</button><button class="mini" data-a="edit">Изменить игру</button><button class="mini" id="cg" data-x="" style="grid-column:1/-1">Отменить игру</button></div>`:'');
 else h+=`<div class="seats">${g.list.map((p,i)=>`<div class="seat ${p.me?'me':''} ${g.live&&p.confirm=='yes'?'yes':''}" style="--c:${C[p.hue]}"><i>${ava(p)}</i><span>${esc(who(p))}</span><small>${dshort(p.ts)}<br>${hm(p.ts)}</small></div>`).join('')+(g.open?`<div class="seat free"><i></i><span>${t('open')}</span></div>`.repeat(free(g)):'')}</div>`;
 if(g.open||g.res.length)h+=`<div class="h"><h2>${t('res')}</h2><span class="mut">${t('bytime')}</span></div>`+(g.res.map((p,i)=>`<div class="p ${p.me?'me':''}" style="--c:${C[p.hue]}" data-r="${p.id}"><em>${i+1}</em><i>${ava(p)}</i><div><b>${esc(p.me?t('you'):p.name)}</b><span class="mut">${when(p.ts)}</span></div>${adm&&g.open?`<button class="mini ${free(g)||repl?'pk':''}" data-put="${p.id}">Поставить</button>`:`<span class="st">${i?'':t('next')}</span>`}</div>`).join('')||`<p class="mut">${t('nores')}</p>`);
 $('#gb').innerHTML=h;cta()}
function rowA(p,i,g){const st=!g.live?'':p.late?'late':p.confirm=='yes'?'yes':p.offer?'offer':'wait',o=openE==p.id;
 return`<button class="p ${p.me?'me':''} ${p.confirm=='yes'&&g.live?'yes':''} ${o?'open':''}" style="--c:${C[p.hue]}" data-e="${p.id}" aria-expanded="${o}"><em>${i+1}</em><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">${when(p.ts)}${st?`<br><span class="${st=='yes'?'':'st w'}">${t('st_'+st)}</span>`:''}${!p.guest&&!p.dm?'<br>бот не открыт, сообщения не дойдут':''}</span></div><span class="st">${repl==p.id?'меняем':g.p?p.paid?t('paid'):t('unpaid'):''}</span></button>`+
 (o?`<div class="pa">${g.open?`<button class="mini ${repl==p.id?'go':''}" data-d="repl" data-id="${p.id}">Заменить</button>`:''}${g.open&&g.live&&p.confirm!='yes'?`<button class="mini" data-d="confirm" data-id="${p.id}">Придёт</button>`:''}${g.p?`<button class="tgl full" role="switch" aria-checked="${!!p.paid}" data-d="paid" data-id="${p.id}">Оплачено<liq-sw data-k="p${p.id}"></liq-sw></button>`:''}${!g.open?`<button class="tgl full" role="switch" aria-checked="${p.came!==0}" data-d="came" data-id="${p.id}">Пришёл<liq-sw data-k="c${p.id}"></liq-sw></button>`:''}${p.username?`<button class="mini" data-w="${esc(p.username)}">Написать</button>`:''}${g.open?`<button class="mini" id="rm" data-x="${p.id}">Убрать</button>`:''}</div>`:'')}
function cta(){const g=cur,m=g.me,b=$('#go'),duo=!!(g.open&&m?.state=='main'&&m.confirm=='wait');$('#cta').classList.toggle('duo',duo);b.disabled=!g.open;$('#no').textContent=t('no');
 const f=free(g)&&!g.r;b.className=!g.open||duo?'':m?'in':f?'':'wait';b.textContent=g.on?t('live'):!g.open?t('closed'):duo?t('yes'):m?m.state=='main'?t('cancel'):t('exit',{n:m.pos}):f?t('join'):t('joinres')}

/* ---------- partner request */
const tags=p=>[...p.days.map(d=>{const s=zoned(d,'12:00');return rel(s)||cap(wd(s))+' '+dnum(s)}),...(p.days.length?[]:[p.when?esc(p.when):t('anyday')]),...[...p.parts].map(x=>t('p'+x)),...(p.loc?[esc(p.loc)]:[])].map(x=>`<span class="tg_">${x}</span>`).join('');
function seekForm(){const sl=$('#kd').scrollLeft;$('#kd').innerHTML=chip('',t('anyday'),!Q.days.size)+dl_().slice(0,14).map(d=>{const s=zoned(d,'12:00');return chip(d,rel(s)||cap(wd(s))+' '+dnum(s),Q.days.has(d))}).join('');$('#kd').scrollLeft=sl;
 $('#kp').innerHTML=['m','d','e'].map(x=>chip(x,t('p'+x),Q.parts.has(x))).join('');$('#kl').innerHTML=chip('',t('anyloc'),!Q.loc)+S.locs.filter(l=>l.active).map(l=>chip(l.id,esc(l.name),Q.loc==l.id)).join('');SL.forEach(x=>x.v=='seek'&&x.sync());
 const b=$('#go');b.className='';b.disabled=false;b.textContent=t('pubseek')}
async function sendSeek(e){busy=true;try{S.seeks=await api('seeks','POST',{text:$('#kt').value,days:[...Q.days],parts:[...Q.parts],level:String(Q.level),loc:Q.loc||null});S.raw='';tap('success');$('#kt').value='';stack=[];goTo('pals',e);$('.post')?.classList.add('new');say(t('t_seek'))}catch(x){oops(x)}busy=false}

/* ---------- club news */
const plain=s=>s.replace(/\x02.*?\x03|\x04/g,''),head_=s=>plain(s).split('\n').map(x=>x.trim()).find(Boolean)||'TTCB';
const rich=s=>s.split(/(\x02.*?\x03[^]*?\x04)/).map(x=>{const m=x.match(/^\x02(https?:.*?)\x03([^]*)\x04$/);return m?`<a href="${esc(m[1])}" target="_blank" rel="noopener">${esc(m[2])}</a>`:esc(x)}).join('');
const src_=p=>'/n/'+esc(p[0]),clip=n=>`<video class="cl" muted loop playsinline preload="metadata" poster="${n.photos[0]?src_(n.photos[0]):''}" src="/n/${esc(n.video)}#t=0.01"></video>`;
/* a card is either the photo or clip with a caption, or a drawn cover with the text on it */
const card=n=>{const p=n.photos[0],ok=p&&(n.video||p[1]>=500),h=esc(head_(n.text)),d=dshort(n.ts);if(!ok)return`<button class="nc cv c${n.id%4}" data-nw="${n.id}" style="--bg:url(/s/art/c${n.id%4}.jpg?v=${V})"><b>${h}</b><small>${d}</small></button>`;
 const w=!n.video&&Math.abs(p[1]/p[2]-1.778)<.03,m=n.video?clip(n):`<img alt="" loading="lazy" src="${src_(p)}">`;return`<button class="nc" data-nw="${n.id}"><span class="np ${w?'':'nr'}">${w?'':`<img class="bl_" alt="" src="${src_(p)}">`}${m}</span><span class="nt"><b>${h}</b><small>${d}</small></span></button>`};
/* whole photos: one fills the width, several stand in a row of equal height */
const album=P=>{const m=Math.max(...P.map(p=>p[1]/p[2]));return P.length==1?`<div class="ph"><img alt="" loading="lazy" width="${P[0][1]}" height="${P[0][2]}" src="${src_(P[0])}"></div>`:`<div class="ph many" style="--m:${m.toFixed(3)}">${P.map(p=>`<img alt="" loading="lazy" style="aspect-ratio:${p[1]}/${p[2]}" src="${src_(p)}">`).join('')}</div>`};
const body=s=>{const i=s.indexOf('\n'),h=i<0?s:s.slice(0,i);return plain(h).length<90&&i>0?`<b>${rich(h)}</b>${rich(s.slice(i))}`:rich(s)};
const strip=()=>S.news.length?`<div class="h" style="margin-top:22px"><h2>${t('news')}</h2><button class="mini" data-n="news">${t('allnews')}</button></div><div class="nw">${S.news.slice(0,8).map(card).join('')}</div>`:'';
function newsList(){$('#nwl').innerHTML=S.news.map(n=>{const long=plain(n.text).length>260,o=openN.has(n.id)||!long;return`<article class="post art" id="n${n.id}">${n.video?`<div class="ph">${clip(n)}</div>`:n.photos.length?album(n.photos):''}<div class="tx ${o?'':'cut'}">${body(n.text)}</div><div class="bt"><span class="mut">${when(n.ts)}</span>${o?`<button class="mini" data-u="${esc(n.url)}">${t('inch')}</button>`:`<button class="mini go" data-nm="${n.id}">${t('more')}</button>`}</div></article>`}).join('')}

/* ---------- admin home and staff */
function adminHome(){const g=S.games.filter(g=>g.open||g.on),nav=(n,i,a,b)=>`<button class="set" data-n="${n}">${ic(i)}<span>${a}<br><small class="mut" style="font-weight:450">${b}</small></span>${ic('chevron-right')}</button>`;
 $('#ad').innerHTML=`<button class="next" data-n="new" style="margin:4px 0 14px"><span class="bt"><b style="font-size:24px">Создать игру</b><span class="plus">${ic('plus')}</span></span></button>`+nav('staff','user-plus','Админы',S.user.owner?'Добавить или снять':'Кто управляет клубом')+nav('people','users','Игроки','Посещения, неявки, контакты')+nav('locs','map-pin','Локации','Адреса, показать или скрыть')+
 `<div class="hint">${S.chat?'Чат клуба подключён: новые игры публикуются там сами. Чтобы сменить чат, напишите <b>/here</b> в другом.':`Чат клуба пока не подключён. Добавьте туда бота${S.bot?' @'+esc(S.bot):''} и напишите в чате <b>/here</b>, тогда игры будут появляться там сами.`}</div>`+(g.length?`<h2>Ближайшие игры</h2>`+g.map(row).join(''):'')}
function staffList(){const o=S.user.owner,L=staff;$('#sa').hidden=!o;$('#sc').textContent=L?`Всего: ${L.admins.length}`:'';
 $('#sl').innerHTML=!L?'<div class="sk"></div>':L.admins.map(p=>`<div class="p" style="--c:${C[p.hue]};grid-template-columns:48px minmax(0,1fr) auto"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">${p.username?'@'+esc(p.username):'без ника'}</span></div>${p.owner?'<span class="st">владелец</span>':o?`<button class="mini" id="sr" data-x="${p.id}">Снять</button>`:''}</div>`).join('')+L.wait.map(n=>`<div class="p" style="--c:var(--line);grid-template-columns:48px minmax(0,1fr) auto"><i style="color:var(--tx)">${esc(n[0].toUpperCase())}</i><div><b>@${esc(n)}</b><span class="mut">Станет админом, когда откроет бота</span></div>${o?`<button class="mini" id="si" data-x="${esc(n)}">Убрать</button>`:''}</div>`).join('')+(o?`<p class="mut" style="margin-top:16px">Админы создают игры, меняют составы, отмечают оплату и правят локации. Добавлять и снимать админов можете только вы.</p>`:'')}

/* clips play only while they are on screen */
const eye=new IntersectionObserver(l=>l.forEach(x=>{const v=x.target;x.isIntersecting&&!calm?v.play().catch(()=>{}):v.pause()}),{threshold:.35}),watch=()=>$$('.view.on .cl').forEach(v=>{if(!v.seen){v.seen=1;v.muted=true;eye.observe(v)}});

/* ---------- organiser screens */
const dl_=()=>[...Array(28)].map((_,i)=>key(Date.now()/1000+i*86400));
function blank(){const l=S.locs.find(l=>l.active)||S.locs[0];F={id:0,t:0,title:'',loc:l?.id,day:dl_()[0],h:'19:00',e:'21:00',n:16,p:500,ask:4,offer:20,auto:1,repeat:0};if(zoned(F.day,F.h)<Date.now()/1000+3600)F.day=dl_()[1]}
function form(){$('#nh').textContent=F.id?'Изменить':'Новая игра';$('#ns').textContent=F.id?'Игроки узнают о новом времени и месте':S.chat?'Бот опубликует её в чате':'Бот напишет игрокам';
 $('#ty').classList.toggle('b',!!F.t);$$('#ty button').forEach((b,i)=>b.setAttribute('aria-pressed',i==F.t));if($('#ti')!=document.activeElement)$('#ti').value=F.title;
 $('#nl').innerHTML=S.locs.filter(l=>l.active||l.id==F.loc).map(l=>chip(l.id,esc(l.name),F.loc==l.id)).join('');
 const x=$('#nd').scrollLeft,D=dl_();if(!D.includes(F.day))D.unshift(F.day);$('#nd').innerHTML=D.map(d=>{const s=zoned(d,'12:00');return chip(d,wd(s,'short','ru')+' '+dnum(s),F.day==d)}).join('');$('#nd').scrollLeft=x;
 times();
 $('#nr').setAttribute('aria-checked',!!F.auto);$('#rt').textContent=F.auto?'Место сразу получает первый по времени записи. Не ответил вовремя, бот спросит следующего.':'Бот напишет вам, кто выбыл и кто первый в резерве. Кого поставить, решаете вы.';
 $('#rp').setAttribute('aria-checked',!!F.repeat);$('#v-new').classList.toggle('tr',!!F.t);SL.forEach(x=>x.v=='new'&&x.sync());const b=$('#go');b.className='';b.disabled=false;b.textContent=F.id?'Сохранить':'Опубликовать'}
/* ---------- time wheels, like the alarm on an iPhone */
let side='h',WH,WM;
const mins=s=>+s.slice(0,2)*60+ +s.slice(3),p2=n=>String(n).padStart(2,'0'),str=m=>{m=(m+1440)%1440;return p2(m/60|0)+':'+p2(m%60)},dur=()=>(mins(F.e)-mins(F.h)+1440)%1440;
const endOf=()=>{const a=zoned(F.day,F.h),b=zoned(F.day,F.e);return b>a?b:zoned(key(zoned(F.day,'12:00')+86400),F.e)};
function times(){$('#tmh').textContent=F.h;$('#tme').textContent=F.e;$$('#tb button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t==side));const d=dur(),h=d/60|0,m=d%60;$('#tmd').textContent=d?[h&&h+' ч',m&&m+' мин'].filter(Boolean).join(' '):'0 мин'}
function turn(part,v){let m=mins(F[side]);m=part=='h'?v*60+m%60:(m/60|0)*60+v;if(side=='h'){const d=dur();F.h=str(m);F.e=str(m+d)}else F.e=str(m);times()}
function wheel(el,part,n,step){const R=44,REP=part=='h'?15:31,N=n*REP,mid=n*(REP>>1);let last=-1,auto=0,want=0,end,q;
 el.innerHTML='<div class="ws"></div>'+[...Array(N)].map((_,i)=>`<span>${p2(i%n*step)}</span>`).join('')+'<div class="ws"></div>';const it=[...el.querySelectorAll('span')];let lit=[];
 const paint=()=>{const y=el.scrollTop/R,i=Math.round(y),now=[];for(let k=Math.max(0,i-4);k<=Math.min(N-1,i+4);k++){const d=k-y,a=d*21,s=it[k];if(Math.abs(a)>88){s.style.opacity=0;now.push(s);continue}const z=Math.cos(a*Math.PI/180);s.style.transform=`translateY(${(Math.sin(a*Math.PI/180)*120-d*R).toFixed(1)}px) perspective(700px) rotateX(${(-a).toFixed(1)}deg) scale(${(.86+.14*z).toFixed(3)})`;s.style.opacity=(k==i?1:.16+.4*z*z).toFixed(2);now.push(s)}
  for(const s of lit)if(!now.includes(s))s.style.opacity=0;lit=now;
  if(i!=last){const first=last<0;last=i;if(!auto&&!first){tap();turn(part,i%n*step)}el.setAttribute('aria-valuenow',i%n*step)}};
 el.addEventListener('scroll',()=>{if(!q)q=requestAnimationFrame(()=>{q=0;paint()});clearTimeout(end);end=setTimeout(()=>{const was=auto;auto=0;const i=Math.round(el.scrollTop/R),j=mid+(was?want:i%n);if(Math.abs(i-mid)>n*2||was&&i%n!=want){auto=1;last=j;el.scrollTop=j*R;setTimeout(()=>auto=0,60)}else if(Math.abs(el.scrollTop-i*R)>.6)el.scrollTop=i*R;paint()},150)},{passive:true});
 for(const e of['touchstart','pointerdown','wheel'])el.addEventListener(e,()=>{auto=0},{passive:true});
 el.addEventListener('keydown',e=>{const k={ArrowDown:1,ArrowUp:-1}[e.key];if(k){e.preventDefault();el.scrollTo({top:(Math.round(el.scrollTop/R)+k)*R,behavior:calm?'auto':'smooth'})}});
 el.addEventListener('click',e=>{const i=it.indexOf(e.target);if(i>=0)el.scrollTo({top:i*R,behavior:calm?'auto':'smooth'})});
 return{to(v,now){const i=Math.round(el.scrollTop/R),t=Math.round(v/step)%n;let j=i-i%n+t;if(j-i>n/2)j-=n;if(i-j>n/2)j+=n;if(now||j<n||j>N-n)j=mid+t;want=t;if(j==i&&!now)return;auto=1;if(now){last=j;el.scrollTop=j*R;paint();setTimeout(()=>auto=0,120)}else el.scrollTo({top:j*R,behavior:calm?'auto':'smooth'})}}}
function spin(now){WH||=wheel($('#wh'),'h',24,1);WM||=wheel($('#wm'),'m',12,5);const m=mins(F[side]);WH.to(m/60|0,now);WM.to(m%60,now)}

async function save(e){if(!dur())return say('Конец должен быть позже начала');const b={type:F.t?'tournament':'practice',title:$('#ti').value,loc:+F.loc,start:zoned(F.day,F.h),end:endOf(),seats:F.n,fee:F.p,ask:F.ask,offer:F.offer,auto:!!F.auto,repeat:!!F.repeat};busy=true;
 try{if(F.id){cur=norm(await api('admin/games/'+F.id,'PUT',b));await load();tap('success');goBack(e);say('Сохранено')}else{const{id}=await api('admin/games','POST',b);await load();loc=0;tap('success');goTo('games',e);say(S.chat?'Игра создана, бот публикует её в чате':'Игра создана');const c=$(`[data-g="${id}"]`);if(c){c.classList.add('new');setTimeout(()=>c.scrollIntoView({block:'center',behavior:calm?'auto':'smooth'}),500)}}}catch(x){oops(x)}busy=false}
function box(){$('#bl').innerHTML=!inbox?'<div class="sk"></div><div class="sk"></div>':inbox.map(m=>`<div class="msg"><div class="bt"><b>${m.admin?t('toadm'):'TTCB'}</b><span class="mut">${rel(m.created)==t('today')?hm(m.created):when(m.created)}</span></div><p>${esc(m.text)}</p>${m.live?`<div class="ab"><button class="mini" id="bn0" data-x="${m.live}" data-no>${t('no')}</button><button class="mini pk" data-yes="${m.live}">${t('yes')}</button></div>`:''}</div>`).join('')||empty(t('nomsg'))}
async function openBox(e){inbox=null;S.unread=0;S.raw='';goTo('bot',e);try{inbox=await api('inbox');render()}catch(x){oops(x)}}
function ppl(){const q=$('#pq').value.toLowerCase();$('#pc').textContent=people?`Всего: ${people.length}`:'';$('#ppl').innerHTML=!people?'<div class="sk"></div>':people.filter(p=>(p.name+' '+p.username).toLowerCase().includes(q)).map(p=>{const o=openE==p.id;return`<button class="p ${o?'open':''}" style="--c:${C[p.hue]};grid-template-columns:48px minmax(0,1fr) auto" data-pe="${p.id}"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">Игр: ${p.games}${p.miss?`, неявок: ${p.miss}`:''}${p.dm?'':'<br>бот не открыт'}</span></div><span class="st">${p.admin?'админ':''}</span></button>${o?`<div class="pa" style="padding-left:60px">${p.username?`<button class="mini" data-w="${esc(p.username)}">Написать</button>`:''}${S.user.owner&&p.id!=S.user.id?`<button class="mini" id="ro" data-x="${p.id}">${p.admin?'Снять админа':'Сделать админом'}</button>`:''}</div>`:''}`}).join('')||empty('Никого не нашли')}
function locs(){const f=l=>`<form class="ask ok" data-lf="${l?.id||0}"><input name="name" required maxlength="40" placeholder="Название" value="${esc(l?.name)}"><input name="addr" maxlength="80" placeholder="Адрес" value="${esc(l?.addr)}"><input name="map" type="url" maxlength="400" placeholder="Ссылка на Google Maps" value="${esc(l?.map)}"><button class="play">${l?'Сохранить':'Добавить локацию'}</button></form>`;
 if($('#ll').contains(document.activeElement)&&document.activeElement.matches('input'))return;
 $('#ll').innerHTML=S.locs.map(l=>editL==l.id?f(l):`<div class="set">${ic('map-pin')}<button style="flex:1;padding:10px 0" data-le="${l.id}"><b style="font-weight:620">${esc(l.name)}</b><br><span class="mut" style="font-weight:450">${esc(l.addr)}</span></button><button role="switch" aria-label="Показывать" aria-checked="${!!l.active}" data-ls="${l.id}" style="padding:8px 0"><liq-sw data-k="l${l.id}"></liq-sw></button></div>`).join('')+(editL===null?`<h2>Новая локация</h2>${f()}`:'')}

/* ---------- sign-up with drops */
const land=i=>{const x=$$('.seat')[i]?.querySelector('i');x&&!calm&&x.animate([{transform:'scale(1.5,.45)'},{transform:'scale(.8,1.25)',offset:.35},{transform:'scale(1.1,.92)',offset:.65},{transform:'none'}],{duration:700,easing:'ease-out'})};
const allow=()=>new Promise(r=>{if(!TG||S.user.dm||!tg.requestWriteAccess||!tg.isVersionAtLeast('6.9'))return r();try{tg.requestWriteAccess(ok=>{if(ok){S.user.dm=1;api('me','POST',{dm:true}).catch(()=>{})}r()})}catch{r()}});
async function join(){busy=true;const b=$('#go');try{await allow();const g=full(await api(`games/${cur.id}/join`,'POST'));tap('success');
 if(g.me.state=='main'&&!adm&&!calm){const i=g.list.findIndex(p=>p.me),seat=$$('.seat')[i]?.querySelector('i')||$('.seat.free i');if(seat){await show(seat);b.classList.add('ball');await wait(330);b.style.visibility='hidden';await fly(b,seat,'#F64A96')}
  cur=g;b.style.visibility='';render();land(i);b.classList.add('ball');requestAnimationFrame(()=>requestAnimationFrame(()=>b.classList.remove('ball')));rain();setTimeout(()=>view=='game'&&scene('game'),520)}
 else{cur=g;render();scene('game');if(g.me.state!='main')await show($(`[data-r="${g.me.id}"]`),.6)}
 say(g.me.state=='main'?t('t_in'):t('t_res',{n:g.me.pos}))}catch(x){oops(x);refresh()}busy=false}
async function leave(){busy=true;const old=cur,i=(old.list||[]).findIndex(p=>p.me),first=old.res?.[0],swap=old.me.state=='main'&&old.auto&&first;try{const g=full(await api(`games/${old.id}/leave`,'POST'));tap('warning');
 if(i>=0&&!adm&&!calm){const el=$$('.seat')[i],c=el?.querySelector('i');await show(el);if(c)await c.animate([{transform:'none'},{transform:'scale(1.15,.8)',offset:.3},{transform:'translateY(60px) scale(.2,1.4)',opacity:0}],{duration:420,easing:'ease-in',fill:'forwards'}).finished;
  if(swap){const from=$(`[data-r="${first.id}"] i`);await show(from,.8);await fly(from,c,C[first.hue])}}
 cur=g;render();if(swap)land(g.list.findIndex(p=>p.id==first.id));scene('game');say(t(swap?'t_swap':'t_left'))}catch(x){oops(x);refresh()}busy=false}
async function confirm_(id){busy=true;try{const g=full(await api(`games/${id}/confirm`,'POST'));if(cur?.id==id)cur=g;tap('success');if(!calm)rain();if(view=='bot')inbox=await api('inbox');render();say(t('t_yes'))}catch(x){oops(x)}busy=false}
async function entry(id,b){busy=true;try{const old=cur,g=full(await api('admin/entries/'+id,'POST',b));cur=g;if(b.do=='promote'||b.do=='remove')openE=repl=null;tap('light');render();if(g.k!=old.k||b.do=='promote')scene('game')}catch(x){oops(x)}busy=false}
async function refresh(){try{if(view=='game'&&cur){const g=norm(await api('games/'+cur.id));if(view=='game'&&cur.id==g.id&&!busy&&JSON.stringify(g)!=JSON.stringify(cur)){const k=cur.k;cur=full(g);cur.list=g.list;cur.res=g.res;render();if(k!=g.k)scene('game')}}else await load(true)}catch(x){if(x?.error=='auth')stub()}}
function stub(){if($('.stub'))return;const b=S?.bot||document.body.dataset.bot;const d=document.createElement('div');d.className='stub';d.innerHTML=`<img alt="" src="/s/logo.png?v=${V}"><p>${t('outside')}</p>${b?`<a class="mini pk wa" href="https://t.me/${esc(b)}">${t('openbot')}</a>`:''}`;app.append(d)}

/* ---------- only deliberate touches open things: not the tap that stops a scroll, not a slip near the menu */
let moved=0,down=null,tapAt=0,tapXY=[0,0];
app.addEventListener('scroll',e=>{if(!e.target.closest?.('.wc'))moved=performance.now()},{capture:true,passive:true});
app.addEventListener('touchstart',e=>{const p=e.touches[0],n=performance.now();down={x:p.clientX,y:p.clientY,t:n,far:e.touches.length>1,rolling:n-moved<130};
 /* the second tap in the same place would call the text magnifier */
 if(n-tapAt<350&&Math.hypot(p.clientX-tapXY[0],p.clientY-tapXY[1])<24&&!e.target.closest('input,textarea,.sl,.wc,[role=switch]')){e.preventDefault();down.again=e.target}},{passive:false,capture:true});
app.addEventListener('touchmove',e=>{const p=e.touches[0];if(down&&Math.hypot(p.clientX-down.x,p.clientY-down.y)>9)down.far=1},{passive:true,capture:true});
app.addEventListener('touchend',()=>{if(!down)return;const n=performance.now();down.end=n;if(!down.far){tapAt=n;tapXY=[down.x,down.y];if(down.again)down.again.closest('button,a')?.click()}},{passive:true,capture:true});
app.addEventListener('click',e=>{const card=e.target.closest('.nc,.row,.next,.art'),d=down;if(!card||!d||performance.now()-(d.end||0)>700||e.detail===0)return;
 const news=card.matches('.nc'),held=d.end-d.t,bar=$('#tabs').getBoundingClientRect();
 if(d.far||d.rolling||moved>d.t-(news?250:0)||held>650||(news&&held<35)||(!$('#tabs').classList.contains('off')&&d.y>bar.top-28)){e.stopPropagation();e.preventDefault()}},true);
app.addEventListener('contextmenu',e=>{if(!e.target.closest('input,textarea'))e.preventDefault()});

/* ---------- events */
app.addEventListener('click',async e=>{const c=s=>e.target.closest(s);let x;if(busy||!S)return;
 if(x=c('#tabs button,button[data-v]')){if(x.dataset.v!=view){tap();goTo(x.dataset.v,e)}}
 else if(x=c('[data-g]')){tap('light');openGame(+x.dataset.g,e)}
 else if(c('.back'))goBack(e);
 else if(c('#bb'))openBox(e);
 else if(c('#toast'))$('#toast').classList.remove('on');
 else if(x=c('[data-n]')){tap('light');const v=x.dataset.n;openE=editL=null;if(v=='new')blank();if(v=='seek')Q={days:new Set(),parts:new Set(),loc:0,level:2};if(v=='news')openN.clear();if(v=='staff'){staff=null;api('admin/staff').then(x=>{staff=x;render()}).catch(oops)}if(v=='people'){people=null;api('admin/people').then(p=>{people=p;render()}).catch(oops)}goTo(v,e);if(v=='new'){$('#nd').scrollLeft=0;side='h';spin(1)}}
 else if(x=c('#no')){if(arm(x))leave()}
 else if(x=c('#go')){if(view=='new')save(e);else if(view=='seek')sendSeek(e);else if(!cur?.open)return;else if(!cur.me)join();else if(cur.me.state=='main'&&cur.me.confirm=='wait')confirm_(cur.id);else if(arm(x))leave()}
 else if(c('#adm')){adm=!adm;openE=repl=null;tap();x=c('#adm');x.setAttribute('aria-checked',adm);render()}
 else if(x=c('[data-e]')){const i=+x.dataset.e;openE=openE==i?null:i;tap();render()}
 else if(x=c('[data-d]')){const i=+x.dataset.id;if(x.dataset.d=='repl'){repl=repl==i?null:i;render();if(repl){say(cur.res.length?'Теперь выберите человека из резерва':'В резерве пока никого');show($('[data-r]'),.45)}}else{if(x.matches('[role=switch]')){x.setAttribute('aria-checked',x.getAttribute('aria-checked')!='true');tap()}entry(i,{do:x.dataset.d})}}
 else if(x=c('[data-put]')){if(repl||free(cur))entry(+x.dataset.put,{do:'promote',instead:repl});else say(t('e_full'))}
 else if(x=c('#rm')){if(arm(x,'Точно убрать?'))entry(+x.dataset.x,{do:'remove'})}
 else if(x=c('#cg')){if(arm(x,'Точно отменить? Все получат сообщение')){busy=true;try{await api('admin/games/'+cur.id,'DELETE');await load();goBack(e);say('Игра отменена, игроки получили сообщение')}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-a]')){const a=x.dataset.a,g=cur;tap('light');
  if(a=='inv')go2(`https://t.me/share/url?url=${encodeURIComponent(link(g))}&text=${encodeURIComponent(t('invtext',{g:line(g)}))}`);
  if(a=='cal'){const z=s=>new Date(s*1000).toISOString().replace(/[-:]|\.\d+/g,'');go2(`https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent('TTCB: '+g.name)}&dates=${z(g.start)}/${z(g.end)}&location=${encodeURIComponent(g.loc.name+', '+g.loc.addr+', Beograd')}`)}
  if(a=='edit'){F={id:g.id,t:g.t,title:g.title,loc:g.loc.id,day:key(g.start),h:hm(g.start),e:hm(g.end),n:g.n,p:g.p,ask:g.ask,offer:g.offer,auto:g.auto,repeat:g.repeat};side='h';goTo('new',e);spin(1);$('#nd [aria-pressed=true]')?.scrollIntoView({inline:'center',block:'nearest'})}
  if(a=='guest'){x.outerHTML='<form id="gf" style="grid-column:1/-1;display:flex;gap:8px"><input class="fld" id="gn" maxlength="40" placeholder="Имя гостя" required autocomplete="off"><button class="mini pk" style="height:auto">Добавить</button></form>';$('#gn').focus()}}
 else if(x=c('[data-nw]')){tap('light');const i=+x.dataset.nw;openN.add(i);goTo('news',e);const n=$('#n'+i),v=$('#v-news');await wait(350);v.scrollTo({top:n.offsetTop+$('#v-news .head').offsetHeight-90,behavior:calm?'auto':'smooth'})}
 else if(x=c('[data-nm]')){openN.add(+x.dataset.nm);tap();newsList()}
 else if(x=c('.art a')){e.preventDefault();go2(x.href)}
 else if(x=c('[data-u]'))go2(x.dataset.u);
 else if(x=c('[data-w]'))go2('https://t.me/'+x.dataset.w);
 else if(x=c('[data-yes]')){await confirm_(+x.dataset.yes)}
 else if(x=c('[data-no]')){if(arm(x)){busy=true;try{await api(`games/${x.dataset.x}/leave`,'POST');inbox=await api('inbox');render();say(t('t_left'))}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-p]')){busy=true;try{S.seeks=await api(`seeks/${x.dataset.p}/reply`,'POST');tap('success');render();$('#v-pals').scrollTo({top:0,behavior:calm?'auto':'smooth'});B[0].T=[-.06,.24,.40,W];B[1].T=[.26,.28,.42,P];wv+=1.6;setTimeout(()=>view=='pals'&&scene('pals'),2600)}catch(y){oops(y)}busy=false}
 else if(x=c('#ds')){if(arm(x)){try{S.seeks=await api('seeks/'+x.dataset.x,'DELETE');render()}catch(y){oops(y)}}}
 else if(x=c('[data-sw]')){const k=x.dataset.sw,on=!S.user[k];S.user[k]=on;x.setAttribute('aria-checked',on);if(k=='n_remind')$('#rb').classList.toggle('shut',!on);tap();api('me','POST',{[k]:on}).catch(oops)}
 else if(c('#nr')){F.auto=+!F.auto;tap('light');form()}
 else if(c('#rp')){F.repeat=+!F.repeat;tap();form()}
 else if(x=c('#tb button')){if(side!=x.dataset.t){side=x.dataset.t;tap('light');times();spin()}}
 else if(x=c('#ty button')){F.t=$$('#ty button').indexOf(x);if(!F.id){F.n=F.t?20:16;F.p=F.t?1000:500;F.h=F.t?'12:00':'19:00';F.e=F.t?'16:00':'21:00';side='h';spin()}tap('light');form();wv+=.6}
 else if(x=c('button.chip')){const p=x.parentNode.id,k=x.dataset.k;tap();
  if(p=='kd'){if(!k)Q.days.clear();else Q.days.has(k)?Q.days.delete(k):Q.days.add(k);seekForm()}
  else if(p=='kp'){Q.parts.has(k)?Q.parts.delete(k):Q.parts.add(k);seekForm()}
  else if(p=='kl'){Q.loc=+k;seekForm()}
  else if(p=='locs'){loc=+k;render();ev+=120;ex=.5}
  else{if(p=='nl')F.loc=+k;if(p=='nd')F.day=k;form()}}
 else if(x=c('[data-pe]')){const i=+x.dataset.pe;openE=openE==i?null:i;ppl()}
 else if(x=c('#sr')){if(arm(x,'Точно снять?')){try{await api(`admin/people/${x.dataset.x}/admin`,'POST');staff=await api('admin/staff');render();say('Больше не админ')}catch(y){oops(y)}}}
 else if(x=c('#si')){if(arm(x,'Точно?')){try{staff=await api('admin/staff/'+x.dataset.x,'DELETE');render()}catch(y){oops(y)}}}
 else if(x=c('#ro')){if(arm(x,'Точно?')){try{people=await api(`admin/people/${x.dataset.x}/admin`,'POST');ppl()}catch(y){oops(y)}}}
 else if(x=c('[data-le]')){editL=+x.dataset.le;locs()}
 else if(x=c('[data-ls]')){const l=S.locs.find(l=>l.id==x.dataset.ls);tap();x.setAttribute('aria-checked',!l.active);try{await api('admin/locs/'+l.id,'PUT',{name:l.name,addr:l.addr,map:l.map,active:!l.active});await load()}catch(y){oops(y)}}});
app.addEventListener('submit',async e=>{e.preventDefault();if(busy)return;busy=true;const f=e.target;document.activeElement?.blur();try{
 if(f.id=='sa'){const n=staff?.admins.length;staff=await api('admin/staff','POST',{username:$('#sn').value});f.reset();tap('success');render();say(staff.admins.length>n?'Админ добавлен, бот ему написал':'Записал. Станет админом, когда откроет бота')}
 if(f.id=='gf'){cur=full(await api(`admin/games/${cur.id}/guest`,'POST',{name:$('#gn').value}));render();scene('game')}
 if(f.dataset.lf!=null){const d=Object.fromEntries(new FormData(f)),id=+f.dataset.lf,l=S.locs.find(l=>l.id==id);await api('admin/locs'+(id?'/'+id:''),id?'PUT':'POST',{...d,active:l?!!l.active:true});editL=null;await load();say('Сохранено')}}catch(x){oops(x)}busy=false});
app.addEventListener('input',e=>{if(e.target.id=='pq')ppl();if(e.target.id=='ti')F.title=e.target.value});
/* fresh data while the screen is open; a new release reloads the page by itself */
const typing=()=>SL.some(x=>x.held())||document.activeElement?.matches?.('input,textarea')||armed;
setInterval(()=>{if(!document.hidden&&S&&!busy&&!typing()&&!['new','locs','seek','news','staff'].includes(view))refresh()},8000);
document.addEventListener('visibilitychange',async()=>{if(document.hidden||!S)return;try{if((await api('version')).v!=V&&!['new','seek'].includes(view)&&!typing())return location.reload()}catch{}if(!busy&&!typing()&&!['new','seek','news','locs'].includes(view))refresh()});

/* the sheet scrolled under the phone's status bar: keep clock and Telegram buttons readable */
const cap_=()=>{const v=$('#v-'+view);fade(v);$('#cap').classList.toggle('on',v.scrollTop>v.querySelector('.head').offsetHeight-70)};app.addEventListener('scroll',cap_,true);

/* ---------- start */
F={n:16,p:500,ask:4,offer:20};Q={days:new Set(),parts:new Set(),loc:0,level:2};
SL.push(slider('n','n',2,40,1,[2,8,16,24,32,40],n=>n+' '+plu('spots',n,'ru')),slider('p','p',0,3000,100,[0,500,1000,2000,3000],n=>n?n+' RSD':'Бесплатно'),
 slider('a','ask',2,8,1,[2,4,6,8],n=>`за ${n} ${plu('hours',n,'ru')}`),slider('o','offer',5,60,5,[5,20,40,60],n=>n+' мин'),
 slider('r','h',1,6,1,[1,2,3,4,5,6],n=>t('before',{n:n+' '+plu('hours',n)}),{v:'me',obj:()=>R_,done:h=>{S.user.remind_h=h;api('me','POST',{remind_h:h}).catch(oops)}}),
 slider('l','level',1,3,1,[1,2,3],n=>t('l'+n),{v:'seek',obj:()=>Q,txt:()=>'',lab:n=>['l1','l2','l3'].map(k=>t(k))[n-1]}));
if(TG){document.body.classList.add('tg');tg.ready();tg.expand();const theme=()=>{document.documentElement.dataset.theme=tg.colorScheme};theme();tg.onEvent('themeChanged',theme);tg.BackButton.onClick(()=>goBack());
 const v=n=>tg.isVersionAtLeast(n);if(v('7.7'))tg.disableVerticalSwipes();if(v('6.1')){tg.setHeaderColor('#171717');tg.setBackgroundColor('#171717')}
 if(v('8.0')&&['ios','android'].includes(tg.platform))try{tg.requestFullscreen()}catch{}}
const lc=(tg?.initDataUnsafe?.user?.language_code||navigator.language||'ru').slice(0,2);lang=['ru','uk','be','kk'].includes(lc)?'ru':['sr','hr','bs'].includes(lc)?'sr':'en';words();
size();cv.style.background='#171717';$('#list').innerHTML='<div class="sk"></div>'.repeat(4);
$('#v-games').classList.add('on');scene('games');gp=1;
if(calm){edge();blob();draw(0)}else requestAnimationFrame(tick);
const first=async n=>{try{await load();goTo('games');const g=+(new URLSearchParams(location.search).get('g')||(tg?.initDataUnsafe?.start_param||'').replace('g',''));if(g)openGame(g)}catch(x){if(x?.error=='auth')return stub();if(n<6)setTimeout(()=>first(n+1),1500*(n+1));else oops(x)}};first(0);
}
