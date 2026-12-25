/* TTCB mini app: data, screens and actions. Scene and drops live in scene.js. */
{
const tg=self.Telegram?.WebApp,TG=!!tg?.initData,app=$('#app'),V=document.body.dataset.v;
const ic=n=>`<svg class="i"><use href="#${n}"/></svg>`,esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const C=['#ffb3d3','#c9cff5','#ffd2a8','#e3dde0','#f7a1c5','#aeb8f0'],TABS=['games','pals','club','mine','me'];
const R_={h:2};let S=null,loc=0,stack=[],adm=false,openE=null,repl=null,busy=false,inbox=null,people=null,staff=null,Q=null,openN=new Set(),editL=null,tm;

/* ---------- server */
async function api(path,method='GET',body){
 let r;try{r=await fetch('/api/'+path,{method,headers:{'X-Init':tg?.initData||'','X-Dev':self.DEVUSER||'',...(body?{'Content-Type':'application/json'}:{})},body:body&&JSON.stringify(body)})}catch{throw{error:'net'}}
 if(r.status==401)throw{error:'auth'};const j=await r.json().catch(()=>({error:'net'}));if(!r.ok)throw{error:j.error||'net'};return j}
const oops=e=>{if(e?.error=='auth')return stub();if(!e?.error)console.error(e);const k='e_'+(e?.error||'net');say(t(TX[k]?k:'e_net'));tap('rigid');if(e?.error=='not_found')load().catch(()=>{})};
const norm=g=>({...g,t:+(g.type=='tournament'),name:g.title||t(g.type),n:g.seats,p:g.fee,live:g.asked,open:g.status=='open'&&g.start>Date.now()/1000,on:g.status=='open'&&g.start<=Date.now()/1000&&g.end>Date.now()/1000});
const full=g=>{const x=norm(g);S.games=S.games.map(o=>o.id==x.id?{...o,...x,list:undefined,res:undefined}:o);return x};
let animAt=-1e9;
async function load(quiet){const j=await api('boot');const a=JSON.stringify({...j,now:0});if(quiet&&S&&S.raw==a)return;j.raw=a;const w=j.user.lang!=lang;lang=j.user.lang;j.games=j.games.map(norm);j.past=j.past.map(norm);S=j;if(performance.now()-animAt<6000)j.user.anim=+!calm;else if(j.user.anim!=null)setCalm(!j.user.anim);if(w)words();render()}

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
 $('#bb').ariaLabel=t('bot');$$('.back').forEach(b=>b.ariaLabel=t('back'));$$('#tabs button').forEach((b,i)=>b.ariaLabel=t(TABS[i]=='me'?'prof':TABS[i]))}

/* the top row melts away before it reaches the clock */
function fade(v){const s=v.scrollTop,H=HH;
 /* pulled down: the liquid stretches to the top edge; pulled up: the space below keeps the sheet's colour */
 zoom=s<0?1-s/H:1;cv.style.transform=s<0?`translateY(${s}px)`:'';app.classList.toggle('dn',s>0);
 const h=v.querySelector('.head').firstElementChild,o=Math.max(0,1-v.scrollTop/46);h.style.opacity=o;h.style.pointerEvents=o<.4?'none':'';
 /* the title goes out before it touches Telegram's own buttons */
 const b=h.nextElementSibling;if(b){const y=b.offsetTop-s-SAFE();b.style.opacity=s>0?Math.max(0,Math.min(1,(y-4)/34)):''}}
let safe_=null;const SAFE=()=>safe_??=(parseFloat(getComputedStyle($('#v-games .head')).paddingTop)||18)-18;addEventListener('resize',()=>{safe_=null});if(TG)for(const e of['safeAreaChanged','contentSafeAreaChanged','fullscreenChanged'])tg.onEvent(e,()=>{safe_=null})

/* ---------- navigation */
/* while a screen is sliding in, a finger must not pull it: the page would hang in between and then jump into place */
let held=null,heldT=0;
function hold_(el){if(calm)return;held?.classList.remove('in_');held=el;el.classList.add('in_');clearTimeout(heldT);heldT=setTimeout(()=>{el.classList.remove('in_');if(held==el)held=null},720)}
let early=false;
app.addEventListener('touchstart',e=>{if(e.touches.length==1)early=!!held},{passive:true,capture:true});
app.addEventListener('touchmove',e=>{if(early&&e.cancelable&&!e.target.closest('.tabs,.wc,.sl'))e.preventDefault()},{passive:false,capture:true});
function goTo(v,e,back){if(!back&&!TABS.includes(v))stack.push(view);if(TABS.includes(v))stack=[];
 const el=$('#v-'+v);view=v;$$('.view').forEach(x=>x.classList.toggle('on',x==el));if(cv.parentNode!=el)el.prepend(cv);el.scrollTop=0;fade(el);$('#cap').classList.remove('on');hold_(el);
 const tab=TABS.indexOf(v);$('#tabs').classList.toggle('off',tab<0);$('#cta').classList.toggle('on',['game','new','seek','score'].includes(v));
 if(tab>=0){tt=$('#tabs').clientWidth/TABS.length*(tab+.5);if(calm){ta=tb=tt;blob()}$$('#tabs button').forEach((b,i)=>i==tab?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'))}
 if(TG)stack.length?tg.BackButton.show():tg.BackButton.hide();
 render();const p=e&&e.clientX!=null&&e.detail?at(e):[0,-1];scene({people:'me',locs:'pals',admin:'bot',staff:'me'}[v]||v,p);ex=.5;ev=calm?0:-170;edge()}
function goBack(e){const v=stack.pop()||'games';if(v=='game'&&cur)openGame(cur.id,e,true);else goTo(v,e,true)}
async function openGame(id,e,back){const s=S.games.find(g=>g.id==id)||S.past.find(g=>g.id==id);openE=repl=null;if(!back)adm=false;
 if(s){cur=cur?.id==id&&cur.list?cur:{...s,list:null,res:null};goTo('game',e,back)}
 try{const g=norm(await api('games/'+id));if(cur&&cur.id!=id&&view=='game')return;cur=g;if(view=='game'){render();scene('game')}else if(!s)goTo('game',e,back)}catch(x){oops(x);if(view=='game'&&!cur?.list)goBack()}}

/* ---------- screens */
const span=g=>hm(g.start)+'–'+hm(g.end);
const row=g=>{const f=free(g);return`<button class="row" data-g="${g.id}"><span class="day"><strong>${dnum(g.start)}</strong>${wd(g.start)}</span><span><b>${esc(g.name)}</b><small>${span(g)}<br>${esc(g.loc.name)}, ${g.p?fee(g.p):low(fee(0))}</small></span><span class="left">${g.on?t('live'):!g.open?'':tag(g)||(f&&!g.r?`<strong>${f}</strong>${plu('spots',f)}`:t('full'))}</span></button>`};
const hero=g=>{const f=free(g);return`<button class="next ${g.t?'t':''}" data-g="${g.id}"><span class="bt"><b style="font-size:20px">${esc(g.name)}</b><span class="pill">${g.on?t('live'):tag(g)||(f&&!g.r?f+' '+plu('spots',f):t('hasres'))}</span></span><span class="big">${hm(g.start)}<i>${t('till',{t:hm(g.end)})}</i></span><span class="bt"><span>${dayOf(g)}, ${esc(g.loc.name)}</span><span>${fee(g.p)}</span></span></button>`};
const empty=s=>`<p class="mut" style="padding:30px 12px;text-align:center;font-size:16px">${s}</p>`;
function render(){if(!S)return;
 $('#bn').textContent=S.unread||'';
 if(view=='games'){const L=S.locs.filter(l=>l.active),sl=$('#locs').scrollLeft;$('#locs').innerHTML=chip(0,t('all'),!loc)+L.map(l=>chip(l.id,esc(l.name),loc==l.id)).join('');$('#locs').scrollLeft=sl;
  const l=S.games.filter(g=>(g.open||g.on)&&(!loc||g.loc.id==loc));const ns=$('.nw')?.scrollLeft||0;$('#list').innerHTML=S.matches.filter(m=>m.ask).map(m=>mrow(m)).join('')+(l.length?hero(l[0]):empty(t('nogames')))+strip()+l.slice(1).map(row).join('');if(ns)$('.nw').scrollLeft=ns}
 if(view=='pals')$('#pals').innerHTML=`<button class="next" data-n="seek" style="margin-bottom:0"><span class="bt"><b style="font-size:24px">${t('mkseek')}</b><span class="plus">${ic('plus')}</span></span></button><h2>${t('others')}</h2>`+(S.seeks.map(p=>`<div class="post"><div class="bt"><div class="who" role="button" tabindex="0" data-pl="s${p.id}" style="--c:${C[p.hue]}"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><br><span class="mut">${p.level?t('l'+p.level):dshort(p.created)}</span></div></div></div><div class="wrap tags">${tags(p)}</div>${p.text?`<p>${esc(p.text)}</p>`:'<p></p>'}${p.mine?`<div class="bt"><span class="mut">${t('repl',{n:p.n})}</span><button class="mini" style="background:var(--sheet)" id="ds" data-x="${p.id}">${t('del')}</button></div>`:p.said?p.username?`<button class="play ok" data-w="${esc(p.username)}">${t('write')}</button>`:`<div class="play ok wa">${t('told')}</div>`:`<button class="play" data-p="${p.id}">${t('play')}</button>`}</div>`).join('')||empty(t('noseek')));
 if(view=='mine'){const m=S.games.filter(g=>g.me&&(g.open||g.on));$('#mc').textContent=m.length?t('ahead',{n:m.length}):t('nothing');
  $('#mine').innerHTML=(m.map(row).join('')||`<button class="next" data-v="games"><span class="bt"><b style="font-size:20px">${t('pick')}</b>${ic('chevron-right')}</span></button>`)+(S.past.length?`<h2>${t('played')}</h2>`+S.past.map(row).join(''):'')}
 if(view=='me'){const u=S.user;$('#un').textContent=u.name;$('#un').classList.toggle('long',u.name.length>11);const af=$('#v-me .logo');if(u.photo&&af.dataset.p!=u.photo){af.dataset.p=u.photo;const i=new Image;i.onload=()=>af.src=u.photo;i.src=u.photo}
  $('#me').innerHTML=`<div class="nums"><div><strong>${u.games}</strong>${plu('games',u.games)}</div><div><strong>${u.weeks}</strong>${plu('weeks',u.weeks)}</div>${u.won+u.lost?`<div><strong>${u.won}</strong>${plu('won',u.won)}</div><div><strong>${u.lost}</strong>${plu('lost',u.lost)}</div>`:''}</div>${rate(u.club,true)}<h2>${t('awards')}</h2>${awards(u.awards)}<h2>${t('notif')}</h2>${sw('n_remind','bell',t('n1'),u.n_remind)}`;if(!SL.some(x=>x.held()))R_.h=u.remind_h;$('#l-r').textContent=t('n1h');$('#rb').classList.toggle('shut',!u.n_remind);SL.forEach(x=>x.v=='me'&&x.sync());
  $('#me2').innerHTML=sw('n_new','calendar-event',t('n2'),u.n_new)+`<h2>${t('look')}</h2>`+sw('anim','droplet',t('anim'),!calm)+(homeOk?`<button class="set" id="hs">${ic('device-mobile')}<span>${t('tohome')}</span>${ic('chevron-right')}</button>`:'')+(S.matches.length?`<h2>${t('matches')}</h2>`+S.matches.slice(0,10).map(m=>mrow(m)).join(''):'')+
  (u.admin?`<button class="next" data-n="admin" style="margin:26px 0 0"><span class="bt"><b style="font-size:24px">Админка</b><span class="plus">${ic('settings')}</span></span></button>`:'')}
 if(view=='admin')adminHome();if(view=='staff')staffList();if(view=='game'&&cur)game();if(view=='new')form();if(view=='player')playerView();if(view=='cash')cashView();if(view=='club')clubView();if(view=='tour')tourView();if(view=='seek')seekForm();if(view=='score')scoreForm();if(view=='news')newsList();if(view=='bot')box();if(view=='people')ppl();if(view=='locs')locs();
 if(view!='game')$('#cta').classList.remove('duo');watch()}
function game(){const g=cur,m=g.me,main=m?.state=='main',ask=main&&m.confirm=='wait',dl=hm(g.deadline);
 $('#gt').textContent=span(g);$('#gs').textContent=`${g.name}, ${low(dayOf(g))} ${dlong(g.start)}`;$('#v-game').style.setProperty('--hc',g.t?'#fff':'#171717');
 const top=!g.open?'':ask?`<div class="ask"><b>${t('askh',{d:low(rel(g.start)||wd(g.start)),t:hm(g.start)})}</b>${m.late?t('askl'):t('asks',{t:hm(m.offer||g.deadline)})}</div>`:main&&g.live?`<div class="ask ok"><b>${t('okh')}</b></div>`:'';
 const info=g.open&&!main||g.open&&!g.live?`<div class="info">${ic('bell')}<div><b>${g.live?t('cfon'):t('cfat',{t:hm(g.start-g.ask*3600)})}</b><span class="mut">${t(g.live?'cfonsub':'cfsub',{t:dl})}</span></div></div>`:'';
 const ms=g.matches&&(g.matches.length||g.can)?`<h2${top||plan(g)?'':' style="margin-top:4px"'}>${t('matches')}</h2>`+(g.matches.map(m=>mrow(m,adm&&S.user.admin)).join('')||`<p class="mut" style="margin-bottom:14px">${t('nomatch')}</p>`):'';
 let h=top+plan(g)+ms+`<div class="acts"><button data-u="${esc(g.loc.map)}"><i>${ic('route')}</i>${t('route')}</button><button data-a="inv"><i>${ic('user-plus')}</i>${t('invite')}</button><button data-a="cal"><i>${ic('calendar-event')}</i>${t('cal')}</button></div><div class="info">${ic('map-pin')}<div><b>${esc(g.loc.name)}</b><span class="mut">${esc(g.loc.addr)}</span></div></div><div class="info">${ic('cash')}<div><b>${fee(g.p)}</b>${g.p?`<span class="mut">${t('cash')}</span>`:''}</div></div>${info}`;
 if(!g.list){$('#gb').innerHTML=h;const b=$('#go');b.className='';b.textContent='…';b.disabled=true;return}
 const was=game.id==g.id?game.k:g.k;game.id=g.id;game.k=g.k;
 h+=`<div class="h"><h2>${t('going')} ${was!=g.k&&!calm?`<span class="roll"><span>${was}<br>${g.k}</span></span>`:g.k} ${t('of')} ${g.n}</h2>${S.user.admin?`<button class="tgl" id="adm" role="switch" aria-checked="${adm}">${t('adm')}<liq-sw data-k="adm"></liq-sw></button>`:''}</div>`;
 if(adm)h+=g.list.map((p,i)=>rowA(p,i,g)).join('')+(free(g)?empty(`Свободно: ${free(g)}`):'')+(g.open?`<div class="adm-t"><button class="mini" data-a="guest">Добавить гостя</button><button class="mini" data-a="edit">Изменить игру</button><button class="mini" id="cg" data-x="" style="grid-column:1/-1">Отменить игру</button></div>`:'');
 else h+=`<div class="seats">${g.list.map((p,i)=>`<div ${p.guest?'':`role="button" tabindex="0" data-pl="e${p.id}"`} class="seat ${p.me?'me':''} ${g.live&&p.confirm=='yes'?'yes':''}" style="--c:${C[p.hue]}"><i>${ava(p)}</i><span>${esc(who(p))}</span><small>${dshort(p.ts)}<br>${hm(p.ts)}</small></div>`).join('')+(g.open?`<div class="seat free"><i></i><span>${t('open')}</span></div>`.repeat(free(g)):'')}</div>`;
 if(g.open||g.res.length)h+=`<div class="h"><h2>${t('res')}</h2><span class="mut">${t('bytime')}</span></div>`+(g.res.map((p,i)=>`<div class="p ${p.me?'me':''}" style="--c:${C[p.hue]}" data-r="${p.id}"><em>${i+1}</em><i>${ava(p)}</i><div><b>${esc(p.me?t('you'):p.name)}</b><span class="mut">${when(p.ts)}</span></div>${adm&&g.open?`<button class="mini ${free(g)||repl?'pk':''}" data-put="${p.id}">Поставить</button>`:`<span class="st">${i?'':t('next')}</span>`}</div>`).join('')||`<p class="mut">${t('nores')}</p>`);
 $('#gb').innerHTML=h;cta()}
function rowA(p,i,g){const st=!g.live?'':p.late?'late':p.confirm=='yes'?'yes':p.offer?'offer':'wait',o=openE==p.id;
 return`<button class="p ${p.me?'me':''} ${p.confirm=='yes'&&g.live?'yes':''} ${o?'open':''}" style="--c:${C[p.hue]}" data-e="${p.id}" aria-expanded="${o}"><em>${i+1}</em><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">${when(p.ts)}${st?`<br><span class="${st=='yes'?'':'st w'}">${t('st_'+st)}</span>`:''}${!p.guest&&!p.dm?'<br>бот не открыт':''}</span></div><span class="st">${repl==p.id?'меняем':g.p?p.paid?t('paid'):t('unpaid'):''}</span></button>`+
 (o?`<div class="pa">${g.open?`<button class="mini ${repl==p.id?'go':''}" data-d="repl" data-id="${p.id}">Заменить</button>`:''}${g.open&&g.live&&p.confirm!='yes'?`<button class="mini" data-d="confirm" data-id="${p.id}">Придёт</button>`:''}${g.p?`<button class="tgl full" role="switch" aria-checked="${!!p.paid}" data-d="paid" data-id="${p.id}">Оплачено<liq-sw data-k="p${p.id}"></liq-sw></button>`:''}${!g.open?`<button class="tgl full" role="switch" aria-checked="${p.came!==0}" data-d="came" data-id="${p.id}">Пришёл<liq-sw data-k="c${p.id}"></liq-sw></button>`:''}${p.username?`<button class="mini" data-w="${esc(p.username)}">Написать</button>`:''}${g.open?`<button class="mini" id="rm" data-x="${p.id}">Убрать</button>`:''}</div>`:'')}
function cta(){const g=cur,m=g.me,b=$('#go');if(!g.open&&canScore(g)){$('#cta').classList.remove('duo');b.disabled=false;b.className='';b.textContent=t('addscore');return}const duo=!!(g.open&&m?.state=='main'&&m.confirm=='wait');$('#cta').classList.toggle('duo',duo);b.disabled=!g.open;$('#no').textContent=t('no');
 const f=free(g)&&!g.r;b.className=!g.open||duo?'':m?'in':f?'':'wait';b.textContent=g.on?t('live'):!g.open?t('closed'):duo?t('yes'):m?m.state=='main'?t('cancel'):t('exit',{n:m.pos}):f?t('join'):t('joinres')}

/* ---------- rating and tournaments, mirrored from the club's site */
let K=null,ctab='r',Tr=null,openC='',kAt=0;
const hue=s=>{let h=0;for(const c of s)h=(h*31+c.charCodeAt(0))>>>0;return C[h%6]},letter=n=>esc((n||'?')[0].toUpperCase()),up_=d=>d?`<svg class="tr_ ${d>0?'u':'d'}" viewBox="0 0 10 8" aria-hidden="true"><path d="M5 0L10 8H0Z"/></svg>`:'';
async function loadClub(force){if(!force&&K&&performance.now()-kAt<60000)return;kAt=performance.now();try{const k=await api('club');if(JSON.stringify(k)!=JSON.stringify(K)){K=k;if(view=='club')clubView()}}catch(x){kAt=0;if(!K)oops(x)}}
/* the first three stand on drops: the winner in the middle and higher */
const podium=(L,val)=>`<div class="pod">${[1,0,2].map(i=>{const p=L[i];return p?`<div class="pd p${i+1}"><i>${i+1}</i><b style="--l:${Math.max(...p.name.split(' ').map(w=>w.length))}">${esc(p.name)}</b><span>${val(p)}</span></div>`:'<div></div>'}).join('')}</div>`;
function clubView(){$('#ch').textContent=t(ctab=='r'?'club':'tours');$('#cs').classList.toggle('b',ctab=='t');$$('#cs button').forEach(b=>{b.textContent=t(b.dataset.c=='r'?'club':'tours');b.setAttribute('aria-pressed',b.dataset.c==ctab)});
 const rate=ctab=='r',q=$('#cq').value.trim().toLowerCase();$('#cq').hidden=!rate||!K?.players.length;$('#cq').placeholder=t('find');$('#cp').textContent=K?.ts&&Date.now()/1000-K.ts>5400?t('asof',{t:when(K.ts)}):K?.players.length?rate?(n=>n+' '+plu('people',n))(K.players.filter(p=>p.rank).length):(n=>n+' '+plu('tours',n))(K.tours.length):'';
 if(!K||!K.players.length){$('#cpod').innerHTML='';$('#cl').innerHTML=K?empty(t('clubsoon')):'<div class="sk"></div>'.repeat(4);return}
 if(rate){const A=K.players.filter(p=>p.name.toLowerCase().includes(q)),live=A.filter(p=>p.rank),old=A.filter(p=>!p.rank);$('#cpod').innerHTML=q?'':podium(live,p=>p.rating);
  $('#cl').innerHTML=((q?live:live.slice(3)).map(prow).join('')+(old.length?`<h2>${t('inact')}</h2>`+old.map(prow).join(''):''))||empty(t('noone'))}
 else{$('#cpod').innerHTML='';const next=K.tours.filter(x=>!x.done).reverse(),past=K.tours.filter(x=>x.done);
  $('#cl').innerHTML=next.map(x=>`<button class="next t" data-t="${esc(x.id)}" style="margin-top:12px"><span class="bt"><b style="font-size:22px;line-height:1.2">${esc(x.name)}</b><span class="pill">${x.free?t('nfree',{n:x.free}):t('nofree')}</span></span><span class="bt" style="margin-top:22px"><span>${cap(rel(zoned(x.day,'12:00'))||wd(zoned(x.day,'12:00'),'long'))}, ${dlong(zoned(x.day,'12:00'))}</span><span>${x.n} ${t('of')} ${x.cap}</span></span></button>`).join('')+(next.length?`<h2>${t('past')}</h2>`:'<div style="height:12px"></div>')+past.map(x=>{const z=zoned(x.day,'12:00');return`<button class="row tr" data-t="${esc(x.id)}"><span class="day"><strong>${dnum(z)}</strong>${f_(z,{month:'short'}).replace('.','')}</span><span><b>${esc(x.name)}</b><small>${x.top[0]?`<span class="w1">1</span>${esc(x.top[0].name)}`:x.n+' '+plu('people',x.n)}</small></span>${ic('chevron-right')}</button>`}).join('')}}
const prow=p=>{const o=openC==p.id,n=p.won+p.lost;return`<button class="p cr ${o?'open':''}" data-cp="${esc(p.id)}" aria-expanded="${o}" style="--c:${hue(p.name)}"><em>${p.rank||''}${p.rank&&p.move?`<s>${up_(p.move)}${Math.abs(p.move)}</s>`:''}</em><i>${letter(p.name)}</i><div><b>${esc(p.name)}</b><span class="mut">${p.tours} ${plu('tours',p.tours)}</span></div><span class="rt">${p.rating??t('norate')}${up_(p.trend=='up'?1:p.trend=='down'?-1:0)}</span></button>${o?`<div class="cx"><div><strong>${p.won}</strong>${plu('won',p.won)}</div><div><strong>${p.lost}</strong>${plu('lost',p.lost)}</div><div><strong>${n?Math.round(p.won/n*100)+'%':'0%'}</strong>${t('winrate')}</div>${S.user.club?.id==p.id?`<button class="mini" data-me_="">${t('notme')}</button>`:S.user.club?'':`<button class="mini pk" data-me_="${esc(p.id)}">${t('itsme')}</button>`}</div>`:''}`};
async function openTour(id,e){Tr={...K.tours.find(x=>x.id==id)};goTo('tour',e);try{const x=await api('club/'+id);if(Tr?.id==id){Tr=x;if(view=='tour')tourView()}}catch(y){oops(y)}}
function tourView(){const x=Tr,z=zoned(x.day,'12:00');$('#th').textContent=x.name;$('#tp').textContent=`${cap(rel(z)||wd(z,'long'))}, ${dlong(z)}`+(x.done?'':', '+(x.free?low(t('nfree',{n:x.free})):low(t('nofree'))));
 const top=new Map(x.top.map((p,i)=>[p.id||p.name,i+1])),L=x.list&&[...x.list].sort((a,b)=>(top.get(a.id)||top.get(a.name)||9)-(top.get(b.id)||top.get(b.name)||9)||(b.rating||0)-(a.rating||0));
 $('#tl').innerHTML=(x.top.length?podium(x.top,p=>p.rating??''):'')+(L?L.length?`<h2${x.top.length?'':' style="margin-top:4px"'}>${t('members')} ${L.length}</h2>`+L.map((p,i)=>`<div class="p cr" style="--c:${hue(p.name)}"><em>${i+1}</em><i>${letter(p.name)}</i><div><b>${esc(p.name)}</b></div><span class="rt">${p.rating??t('norate')}</span></div>`).join(''):'':'<div class="sk"></div>'.repeat(3))+(x.url?`<button class="play" style="margin-top:20px" data-u="${esc(x.url)}">${t('onsite')}</button>`:'')}

/* ---------- rounds at the tables */
let TN=0;const plan=g=>{if(g.t||!g.round&&!(adm&&S.user.admin&&g.deal))return'';const R=g.round,mine=R?.tables.find(x=>x.a.me),k=g.list?.length||g.k,max=Math.max(1,k>>1);
 if(!TN)TN=R?R.tables.length:Math.min(4,max);TN=Math.min(TN,max);const sd=p=>`<span class="ts" style="--c:${p.me?'var(--pink)':C[p.hue]}"><i>${ava(p)}</i><span>${esc(who(p))}</span></span>`;
 return(R?`<h2 style="margin-top:4px">${t('tables',{n:R.n})}</h2>`+(mine?`<div class="ask tm_"><em>${mine.t}</em><div><b>${t('mytable',{n:mine.t})}</b>${esc(t('against',{n:mine.b.name}))}</div></div>`:R.rest.some(x=>x.me)?`<div class="ask ok"><b>${t('yourest')}</b></div>`:'')+
  `<div class="tbs">${R.tables.filter(x=>x!=mine).map(x=>`<div class="tbr"><em>${x.t}</em>${sd(x.a)}${sd(x.b)}</div>`).join('')}</div>`+(R.rest.length?`<p class="mut" style="margin:10px 0 0">${esc(t('rest',{n:R.rest.map(x=>x.me?low(t('you')):x.name.split(' ')[0]).join(', ')}))}</p>`:''):`<h2 style="margin-top:4px">Столы</h2>`)+
 (adm&&S.user.admin&&g.deal?`<div class="stp"><button data-tc="-1" aria-label="Меньше столов" ${TN<2?'disabled':''}>${ic('minus')}</button><b>${TN} ${plu('tbl',TN,'ru')}</b><button data-tc="1" aria-label="Больше столов" ${TN>=max?'disabled':''}>${ic('plus')}</button></div><button class="play dl_" data-a="deal">${R?'Следующий раунд':'Раскидать по столам'}</button>${R?`<button class="mini full" id="ur" data-x="${R.n}">Отменить этот раунд</button>`:''}`:'')};
/* a new round came while the screen was open */
function newRound(old,g){const R=g.round;if(!R||old?.id==g.id&&old.round?.n==R.n)return;const x=R.tables.find(x=>x.a.me);if(!x)return;say(t('mytable',{n:x.t})+'. '+t('against',{n:x.b.name}));tap('success');wv+=1.4}

/* ---------- a player's card, awards, the line of the rating */
let Pl=null;
const DROP='M24 3C29 12 42 24 42 35.5A18 18 0 0 1 6 35.5C6 24 19 12 24 3Z';
const awards=(L,only)=>{const A=only?L.filter(a=>a.v>=a.n):L;return A.length?`<div class="aws">${A.map(a=>{const d=a.v>=a.n,y=53-46*a.v/a.n;return`<div class="aw ${d?'on':''}"><svg viewBox="0 0 48 56" aria-hidden="true"><clipPath id="c_${a.k}"><path d="${DROP}"/></clipPath><path class="b" d="${DROP}"/>${a.v?`<g clip-path="url(#c_${a.k})"><path class="f" d="M0 ${y}q12 ${d?0:-5} 24 0t24 0V60H0Z"/></g>`:''}${d?'<path class="k" d="M16.5 36l5.5 5.5L32.5 30"/>':a.n>1?`<text x="24" y="41">${a.v}/${a.n}</text>`:''}</svg><span>${t('a_'+a.k)}</span></div>`}).join('')}</div>`:''};
function chart(P){if(P.length<2)return'';const v=P.map(p=>p[1]),a=Math.min(...v),b=Math.max(...v),X=i=>10+i*300/(P.length-1),Y=y=>b==a?34:58-(y-a)/(b-a)*46,pt=v.map((y,i)=>[X(i),Y(y)]);
 const d=pt.map((p,i)=>{if(!i)return`M${p[0].toFixed(1)} ${p[1].toFixed(1)}`;const q=pt[i-1],m=(p[0]+q[0])/2;return`C${m.toFixed(1)} ${q[1].toFixed(1)} ${m.toFixed(1)} ${p[1].toFixed(1)} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`}).join(''),e=pt.at(-1);
 return`<svg class="ch_" viewBox="0 0 320 68" aria-hidden="true"><path class="a" d="${d}V68H10Z"/><path class="l" d="${d}"/><circle cx="${e[0]}" cy="${e[1]}" r="7"/></svg>`}
const rate=(c,own)=>!c?own?`<button class="next t" data-v="club" style="margin:10px 0 0"><span class="bt"><b style="font-size:20px">${t('findme')}</b><span class="plus">${ic('trophy')}</span></span></button>`:'':`<div class="rc"><div class="bt"><div><span class="mut">${t('crating')}</span><strong>${c.rating??t('norate')}</strong></div>${c.rank?`<span class="pill">${t('place',{n:c.rank})}</span>`:''}</div>${chart(c.line)}</div>`;
let plN=0;async function openPlayer(ref,e){const n=++plN;Pl=null;goTo('player',e);try{const p=await api('player/'+ref);if(n==plN&&view=='player'){Pl=p;playerView()}}catch(x){oops(x);if(n==plN&&view=='player')goBack()}}
function playerView(){const p=Pl;$('#ph').textContent=p?p.name:'';$('#ph').classList.toggle('long',p?.name.length>11);$('#pp').textContent=p?.since?t('since',{d:f_(p.since,lang=='en'?{month:'long',year:'numeric'}:{day:'numeric',month:'long',year:'numeric'}).replace(/ г\.$/,'')}):'';if(!p){$('#pb').innerHTML='<div class="sk"></div>'.repeat(3);return}
 const V_=p.vs,me={...S.user,me:true},s=(x,w)=>`<span class="ms ${w?'win':''}" style="--c:${x.me?'var(--pink)':C[x.hue]}"><i>${ava(x)}</i><span>${esc(who(x))}</span></span>`;
 $('#pb').innerHTML=(p.me?'':`<h2 style="margin-top:4px">${t('versus')}</h2>`+(V_.won+V_.lost?`<div class="mt big">${s(me,V_.won>V_.lost)}<strong>${V_.won}<b>:</b>${V_.lost}</strong>${s(p,V_.lost>V_.won)}</div>`:`<p class="mut">${t('novs')}</p>`))+
 `<div class="nums" style="margin-top:${p.me?4:16}px"><div><strong>${p.games}</strong>${plu('games',p.games)}</div><div><strong>${p.weeks}</strong>${plu('weeks',p.weeks)}</div><div><strong>${p.won}</strong>${plu('won',p.won)}</div><div><strong>${p.lost}</strong>${plu('lost',p.lost)}</div></div>`+rate(p.club)+
 (p.form.length?`<h2>${t('form')}</h2><div class="fm">${p.form.map(w=>`<i class="${w?'w':''}" aria-label="${plu(w?'won':'lost',1)}">${w?ic('check'):ic('x')}</i>`).join('')}</div>`:'')+(p.awards.some(a=>a.v>=a.n)?`<h2>${t('awards')}</h2>${awards(p.awards,true)}`:'')+(V_.list.length?`<h2>${t('matches')}</h2>`+V_.list.map(m=>mrow(m)).join(''):'')}

/* ---------- Telegram stories, the icon on the home screen, the lean of the phone */
const canStory=()=>self.STORY||TG&&tg.isVersionAtLeast('7.8')&&['ios','android'].includes(tg.platform)&&!!tg.shareToStory;
let homeOk=!!self.STORY;if(TG&&tg.isVersionAtLeast('8.0')&&tg.checkHomeScreenStatus)try{tg.checkHomeScreenStatus(s=>{homeOk=s=='missed'||s=='unknown'});tg.onEvent('homeScreenAdded',()=>{homeOk=false;if(view=='me')render()})}catch{}
let base=null,leaning=false;
function leanOn(){const D=TG&&tg.isVersionAtLeast('8.0')&&['ios','android'].includes(tg.platform)&&tg.DeviceOrientation;if(!D)return;try{if(calm||document.hidden){if(leaning)D.stop();leaning=false;lean=[0,0];base=null}else if(!leaning){leaning=true;D.start({refresh_rate:50},ok=>{leaning=ok!==false})}}catch{leaning=false}}
if(TG)tg.onEvent('deviceOrientationChanged',()=>{const D=tg.DeviceOrientation,b=D.beta,g=D.gamma;if(calm||!isFinite(b+g))return;
 /* measured from the way the phone is usually held; the zero slowly follows the hand */
 if(!base)base=[g,b];const d=[g-base[0],b-base[1]].map(x=>Math.abs(x)>1.6?0:x);base=[base[0]+d[0]*.012,base[1]+d[1]*.012];lean=d.map((x,i)=>lean[i]+(Math.max(-1,Math.min(1,x*1.7))-lean[i])*.3)});

/* ---------- cash desk */
let cash_=null;const rsd=n=>n.toLocaleString('ru-RU').replace(/\s/g,'\u00a0')+'\u00a0RSD';
function cashView(){const k=cash_;$('#kh').textContent=k?k.debts.length?'Долги: '+rsd(k.debts.reduce((a,x)=>a+x.sum,0)):'Все расплатились':'';if(!k){$('#kb').innerHTML='<div class="sk"></div>'.repeat(3);return}
 const mon=m=>cap(f_(zoned(m.m+'-15','12:00'),{month:'long',year:'numeric'},'ru').replace(/ г\.$/,''));
 $('#kb').innerHTML=(k.debts.length?`<h2 style="margin-top:4px">Не заплатили</h2>`+k.debts.map(x=>{const o=openE==x.key;return`<button class="p ${o?'open':''}" style="--c:${C[x.hue]};grid-template-columns:48px minmax(0,1fr) auto" data-kd="${x.key}" aria-expanded="${o}"><i>${ava(x)}</i><div><b>${esc(x.name)}</b><span class="mut">${x.games.length} ${plu('games_',x.games.length,'ru')}</span></div><span class="rt" style="font-size:17px">${rsd(x.sum)}</span></button>${o?`<div class="pa kp"><ul>${x.games.map(g=>`<li><span>${esc(g.title||(g.type=='tournament'?'Турнир':'Практика'))}, ${f_(g.start,{day:'numeric',month:'long'},'ru')}</span><span>${rsd(g.fee)}</span></li>`).join('')}</ul><button class="mini pk full" id="kpay" data-x="${x.key}">Всё оплачено</button></div>`:''}`}).join(''):'')+
 (k.months.length?`<h2${k.debts.length?'':' style="margin-top:4px"'}>По месяцам</h2>`+k.months.map(m=>`<div class="info km"><div><b>${mon(m)}</b><span class="mut">${m.games} ${plu('games_',m.games,'ru')}${m.owe?`, не оплачено ${rsd(m.owe)}`:''}</span></div><span class="rt" style="font-size:18px">${rsd(m.got)}</span></div>`).join(''):empty('Пока нет сыгранных платных игр'))}

/* ---------- match scores */
const canScore=g=>g.can&&g.me?.state=='main'&&(g.list?.length??g.k)>1;
/* one match: both players and the score; the question goes under it */
function mrow(m,edit){const w=m.a.s>m.b.s,side=(p,win)=>`<span ${view=='game'&&!edit?`data-pl="m${m.id}${p==m.a?m.l:m.l=='a'?'b':'a'}"`:''} class="ms ${win&&m.state=='ok'?'win':''}" style="--c:${p.me?'var(--pink)':C[p.hue]}"><i>${ava(p)}</i><span>${esc(who(p))}</span></span>`;
 return`<div class="mt ${m.ask?'q':''} ${edit?'ed':''}" ${edit?`data-ma="${m.id}" role="button" tabindex="0"`:view=='game'?'':`data-g="${m.game}" role="button" tabindex="0"`} id="mt${m.id}">${side(m.a,w)}<strong>${m.a.s}<b>:</b>${m.b.s}</strong>${side(m.b,!w)}${m.state=='ok'&&!edit?view=='game'&&m.a.me&&canStory()?`<div class="mf"><button class="mini full" data-st="${m.id}">${ic('share-3')}${t('story')}</button></div>`:'':
 `<div class="mf ${edit||m.ask||m.mine&&m.state!='dispute'?'':'one'}">${edit?`<span class="mut">${m.state=='ok'?'':t('m_'+m.state)}</span><button class="mini" data-mx="${m.id}" data-x="${m.id}" id="mx">Удалить</button><button class="mini pk" data-ma="${m.id}">Изменить</button>`:m.ask?m.state=='no'?`<button class="mini go full" data-mf="${m.id}">${t('fixscore')}</button>`:`<button class="mini" data-mn="${m.id}">${t('wrong')}</button><button class="mini go" data-my="${m.id}">${t('right')}</button>`:`<span class="mut">${t('m_'+m.state)}</span>${m.mine&&m.state!='dispute'?`<button class="mini" id="mo" data-x="${m.id}">${t('undo')}</button>`:''}`}</div>`}</div>`}
let M={mode:'new',a:3,b:0};
const allMatches=()=>[...(cur?.matches||[]),...S.matches];
/* mode: new, fix (my answer to a wrong score), adm (the organiser's word) */
async function startScore(mode,m,e){if(mode!='new'&&cur?.id!=m.game)await openGame(m.game,e);M=mode=='new'?{mode,a:3,b:0,A:{...cur.list.find(p=>p.me)},B:null}:{mode,id:m.id,flip:m.flip,a:m.a.s,b:m.b.s,A:m.a,B:m.b};
 const L=cur.list.filter(p=>!p.me);if(mode=='new'){const x=cur.round?.tables.find(x=>x.a.me);M.B=L.length==1?L[0]:x&&!cur.matches?.some(m=>m.a.me&&(m.state=='wait'||m.state=='no'))&&L.find(p=>p.id==x.b.id)||null}fresh=1;goTo('score',e)}
async function openMatch(id){try{const m=await api('matches/'+id);await openGame(m.game);if(m.ask)startScore('fix',m);else if(S.user.admin&&m.state=='dispute'){adm=true;startScore('adm',m)}}catch(x){oops(x)}}
function scoreForm(){$('#ss').textContent=`${cur.name}, ${low(dayOf(cur))}`;$('#rvb').hidden=M.mode!='new';
 const sl=$('#rv').scrollLeft;$('#rv').innerHTML=M.mode!='new'?'':cur.list.filter(p=>!p.me).map(p=>`<button class="seat pk_" data-rv="${p.id}" aria-pressed="${M.B?.id==p.id}" style="--c:${C[p.hue]}"><i>${ava(p)}</i><span>${esc(who(p))}</span></button>`).join('');
 $('#rv').scrollLeft=sl;const put=(k,p)=>{const i=$('#i'+k);i.style.setProperty('--c',p?p.me?'var(--pink)':C[p.hue]:'var(--line)');i.innerHTML=p?ava(p):'?';$('#n'+k).textContent=p?who(p):t('rival')};put('a',M.A);put('b',M.B);
 const L=seq(10,1).map(x=>String(+x));col('xa',L,M.a,i=>{M.a=i;duel()},fresh);col('xb',L,M.b,i=>{M.b=i;duel()},fresh);fresh=0;duel()}
/* the drop of the leader grows with every set */
function duel(){if(view!='score')return;const d=Math.max(-4,Math.min(4,M.a-M.b))*.035;B[0].T=[-.42,.26,.36+d,W];B[1].T=[.44,.26,.36-d,P];wv+=.1;
 const b=$('#go');b.className='';b.disabled=!M.B||M.a==M.b;b.textContent=t(!M.B?'rival':M.mode=='adm'?'fixscore':'send')}
async function sendScore(e){busy=true;try{const old=new Set((cur.matches||[]).map(m=>m.id)),g=norm(M.mode=='new'?await api(`games/${cur.id}/score`,'POST',{rival:M.B.id,me:M.a,his:M.b}):M.mode=='fix'?await api(`matches/${M.id}/score`,'POST',{me:M.a,his:M.b}):await api('admin/matches/'+M.id,'POST',{a:M.flip?M.b:M.a,b:M.flip?M.a:M.b}));
 cur=g;S.raw='';const m=g.matches.find(m=>M.id?m.id==M.id:!old.has(m.id))||g.matches[0];tap('success');stack.pop();goTo('game',e,true);if(!calm)rain();$('#mt'+m.id)?.classList.add('pop');say(t(m.state=='ok'?'t_cnt':m.state=='dispute'?'t_disp':'t_sent'));load(true).catch(()=>{})}catch(x){oops(x)}busy=false}
/* yes, no, withdraw: from the game, the first screen or the messages */
async function answer(id,act,e){busy=true;let g;try{const m=allMatches().find(m=>m.id==id)||await api('matches/'+id);g=norm(await api(`matches/${id}/${act}`,'POST'));if(cur?.id==g.id||act=='no')cur=g;const x=g.matches.find(m=>m.id==id);
 if(view=='bot')inbox=await api('inbox');await load();render();tap(act=='yes'?'success':'light');if(act=='yes'){if(!calm)rain();$('#mt'+id)?.classList.add('pop');say(t('t_cnt'))}else if(act=='no'){if(x.state=='dispute')say(t('t_disp'));else{busy=false;return startScore('fix',x||m,e)}}}catch(x){oops(x)}busy=false}

/* ---------- partner request */
const tags=p=>[...(p.days.length>1&&p.days.every(wkend)?[t('weekend')]:p.days.length>2&&!p.days.some(wkend)?[t('weekdays')]:p.days.map(d=>{const s=zoned(d,'12:00');return rel(s)||cap(wd(s))+' '+dnum(s)})),...(p.days.length?[]:[p.when?esc(p.when):t('anyday')]),...[...p.parts].map(x=>t('p'+x)),...(p.loc?[esc(p.loc)]:[])].map(x=>`<span class="tg_">${x}</span>`).join('');
const wkend=d=>[0,6].includes(new Date(d+'T12:00:00Z').getUTCDay()),PARTS=['','m','d','e'];
function seekForm(){const D=dl_().slice(0,14),LL=[{id:0,name:t('anyloc')},...S.locs.filter(l=>l.active)],K=['any','wk','we',...D];Q.D=D;
 col('kd',[t('anyday'),t('weekdays'),t('weekend'),...D.map(d=>{const s=zoned(d,'12:00');return rel(s)||cap(wd(s))+', '+dnum(s)})],Math.max(0,K.indexOf(Q.day)),i=>{Q.day=K[i];wv+=.12},fresh);
 col('kp',[t('anytime'),t('pm'),t('pd'),t('pe')],PARTS.indexOf(Q.part),i=>{Q.part=PARTS[i];wv+=.12},fresh);
 col('kl',LL.map(l=>l.name),Math.max(0,LL.findIndex(l=>l.id==Q.loc)),i=>{Q.loc=LL[i].id;wv+=.12},fresh);fresh=0;
 SL.forEach(x=>x.v=='seek'&&x.sync());$('#kc').hidden=!S.chat;$('#kc').setAttribute('aria-checked',!!Q.chat);const b=$('#go');b.className='';b.disabled=false;b.textContent=t('pubseek')}
async function sendSeek(e){busy=true;try{S.seeks=await api('seeks','POST',{text:$('#kt').value,days:Q.day=='any'?[]:Q.day=='wk'?Q.D.filter(d=>!wkend(d)):Q.day=='we'?Q.D.filter(wkend):[Q.day],parts:Q.part?[Q.part]:[],level:String(Q.level),loc:Q.loc||null,chat:!!(S.chat&&Q.chat)});S.raw='';tap('success');$('#kt').value='';stack=[];goTo('pals',e);$('.post')?.classList.add('new');say(t(S.chat&&Q.chat?'t_seekc':'t_seek'))}catch(x){oops(x)}busy=false}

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
function adminHome(){const g=S.games.filter(g=>g.open||g.on),nav=(n,i,a)=>`<button class="set" data-n="${n}">${ic(i)}<span>${a}</span>${ic('chevron-right')}</button>`;
 $('#ad').innerHTML=`<button class="next" data-n="new" style="margin:4px 0 14px"><span class="bt"><b style="font-size:24px">Создать игру</b><span class="plus">${ic('plus')}</span></span></button>`+nav('staff','user-plus','Админы')+nav('people','users','Игроки')+nav('cash','cash','Касса')+nav('locs','map-pin','Локации')+
 (S.chat?`<h2>Чат клуба</h2><button class="set" id="dg" role="switch" aria-checked="${!!S.digest}" style="border:0">${ic('trophy')}<span>Итоги недели<br><small class="mut" style="font-weight:450">По воскресеньям в 19:00</small></span><liq-sw data-k="dg"></liq-sw></button><button class="mini full" id="dgp">Прислать мне пример</button>`:`<div class="hint">Чтобы игры появлялись в чате клуба, добавьте туда бота${S.bot?' @'+esc(S.bot):''} и напишите <b>/here</b></div>`)+(g.length?`<h2>Ближайшие игры</h2>`+g.map(row).join(''):'')}
function staffList(){const o=S.user.owner,L=staff;$('#sa').hidden=!o;$('#sc').textContent=L?`Всего: ${L.admins.length}`:'';
 $('#sl').innerHTML=!L?'<div class="sk"></div>':L.admins.map(p=>`<div class="p" style="--c:${C[p.hue]};grid-template-columns:48px minmax(0,1fr) auto"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">${p.username?'@'+esc(p.username):'без ника'}</span></div>${p.owner?'<span class="st">владелец</span>':o?`<button class="mini" id="sr" data-x="${p.id}">Снять</button>`:''}</div>`).join('')+L.wait.map(n=>`<div class="p" style="--c:var(--line);grid-template-columns:48px minmax(0,1fr) auto"><i style="color:var(--tx)">${esc(n[0].toUpperCase())}</i><div><b>@${esc(n)}</b><span class="mut">ещё не открыл бота</span></div>${o?`<button class="mini" id="si" data-x="${esc(n)}">Убрать</button>`:''}</div>`).join('')}

/* clips play only while they are on screen */
const eye=new IntersectionObserver(l=>l.forEach(x=>{const v=x.target;x.isIntersecting&&!calm?v.play().catch(()=>{}):v.pause()}),{threshold:.35}),watch=()=>$$('.view.on .cl').forEach(v=>{if(!v.seen){v.seen=1;v.muted=true;eye.observe(v)}});

/* ---------- organiser screens */
const dl_=()=>[...Array(28)].map((_,i)=>key(Date.now()/1000+i*86400));
function blank(){const l=S.locs.find(l=>l.active)||S.locs[0];F={id:0,t:0,title:'',loc:l?.id,day:dl_()[0],h:'19:00',e:'21:00',n:16,p:500,ask:4,offer:20,auto:1,repeat:0};if(zoned(F.day,F.h)<Date.now()/1000+3600)F.day=dl_()[1]}
function form(){$('#nh').textContent=F.id?'Изменить':'Новая игра';
 $('#ty').classList.toggle('b',!!F.t);$$('#ty button').forEach((b,i)=>b.setAttribute('aria-pressed',i==F.t));if($('#ti')!=document.activeElement)$('#ti').value=F.title;
 const LL=S.locs.filter(l=>l.active||l.id==F.loc),D=dl_();if(!D.includes(F.day))D.unshift(F.day);
 col('wd',D.map(d=>{const x=zoned(d,'12:00');return rel(x)||wd(x,'short','ru')+', '+f_(x,{day:'numeric',month:'short'},'ru').replace('.','')}),D.indexOf(F.day),i=>{F.day=D[i]},fresh);
 col('wl',LL.map(l=>l.name),LL.findIndex(l=>l.id==F.loc),i=>{F.loc=LL[i].id},fresh);fresh=0;
 times();
 $('#nr').setAttribute('aria-checked',!!F.auto);
 $('#rp').setAttribute('aria-checked',!!F.repeat);$('#v-new').classList.toggle('tr',!!F.t);SL.forEach(x=>x.v=='new'&&x.sync());const b=$('#go');b.className='';b.disabled=false;b.textContent=F.id?'Сохранить':'Опубликовать'}
/* ---------- time wheels, like the alarm on an iPhone */
let side='h',WH,WM,fresh=1;
const mins=s=>+s.slice(0,2)*60+ +s.slice(3),p2=n=>String(n).padStart(2,'0'),str=m=>{m=(m+1440)%1440;return p2(m/60|0)+':'+p2(m%60)},dur=()=>(mins(F.e)-mins(F.h)+1440)%1440;
const endOf=()=>{const a=zoned(F.day,F.h),b=zoned(F.day,F.e);return b>a?b:zoned(key(zoned(F.day,'12:00')+86400),F.e)};
function times(){$('#tmh').textContent=F.h;$('#tme').textContent=F.e;$$('#tb button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t==side));const d=dur(),h=d/60|0,m=d%60;$('#tmd').textContent=d?[h&&h+' ч',m&&m+' мин'].filter(Boolean).join(' '):'0 мин'}
function turn(part,v){let m=mins(F[side]);m=part=='h'?v*60+m%60:(m/60|0)*60+v;if(side=='h'){const d=dur();F.h=str(m);F.e=str(m+d)}else F.e=str(m);times()}
/* one column of a drum. loop repeats the list (hours, minutes); pick(i) is called while the finger turns it */
function wheel(el,loop,pick){const R=44;let n=0,REP=1,N=0,mid=0,it=[],lit=[],sig='',last=-1,auto=0,want=0,end,q;
 const fill=L=>{const k=L.join('|');if(k==sig)return false;sig=k;n=L.length;REP=loop||1;N=n*REP;mid=n*(REP>>1);el.innerHTML='<div class="ws"></div>'+[...Array(N)].map((_,i)=>`<span>${esc(L[i%n])}</span>`).join('')+'<div class="ws"></div>';it=[...el.querySelectorAll('span')];lit=[];last=-1;return true};
 const paint=()=>{const y=el.scrollTop/R,i=Math.max(0,Math.min(N-1,Math.round(y))),now=[];for(let k=Math.max(0,i-4);k<=Math.min(N-1,i+4);k++){const d=k-y,a=d*21,s=it[k];now.push(s);if(Math.abs(a)>88){s.style.opacity=0;continue}const z=Math.cos(a*Math.PI/180);s.style.transform=`translateY(${(Math.sin(a*Math.PI/180)*120-d*R).toFixed(1)}px) perspective(700px) rotateX(${(-a).toFixed(1)}deg) scale(${(.86+.14*z).toFixed(3)})`;s.style.opacity=(k==i?1:.16+.4*z*z).toFixed(2)}
  for(const s of lit)if(!now.includes(s))s.style.opacity=0;lit=now;
  if(i!=last){const first=last<0;last=i;if(!auto&&!first){tap();pick(i%n)}el.setAttribute('aria-valuetext',it[i]?.textContent||'')}};
 el.addEventListener('scroll',()=>{if(!q)q=requestAnimationFrame(()=>{q=0;paint()});clearTimeout(end);end=setTimeout(()=>{const was=auto;auto=0;const i=Math.max(0,Math.min(N-1,Math.round(el.scrollTop/R))),j=mid+(was?want:i%n);if(loop&&Math.abs(i-mid)>n*2||was&&i%n!=want){auto=1;last=j;el.scrollTop=j*R;setTimeout(()=>auto=0,60)}else if(Math.abs(el.scrollTop-i*R)>.6)el.scrollTop=i*R;paint()},150)},{passive:true});
 for(const e of['touchstart','pointerdown','wheel'])el.addEventListener(e,()=>{auto=0},{passive:true});
 el.addEventListener('keydown',e=>{const k={ArrowDown:1,ArrowUp:-1}[e.key];if(k){e.preventDefault();el.scrollTo({top:(Math.round(el.scrollTop/R)+k)*R,behavior:calm?'auto':'smooth'})}});
 el.addEventListener('click',e=>{const i=it.indexOf(e.target);if(i>=0)el.scrollTo({top:i*R,behavior:calm?'auto':'smooth'})});
 return{fill,to(t,now){t=Math.max(0,Math.min(n-1,t));const i=Math.round(el.scrollTop/R);let j=mid+t;if(loop&&!now){j=i-i%n+t;if(j-i>n/2)j-=n;if(i-j>n/2)j+=n;if(j<n||j>N-n)j=mid+t}want=t;if(j==i&&!now){paint();return}auto=1;if(now){last=j;el.scrollTop=j*R;paint();setTimeout(()=>auto=0,120)}else el.scrollTo({top:j*R,behavior:calm?'auto':'smooth'})}}}
const seq=(n,k)=>[...Array(n)].map((_,i)=>p2(i*k)),WS={};
/* column by element id: made once, refilled when its list changes */
function col(id,labels,at,pick,now){const w=WS[id]||={};w.pick=pick;w.w||=wheel($('#'+id),0,i=>w.pick(i));const f=w.w.fill(labels);w.w.to(at,now||f)}
function spin(now){if(!WH){WH=wheel($('#wh'),15,i=>turn('h',i));WH.fill(seq(24,1));WM=wheel($('#wm'),31,i=>turn('m',i*5));WM.fill(seq(12,5))}const m=mins(F[side]);WH.to(m/60|0,now);WM.to(Math.round(m%60/5)%12,now)}

async function save(e){if(!dur())return say('Конец должен быть позже начала');const b={type:F.t?'tournament':'practice',title:$('#ti').value,loc:+F.loc,start:zoned(F.day,F.h),end:endOf(),seats:F.n,fee:F.p,ask:F.ask,offer:F.offer,auto:!!F.auto,repeat:!!F.repeat};busy=true;
 try{if(F.id){cur=norm(await api('admin/games/'+F.id,'PUT',b));await load();tap('success');goBack(e);say('Сохранено')}else{const{id}=await api('admin/games','POST',b);await load();loc=0;tap('success');goTo('games',e);say('Игра создана');const c=$(`[data-g="${id}"]`);if(c){c.classList.add('new');setTimeout(()=>c.scrollIntoView({block:'center',behavior:calm?'auto':'smooth'}),500)}}}catch(x){oops(x)}busy=false}
function box(){$('#bl').innerHTML=!inbox?'<div class="sk"></div><div class="sk"></div>':inbox.map(m=>`<div class="msg"><div class="bt"><b>${m.admin?t('toadm'):'TTCB'}</b><span class="mut">${rel(m.created)==t('today')?hm(m.created):when(m.created)}</span></div><p>${esc(m.text)}</p>${m.duel?`<div class="dl"><span>${esc(m.duel[0].split(' ')[0])}</span><i>${m.duel[2]}</i><i>${m.duel[3]}</i><span>${esc(m.duel[1].split(' ')[0])}</span></div>`:''}${m.mid?`<div class="ab">${m.ask=='wait'?`<button class="mini" data-mn="${m.mid}">${t('wrong')}</button><button class="mini pk" data-my="${m.mid}">${t('right')}</button>`:`<button class="mini pk" style="grid-column:1/-1" data-mf="${m.mid}">${t('fixscore')}</button>`}</div>`:''}${m.live?`<div class="ab"><button class="mini" id="bn0" data-x="${m.live}" data-no>${t('no')}</button><button class="mini pk" data-yes="${m.live}">${t('yes')}</button></div>`:''}</div>`).join('')||empty(t('nomsg'))}
async function openBox(e){inbox=null;S.unread=0;S.raw='';goTo('bot',e);try{inbox=await api('inbox');render()}catch(x){oops(x)}}
function ppl(){const q=$('#pq').value.toLowerCase();$('#pc').textContent=people?`Всего: ${people.length}`:'';$('#ppl').innerHTML=!people?'<div class="sk"></div>':people.filter(p=>(p.name+' '+p.username).toLowerCase().includes(q)).map(p=>{const o=openE==p.id;return`<button class="p ${o?'open':''}" style="--c:${C[p.hue]};grid-template-columns:48px minmax(0,1fr) auto" data-pe="${p.id}"><i>${ava(p)}</i><div><b>${esc(p.name)}</b><span class="mut">Игр: ${p.games}${p.miss?`, неявок: ${p.miss}`:''}${p.dm?'':'<br>бот не открыт'}${o&&p.club?`<br>В рейтинге: ${esc(p.club)}`:''}</span></div><span class="st">${p.admin?'админ':''}</span></button>${o?`<div class="pa" style="padding-left:60px">${p.username?`<button class="mini" data-w="${esc(p.username)}">Написать</button>`:''}${S.user.owner&&p.id!=S.user.id?`<button class="mini" id="ro" data-x="${p.id}">${p.admin?'Снять админа':'Сделать админом'}</button>`:''}${p.club?`<button class="mini full" id="uc" data-x="${p.id}">Отвязать рейтинг</button>`:''}</div>`:''}`}).join('')||empty('Никого не нашли')}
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
async function refresh(){try{if(view=='game'&&cur){const g=norm(await api('games/'+cur.id));if(view=='game'&&cur.id==g.id&&!busy&&JSON.stringify(g)!=JSON.stringify(cur)){const k=cur.k,o_=cur;cur=full(g);cur.list=g.list;cur.res=g.res;render();newRound(o_,g);if(k!=g.k)scene('game')}}else await load(true)}catch(x){if(x?.error=='auth')stub()}}
function stub(){if($('.stub'))return;const b=S?.bot||document.body.dataset.bot;const d=document.createElement('div');d.className='stub';d.innerHTML=`<img alt="" src="/s/logo.png?v=${V}"><p>${t('outside')}</p>${b?`<a class="mini pk wa" href="https://t.me/${esc(b)}">${t('openbot')}</a>`:''}`;app.append(d)}

/* ---------- only deliberate touches open things: not the tap that stops a scroll, not a slip near the menu */
let moved=0,down=null,tapAt=0,tapXY=[0,0];
app.addEventListener('scroll',e=>{if(!e.target.closest?.('.wc'))moved=performance.now()},{capture:true,passive:true});
app.addEventListener('touchstart',e=>{const p=e.touches[0],n=performance.now();down={x:p.clientX,y:p.clientY,t:n,far:e.touches.length>1,rolling:n-moved<130};
 /* the second tap in the same place would call the text magnifier */
 if(n-tapAt<350&&Math.hypot(p.clientX-tapXY[0],p.clientY-tapXY[1])<24&&!e.target.closest('input,textarea,.wc,[role=switch]')){e.preventDefault();down.again=e.target}},{passive:false,capture:true});
app.addEventListener('touchmove',e=>{const p=e.touches[0];if(down&&Math.hypot(p.clientX-down.x,p.clientY-down.y)>9)down.far=1},{passive:true,capture:true});
app.addEventListener('touchend',()=>{if(!down)return;const n=performance.now();down.end=n;if(!down.far){tapAt=n;tapXY=[down.x,down.y];if(down.again)down.again.closest('button,a')?.click()}},{passive:true,capture:true});
app.addEventListener('click',e=>{const card=e.target.closest('.nc,.row,.next,.art,.mt,[role=switch],[data-pl]'),d=down;if(!card||!d||performance.now()-(d.end||0)>700||e.detail===0)return;
 const news=card.matches('.nc'),held=d.end-d.t,bar=$('#tabs').getBoundingClientRect();
 if(d.far||d.rolling||moved>d.t-(news?250:0)||held>650||(news&&held<35)||(!$('#tabs').classList.contains('off')&&d.y>bar.top-28)){e.stopPropagation();e.preventDefault()}},true);
app.addEventListener('contextmenu',e=>{if(!e.target.closest('input,textarea'))e.preventDefault()});

/* ---------- events */
app.addEventListener('click',async e=>{const c=s=>e.target.closest(s);let x;if(busy||!S)return;
 if(x=c('#tabs button,button[data-v]')){if(x.dataset.v!=view){tap();goTo(x.dataset.v,e);if(x.dataset.v=='club')loadClub()}}
 else if(x=c('#cs button')){if(ctab!=x.dataset.c){ctab=x.dataset.c;tap('light');wv+=.8;$('#v-club').scrollTop=0;clubView()}}
 else if(x=c('[data-cp]')){openC=openC==x.dataset.cp?'':x.dataset.cp;tap();clubView()}
 else if(x=c('[data-t]:not(#tb button)')){tap('light');openTour(x.dataset.t,e)}
 else if(x=c('[data-my]'))answer(+x.dataset.my,'yes',e);
 else if(x=c('[data-mn]'))answer(+x.dataset.mn,'no',e);
 else if(x=c('[data-mf]')){tap('light');openMatch(+x.dataset.mf)}
 else if(x=c('#mo')){if(arm(x))answer(+x.dataset.x,'off',e)}
 else if(x=c('#mx')){if(arm(x,'Точно?')){busy=true;try{cur=norm(await api('admin/matches/'+x.dataset.x,'DELETE'));render();load(true).catch(()=>{})}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-ma]')){const m=cur.matches.find(m=>m.id==x.dataset.ma);tap('light');startScore('adm',m,e)}
 else if(x=c('[data-rv]')){M.B=cur.list.find(p=>p.id==x.dataset.rv);tap('light');scoreForm()}
 else if(x=c('[data-pl]')){tap('light');openPlayer(x.dataset.pl,e)}
 else if(x=c('[data-st]')){tap('light');try{const{url}=await api('story/'+x.dataset.st);if(TG)tg.shareToStory(location.origin+url);else go2(url)}catch(y){oops(y)}}
 else if(x=c('[data-tc]')){TN=Math.max(1,TN+ +x.dataset.tc);tap();render()}
 else if(x=c('#ur')){if(arm(x,'Точно отменить?')){busy=true;try{cur=norm(await api(`admin/games/${cur.id}/round`,'DELETE'));render()}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-me_]')){busy=true;try{const id=x.dataset.me_,{club}=await api('me/club','POST',{pid:id});S.user.club=club;S.raw='';tap('success');if(id&&!calm)rain();clubView();if(id)say(t('t_me'))}catch(y){oops(y)}busy=false}
 else if(c('#hs')){tap('light');try{tg.addToHomeScreen()}catch{}}
 else if(x=c('[data-kd]')){const i=+x.dataset.kd;openE=openE==i?null:i;tap();cashView()}
 else if(x=c('#kpay')){if(arm(x,'Точно?')){busy=true;try{cash_=await api('admin/cash/'+x.dataset.x,'POST');openE=null;tap('success');cashView();say('Отмечено')}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-g]')){tap('light');openGame(+x.dataset.g,e)}
 else if(c('.back'))goBack(e);
 else if(c('#bb'))openBox(e);
 else if(c('#toast'))$('#toast').classList.remove('on');
 else if(x=c('[data-n]')){tap('light');const v=x.dataset.n;openE=editL=null;if(v=='new'){blank();fresh=1}if(v=='seek'){Q={day:'any',part:'',loc:0,level:2,chat:1};fresh=1}if(v=='news')openN.clear();if(v=='staff'){staff=null;api('admin/staff').then(x=>{staff=x;render()}).catch(oops)}if(v=='cash'){cash_=null;api('admin/cash').then(k=>{cash_=k;if(view=='cash')cashView()}).catch(oops)}if(v=='people'){people=null;api('admin/people').then(p=>{people=p;render()}).catch(oops)}goTo(v,e);if(v=='new'){side='h';spin(1)}}
 else if(x=c('#no')){if(arm(x))leave()}
 else if(x=c('#go')){if(view=='new')save(e);else if(view=='seek')sendSeek(e);else if(view=='score')sendScore(e);else if(!cur?.open){if(canScore(cur)&&cur.list){tap('light');startScore('new',null,e)}}else if(!cur.me)join();else if(cur.me.state=='main'&&cur.me.confirm=='wait')confirm_(cur.id);else if(arm(x))leave()}
 else if(c('#adm')){adm=!adm;openE=repl=null;tap();x=c('#adm');x.setAttribute('aria-checked',adm);render()}
 else if(x=c('[data-e]')){const i=+x.dataset.e;openE=openE==i?null:i;tap();render()}
 else if(x=c('[data-d]')){const i=+x.dataset.id;if(x.dataset.d=='repl'){repl=repl==i?null:i;render();if(repl){say(cur.res.length?'Теперь выберите человека из резерва':'В резерве пока никого');show($('[data-r]'),.45)}}else{if(x.matches('[role=switch]')){x.setAttribute('aria-checked',x.getAttribute('aria-checked')!='true');tap()}entry(i,{do:x.dataset.d})}}
 else if(x=c('[data-put]')){if(repl||free(cur))entry(+x.dataset.put,{do:'promote',instead:repl});else say(t('e_full'))}
 else if(x=c('#rm')){if(arm(x,'Точно убрать?'))entry(+x.dataset.x,{do:'remove'})}
 else if(x=c('#cg')){if(arm(x,'Точно отменить? Все получат сообщение')){busy=true;try{await api('admin/games/'+cur.id,'DELETE');await load();goBack(e);say('Игра отменена, игроки получили сообщение')}catch(y){oops(y)}busy=false}}
 else if(x=c('[data-a]')){const a=x.dataset.a,g=cur;tap('light');
  if(a=='deal'){busy=true;try{cur=norm(await api(`admin/games/${g.id}/round`,'POST',{tables:TN}));tap('success');render();if(!calm)rain();say('Раунд '+cur.round.n+': столы на экране у всех')}catch(y){oops(y)}busy=false}
  if(a=='inv')go2(`https://t.me/share/url?url=${encodeURIComponent(link(g))}&text=${encodeURIComponent(t('invtext',{g:line(g)}))}`);
  if(a=='cal'){const z=s=>new Date(s*1000).toISOString().replace(/[-:]|\.\d+/g,'');go2(`https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent('TTCB: '+g.name)}&dates=${z(g.start)}/${z(g.end)}&location=${encodeURIComponent(g.loc.name+', '+g.loc.addr+', Beograd')}`)}
  if(a=='edit'){F={id:g.id,t:g.t,title:g.title,loc:g.loc.id,day:key(g.start),h:hm(g.start),e:hm(g.end),n:g.n,p:g.p,ask:g.ask,offer:g.offer,auto:g.auto,repeat:g.repeat};side='h';fresh=1;goTo('new',e);spin(1)}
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
 else if(x=c('[data-sw]')){const k=x.dataset.sw,on=k=='anim'?calm:!S.user[k];S.user[k]=on;if(k=='anim'){animAt=performance.now();setCalm(!on);leanOn()}x.setAttribute('aria-checked',on);if(k=='n_remind')$('#rb').classList.toggle('shut',!on);tap();api('me','POST',{[k]:on}).catch(oops)}
 else if(c('#kc')){Q.chat=+!Q.chat;tap();c('#kc').setAttribute('aria-checked',!!Q.chat)}
 else if(x=c('#dg')){S.digest=!S.digest;tap();x.setAttribute('aria-checked',S.digest);api('admin/digest','POST',{on:S.digest}).catch(oops)}
 else if(c('#dgp')){busy=true;try{await api('admin/digest/preview','POST');tap('success');say('Отправил вам в чат с ботом')}catch(y){oops(y)}busy=false}
 else if(c('#nr')){F.auto=+!F.auto;tap('light');form()}
 else if(c('#rp')){F.repeat=+!F.repeat;tap();form()}
 else if(x=c('#tb button')){if(side!=x.dataset.t){side=x.dataset.t;tap('light');times();spin()}}
 else if(x=c('#ty button')){F.t=$$('#ty button').indexOf(x);if(!F.id){F.n=F.t?20:16;F.p=F.t?1000:500;F.h=F.t?'12:00':'19:00';F.e=F.t?'16:00':'21:00';side='h';spin()}tap('light');form();wv+=.6}
 else if(x=c('button.chip')){const p=x.parentNode.id,k=x.dataset.k;tap();
  if(p=='locs'){loc=+k;render();ev+=120;ex=.5}
}
 else if(x=c('[data-pe]')){const i=+x.dataset.pe;openE=openE==i?null:i;ppl()}
 else if(x=c('#sr')){if(arm(x,'Точно снять?')){try{await api(`admin/people/${x.dataset.x}/admin`,'POST');staff=await api('admin/staff');render();say('Больше не админ')}catch(y){oops(y)}}}
 else if(x=c('#si')){if(arm(x,'Точно?')){try{staff=await api('admin/staff/'+x.dataset.x,'DELETE');render()}catch(y){oops(y)}}}
 else if(x=c('#ro')){if(arm(x,'Точно?')){try{people=await api(`admin/people/${x.dataset.x}/admin`,'POST');ppl()}catch(y){oops(y)}}}
 else if(x=c('#uc')){if(arm(x,'Точно отвязать?')){try{people=await api(`admin/people/${x.dataset.x}/club`,'DELETE');ppl()}catch(y){oops(y)}}}
 else if(x=c('[data-le]')){editL=+x.dataset.le;locs()}
 else if(x=c('[data-ls]')){const l=S.locs.find(l=>l.id==x.dataset.ls);tap();x.setAttribute('aria-checked',!l.active);try{await api('admin/locs/'+l.id,'PUT',{name:l.name,addr:l.addr,map:l.map,active:!l.active});await load()}catch(y){oops(y)}}});
app.addEventListener('submit',async e=>{e.preventDefault();if(busy)return;busy=true;const f=e.target;document.activeElement?.blur();try{
 if(f.id=='sa'){const n=staff?.admins.length;staff=await api('admin/staff','POST',{username:$('#sn').value});f.reset();tap('success');render();say(staff.admins.length>n?'Админ добавлен':'Записал. Станет админом, когда откроет бота')}
 if(f.id=='gf'){cur=full(await api(`admin/games/${cur.id}/guest`,'POST',{name:$('#gn').value}));render();scene('game')}
 if(f.dataset.lf!=null){const d=Object.fromEntries(new FormData(f)),id=+f.dataset.lf,l=S.locs.find(l=>l.id==id);await api('admin/locs'+(id?'/'+id:''),id?'PUT':'POST',{...d,active:l?!!l.active:true});editL=null;await load();say('Сохранено')}}catch(x){oops(x)}busy=false});
app.addEventListener('input',e=>{if(e.target.id=='pq'){ppl();keys(true)}if(e.target.id=='cq'){clubView();keys(true)}if(e.target.id=='ti')F.title=e.target.value});
/* fresh data while the screen is open; a new release reloads the page by itself */
const typing=()=>SL.some(x=>x.held())||document.activeElement?.matches?.('input,textarea')||armed;
setInterval(()=>{if(!document.hidden&&view=='club')loadClub();if(!document.hidden&&S&&!busy&&!typing()&&!['new','locs','seek','news','staff','score','club','tour','player','cash'].includes(view))refresh()},8000);
document.addEventListener('visibilitychange',async()=>{leanOn();if(document.hidden||!S)return;try{if((await api('version')).v!=V&&!['new','seek','score'].includes(view)&&!typing())return location.reload()}catch{}if(!busy&&!typing()&&!['new','seek','news','locs','score','player','cash','club','tour'].includes(view))refresh()});

/* the sheet scrolled under the phone's status bar: keep clock and Telegram buttons readable */
const cap_=()=>{const v=$('#v-'+view);fade(v);$('#cap').classList.toggle('on',v.scrollTop>v.querySelector('.head').offsetHeight-70)};app.addEventListener('scroll',cap_,true);

/* ---------- the keyboard: the field being written in always stays in sight.
   Some phones shrink the page, others lay the keyboard over it, so the height is pinned and the hidden part is measured */
const fld=e=>!!e?.matches?.('input,textarea')&&app.contains(e),seekF='#pq,#cq';let kbT=0,kbOff=0;
function keys(now){const el=document.activeElement;if(!fld(el))return;if(scrollY)scrollTo(0,0);
 const vv=self.visualViewport,A=app.getBoundingClientRect(),bot=vv?vv.offsetTop+vv.height:innerHeight,hid=Math.max(0,Math.round(A.bottom-bot)),on=hid>80;
 app.style.setProperty('--kb',(on?hid:0)+'px');app.classList.toggle('kb',on);if(!on)return;
 const v=el.closest('.view'),top=A.top+SAFE()+56,room=bot-top,f=el.closest('form'),q=(f&&f.offsetHeight<room-24?f:el).getBoundingClientRect(),
  want=el.matches(seekF)?top+8:top+Math.max(12,(room-q.height)/2),d=q.top-want;   /* a search goes to the top so that the results fit under it, other fields to the middle */
 if(Math.abs(d)>4)v.scrollTo({top:v.scrollTop+d,behavior:now||calm?'auto':'smooth'})}
const keysSoon=()=>{clearTimeout(kbT);kbT=setTimeout(keys,70)};
app.addEventListener('focusin',e=>{if(!fld(e.target))return;clearTimeout(kbOff);if(!app.style.height)app.style.height=app.offsetHeight+'px';keysSoon();setTimeout(keys,420)});
app.addEventListener('focusout',()=>{clearTimeout(kbOff);kbOff=setTimeout(()=>{if(fld(document.activeElement))return;app.style.height='';app.style.setProperty('--kb','0px');app.classList.remove('kb');if(scrollY)scrollTo(0,0)},180)});
self.visualViewport?.addEventListener('resize',keysSoon);addEventListener('resize',keysSoon);if(TG)tg.onEvent('viewportChanged',keysSoon);
app.addEventListener('keydown',e=>{if(e.key=='Enter'&&e.target.matches('input')&&!e.target.closest('form'))e.target.blur()});
/* a tap outside the field, or a swipe through the results, puts the keyboard away */
app.addEventListener('touchend',e=>{const a=document.activeElement;if(fld(a)&&down&&!down.far&&!e.target.closest('input,textarea,button,a,label'))a.blur()},{passive:true});
app.addEventListener('touchmove',e=>{const a=document.activeElement;if(fld(a)&&a.matches(seekF)&&down&&Math.abs(e.touches[0].clientY-down.y)>28)a.blur()},{passive:true});

/* ---------- start */
F={n:16,p:500,ask:4,offer:20};Q={day:'any',part:'',loc:0,level:2,chat:1};
SL.push(slider('n','n',2,40,1,[2,8,16,24,32,40],n=>n+' '+plu('spots',n,'ru')),slider('p','p',0,3000,100,[0,500,1000,2000,3000],n=>n?n+' RSD':'Бесплатно'),
 slider('a','ask',2,8,1,[2,4,6,8],n=>`за ${n} ${plu('hours',n,'ru')}`),slider('o','offer',5,60,5,[5,20,40,60],n=>n+' мин'),
 slider('r','h',1,6,1,[1,2,3,4,5,6],n=>t('before',{n:n+' '+plu('hours',n)}),{v:'me',obj:()=>R_,done:h=>{S.user.remind_h=h;api('me','POST',{remind_h:h}).catch(oops)}}),
 slider('l','level',1,3,1,[1,2,3],n=>t('l'+n),{v:'seek',obj:()=>Q,txt:()=>'',lab:n=>['l1','l2','l3'].map(k=>t(k))[n-1]}));
if(TG){document.body.classList.add('tg');tg.ready();tg.expand();const theme=()=>{document.documentElement.dataset.theme=tg.colorScheme};theme();tg.onEvent('themeChanged',theme);tg.BackButton.onClick(()=>goBack());
 const v=n=>tg.isVersionAtLeast(n);if(v('7.7'))tg.disableVerticalSwipes();if(v('6.1')){tg.setHeaderColor('#171717');tg.setBackgroundColor('#171717')}
 if(v('8.0')&&['ios','android'].includes(tg.platform))try{tg.requestFullscreen()}catch{}}
const lc=(tg?.initDataUnsafe?.user?.language_code||navigator.language||'ru').slice(0,2);lang=['ru','uk','be','kk'].includes(lc)?'ru':['sr','hr','bs'].includes(lc)?'sr':'en';words();
ta=tb=tt=$('#tabs').clientWidth/TABS.length/2;size();cv.style.background='#171717';$('#list').innerHTML='<div class="sk"></div>'.repeat(4);
$('#v-games').classList.add('on');scene('games');gp=1;
motion();leanOn();
const first=async n=>{try{await load();goTo('games');const q=new URLSearchParams(location.search).get('g')||(tg?.initDataUnsafe?.start_param||'').replace('g',''),n_=+q.replace(/^[ms]/,'');if(n_)if(q[0]=='m')openMatch(n_);else{await openGame(n_);if(q[0]=='s'&&canScore(cur)&&cur.list)startScore('new')}}catch(x){if(x?.error=='auth')return stub();if(n<6)setTimeout(()=>first(n+1),1500*(n+1));else oops(x)}};first(0);
}
