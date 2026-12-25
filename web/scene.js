/* Liquid scene, rippling sheet edge, tab drop, drop sliders and the flying drop.
   Plain script: shares globals with app.js (view, cur, F, go). */
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
/* calm: no motion at all. The player's own choice from the profile comes first, then the setting of the phone */
const pref=()=>{try{return localStorage.getItem('anim')}catch{return null}},osCalm=matchMedia('(prefers-reduced-motion:reduce)').matches;
let calm=pref()==null?osCalm:pref()=='0';document.documentElement.classList.toggle('calm',calm);
let view='games',cur=null,F={},SL=[];
const free=g=>Math.max(0,g.n-g.k);
/* ---------- liquid scene ---------- */
let cv=$('#gl'),gl=null;
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255),P=hex('#F64A96'),W=hex('#F1ECEF'),K=hex('#1d1c1e'),I=hex('#5663C4'),O=hex('#FF9A4D');
// each ball: x,y,radius,colour ; view height is 2 units
const S={
 games:{g:'#171717',b:[[.30,.22,.56,P],[-.42,.52,.17,W],[.10,-.06,.15,P],[-.62,.12,.10,P],[.78,-.28,.12,P]]},
 pals:{g:'#3D4899',b:[[-.40,.22,.36,W],[.44,.26,.40,P],[.05,.60,.10,P],[-.02,-.10,.09,W],[.80,-.28,.10,P]]},
 mine:{g:'#F64A96',b:[[.34,.28,.50,W],[-.40,.44,.19,K],[-.08,.02,.12,W],[-.60,.10,.08,W],[.84,-.30,.10,K]]},
 me:{g:'#F2703A',b:[[.36,.26,.52,W],[-.30,.46,.18,P],[-.10,.02,.12,W],[-.60,.16,.08,K],[.84,-.26,.11,P]]},
 seek:{g:'#3D4899',b:[[-.30,.34,.24,W],[.42,.28,.44,P],[.02,.04,.12,P],[-.62,.10,.09,W],[.84,-.24,.09,W]]},
 news:{g:'#F64A96',b:[[.44,.30,.40,W],[-.16,.44,.22,W],[-.52,.20,.12,K],[.02,.02,.10,W],[.84,-.22,.10,K]]},
 bot:{g:'#3D4899',b:[[.34,.26,.44,P],[-.30,.50,.18,W],[-.06,.12,.12,W],[.82,-.22,.12,P],[-.58,.20,.08,P]]},
 score:{g:'#3D4899',b:[[-.42,.26,.36,W],[.44,.26,.36,P],[.02,.06,.09,W],[-.84,-.16,.08,P],[.84,-.30,.10,W]]},
 player:{g:'#3D4899',b:[[-.34,.28,.38,P],[.40,.30,.34,W],[.04,.06,.10,W],[-.86,-.10,.08,W],[.88,-.22,.10,P]]},
 cash:{g:'#3D4899',b:[[.30,.28,.40,W],[-.34,.40,.24,O],[-.04,.06,.12,P],[-.76,.02,.08,W],[.84,-.24,.10,O]]},
 club:{g:'#171717',b:[[.06,.26,.44,P],[-.60,.10,.25,W],[.70,.04,.21,O],[-.20,.68,.08,W],[.46,.66,.07,P]]},
 tour:{g:'#3D4899',b:[[.34,.28,.42,P],[-.26,.46,.20,W],[-.02,.02,.11,O],[-.70,.14,.08,W],[.84,-.26,.10,W]]},
 new:{g:'#171717',b:[[.40,.30,.42,W],[-.10,.40,.17,P],[.10,.02,.12,P],[.80,-.10,.12,P],[-.42,.24,.08,W]]}};
const B=S.games.b.map(b=>({x:b[0],y:b[1]+1.4,r:b[2],vx:0,vy:0,c:[...b[3]],T:b,ph:Math.random()*6}));
const drop={x:0,y:9,r:0,vy:0,c:[...P],on:0};
let g0=hex('#171717'),g1=g0,gp=1,gc=[0,0],wob=.02,wv=0,ptr=null;
const VS='attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}',FS=`precision highp float;uniform vec2 R;uniform float hh;uniform float t,gp,wob;uniform vec3 g0,g1;uniform vec2 gc;uniform vec4 b[6];uniform vec3 c[6];
float sm(float a,float d,float k){float h=max(k-abs(a-d),0.)/k;return min(a,d)-h*h*h*k/6.;}
float f(vec3 p){float d=9.;for(int i=0;i<6;i++)d=sm(d,length(p-vec3(b[i].xy,b[i].z))-b[i].w,.34);
 return d+wob*(sin(p.x*5.+t*1.7)*sin(p.y*4.3-t*1.3)+.6*sin(p.y*7.+p.z*5.+t*2.1));}
vec3 col(vec3 p){vec3 s=vec3(0);float w=0.;for(int i=0;i<6;i++){float e=exp(-11.*(length(p-vec3(b[i].xy,b[i].z))-b[i].w));e=min(e,1e4);s+=c[i]*e;w+=e;}return s/w;}
float box(vec2 q,vec2 h,float s){vec2 d=abs(q)-h;return smoothstep(s,-s,max(d.x,d.y));}
/* the canvas covers the whole screen; the balls live in the top part, hh pixels high */
float sw(float x,float k){return .055*sin(x*2.6+t*2.3+k)+.030*sin(x*5.1-t*3.1+k*2.)+.016*sin(x*9.+t*4.3+k*3.);}
void main(){vec2 u=vec2(2.*gl_FragCoord.x-R.x,2.*gl_FragCoord.y-2.*R.y+hh)/hh;
 vec3 g=g1;float up=1.+.10*max(u.y,-1.4);
 if(gp<1.){ /* a new colour comes in as rising water: two sheer layers ahead of the body, a lit crest behind them */
  float lo=1.-2.*R.y/hh,e=gp*gp*(3.-2.*gp),bump=.34*(1.-gp)*exp(-3.5*(u.x-gc.x)*(u.x-gc.x)),y=u.y-mix(lo-.35,1.75,e)-bump;
  float a=y-sw(u.x,0.),b1=y-.20-sw(u.x,2.1)*1.3,c1=y-.42-sw(u.x,4.4)*1.6;
  g=mix(g0,g1,.22*smoothstep(.02,-.02,c1));g=mix(g,g1,.42*smoothstep(.015,-.015,b1));
  g+=.10*smoothstep(.03,0.,abs(b1))+.05*smoothstep(.03,0.,abs(c1));
  vec3 w=g1*(1.+.22*exp(5.*min(a,0.)))+.26*exp(-pow((a+.035)*38.,2.));
  w+=.035*sin(u.x*7.+t*2.)*sin((u.y-e)*13.+t*3.)*exp(1.6*min(a,0.));
  g=mix(g,w,smoothstep(.010,-.010,a));}
 float lum=dot(g,vec3(.3,.6,.1));vec3 o=g*up;
 if(u.y<-1.25){gl_FragColor=vec4(o,1);return;}
 // contact shade on the ground
 float sh=f(vec3(u+vec2(-.07,.13),.35));o*=1.-.34*smoothstep(.30,-.10,sh)*(lum>.1?1.:.6);
 float near=9.;for(int i=0;i<6;i++)near=min(near,length(u-b[i].xy)-b[i].w);
 if(near<.24){vec3 p=vec3(u,-.85);float d=1.,mn=1.,mz=0.,hit=0.,w=3.2/hh;
  for(int i=0;i<52;i++){d=f(p);if(d<mn){mn=d;mz=p.z;}if(d<min(.0015,w*.2)){hit=1.;break;}p.z+=d*.9;if(p.z>.8)break;}
  /* the point nearest to the ray is lit like the surface itself and fades over a pixel and a half: a smooth edge at any size */
  if(hit>.5||mn<w){if(hit<.5)p.z=mz;
   vec2 e=vec2(.004,0);vec3 n=normalize(vec3(f(p+e.xyy)-f(p-e.xyy),f(p+e.yxy)-f(p-e.yxy),f(p+e.yyx)-f(p-e.yyx)));
   vec3 a=col(p),l=normalize(vec3(-.45,.75,-.65)),v=vec3(0,0,-1);
   float df=dot(n,l),wr=clamp(df*.5+.5,0.,1.);vec3 dark=a*a*.46+g*.13;
   vec3 k=mix(dark,a*1.06,smoothstep(.16,1.,wr));
   float fr=pow(1.-clamp(dot(n,v),0.,1.),3.);k=mix(k,mix(a,vec3(1.),.45),fr*.34*smoothstep(-.5,.7,n.y+.3));
   k+=a*.16*pow(clamp(dot(n,normalize(vec3(.6,-.7,-.3))),0.,1.),2.);
   vec3 r=reflect(vec3(0,0,1),n);
   k+=.62*box(vec2(r.x+.52,r.y-.62)*mat2(.94,-.34,.34,.94),vec2(.17,.09),.06);
   k+=.9*pow(max(dot(r,normalize(vec3(-.35,.62,-.7))),0.),220.);
   o=mix(k,o,hit>.5?0.:smoothstep(0.,w,mn));}}
 gl_FragColor=vec4(o,1);}`;
let U={},ok=false,lostAt=0;
/* The phone may take the GPU away from a page in the background. The canvas stays hidden (screen colour shows) until it can draw again. */
function init(){U={};ok=false;gl=cv.getContext('webgl',{antialias:false,alpha:false});if(!gl||gl.isContextLost()){gone();return}
 const mk=(t,s)=>{const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS)&&!gl.isContextLost())console.error(gl.getShaderInfoLog(x));return x},p=gl.createProgram();
 gl.attachShader(p,mk(gl.VERTEX_SHADER,VS));gl.attachShader(p,mk(gl.FRAGMENT_SHADER,FS));gl.bindAttribLocation(p,0,'a');gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)){gone();return}
 gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);for(const n of['R','hh','t','gp','wob','g0','g1','gc','b','c'])U[n]=gl.getUniformLocation(p,n);
 ok=true;lostAt=0;cv.style.visibility=''}
function gone(){ok=false;lostAt=performance.now();cv.style.visibility='hidden'}
function listen(){cv.addEventListener('webglcontextlost',e=>{if(e.target!=cv)return;e.preventDefault();gone()});cv.addEventListener('webglcontextrestored',e=>{if(e.target==cv){init();size();moving=performance.now()}})}
/* the phone did not give it back by itself: start over on a new canvas */
function revive(){const n=cv.cloneNode(false);n.removeAttribute('style');n.style.background=cv.style.background;ro.unobserve(cv);cv.replaceWith(n);cv=n;listen();init();size();ro.observe(cv);moving=performance.now()}
listen();init();
const Q0=Math.min(devicePixelRatio||1,2.5);let q=Q0,zoom=1;
let HH=400,moving=0;
const size=()=>{HH=($('.head')?.offsetHeight||360)+34;cv.width=cv.clientWidth*q|0;cv.height=cv.clientHeight*q|0;if(ok)gl.viewport(0,0,cv.width,cv.height);moving=performance.now()};
const ro=new ResizeObserver(()=>{size();edge();if(calm)draw(0)});ro.observe(cv);
function ground(h,at){moving=performance.now();g0=gp>=1?g1:g1;g1=hex(h);gp=calm?1:0;gc=at||[0,-1];$('#app').style.setProperty('--gt',`rgb(${g1.map(c=>Math.min(255,Math.round(c*280.5)))})`);}
function scene(name,at){let s=S[name];if(name=='game'){const g=cur,k=(g.n-free(g))/g.n,r=.24+.36*k,tr=g.t;s={g:tr?'#3D4899':'#F64A96',b:[[.36,.24,r,tr?P:W],[-.34,.50,.13,tr?W:K],[-.10,.06,.10,tr?P:W],[.80,-.26,.09,tr?W:W],[-.62,.16,.07,tr?P:W]]}}
 s.b.forEach((b,i)=>{B[i].T=b;if(calm){B[i].x=b[0];B[i].y=b[1];B[i].r=b[2];B[i].c=[...b[3]]}else{B[i].vx+=(Math.random()-.5)*2.4;B[i].vy+=(Math.random()-.2)*2.2}});if(at)ground(s.g,at);wv+=.5;SL.forEach(x=>x.v==name&&x.sync());if(calm)draw(0)}

/* ---------- sheet edge that ripples ---------- */
let ea=0,ev=0,ex=.5;
function edge(){const v=$('#v-'+view),p=v&&v.querySelector('.edge path');if(!p)return;const w=p.ownerSVGElement.clientWidth,b=28,m=Math.max(60,Math.min(w-60,ex*w)),y=b+ea;
 p.setAttribute('d',`M0 61V${b+32}Q0 ${b} 32 ${b}C${(32+m)/2} ${b} ${m-46} ${y} ${m} ${y}S${(w-32+m)/2} ${b} ${w-32} ${b}Q${w} ${b} ${w} ${b+32}V61Z`)}
/* ---------- tab drop ---------- */
let ta=37,tav=0,tb=37,tbv=0,tt=37;
/* a drop stretched between two circles; every join has a level tangent, so there are no corners */
function stretch(ta,tb,Y,R){const u=R/25,d=Math.abs(ta-tb),r1=R-Math.min(7*u,d*.08),r2=R-Math.min(13*u,d*.15),w=Math.max(4*u,Math.min(r1,r2)-Math.max(0,d-24*u)*.2),m=(ta+tb)/2,s=ta>=tb?1:0,k=(ta-tb)*.26;
 return d<.6?`M${ta-r1} ${Y}a${r1} ${r1} 0 1 0 ${2*r1} 0a${r1} ${r1} 0 1 0 ${-2*r1} 0Z`:`M${tb} ${Y-r2}C${tb+k} ${Y-r2} ${m-k*.7} ${Y-w} ${m} ${Y-w}S${ta-k} ${Y-r1} ${ta} ${Y-r1}A${r1} ${r1} 0 0 ${s} ${ta} ${Y+r1}C${ta-k} ${Y+r1} ${m+k*.7} ${Y+w} ${m} ${Y+w}S${tb+k} ${Y+r2} ${tb} ${Y+r2}A${r2} ${r2} 0 0 ${s} ${tb} ${Y-r2}Z`}
const blob=()=>$('#blob').setAttribute('d',stretch(ta,tb,34,25));

/* ---------- toggle: a white drop flows across while colour floods the track. Reads aria-checked of its button.
   The state lives by key, so a redraw of the screen does not cut the motion short. */
const SW={};let swn=0;
customElements.define('liq-sw',class extends HTMLElement{
 connectedCallback(){const b=this.b=this.closest('button');if(!b)return;const id='sw'+swn++,k=this.dataset.k||id;this.S=SW[k]||={a:null};
  this.innerHTML=`<svg viewBox="0 0 64 38" aria-hidden="true"><clipPath id="${id}"><rect width="64" height="38" rx="19"/></clipPath><rect class="t0" width="64" height="38" rx="19"/><g clip-path="url(#${id})"><path class="t1"/></g><path class="kn"/></svg>`;
  this.w=this.querySelector('.t1');this.n=this.querySelector('.kn');this.mo=new MutationObserver(()=>this.go());this.mo.observe(b,{attributes:true,attributeFilter:['aria-checked']});
  this.dn=()=>{this.S.pr=1;this.go()};this.up=()=>{this.S.pr=0;this.go()};b.addEventListener('pointerdown',this.dn);for(const e of['pointerup','pointercancel','pointerleave'])b.addEventListener(e,this.up);
  const on=this.on;if(this.S.a===null||calm)Object.assign(this.S,{a:on?45:19,b:on?45:19,va:0,vb:0,p:+on,r:14,t:0});this.draw();this.go()}
 disconnectedCallback(){this.mo?.disconnect();this.off=1;this.b?.removeEventListener('pointerdown',this.dn);for(const e of['pointerup','pointercancel','pointerleave'])this.b?.removeEventListener(e,this.up)}
 get on(){return this.b.getAttribute('aria-checked')=='true'}
 draw(){const s=this.S,x=s.a,R=s.p*66,e=Math.sin(Math.PI*Math.min(1,Math.max(0,s.p)))*3.5;let d='';for(let i=0;i<=28;i++){const a=i/28*6.2832,q=R+e*Math.sin(a*4+s.t*9);d+=(i?'L':'M')+(x+Math.cos(a)*q).toFixed(1)+' '+(19+Math.sin(a)*q).toFixed(1)}this.w.setAttribute('d',R>.5?d+'Z':'');this.n.setAttribute('d',stretch(s.a,s.b,19,s.r))}
 go(){if(calm){const o=this.on;Object.assign(this.S,{a:o?45:19,b:o?45:19,p:+o});return this.draw()}if(this.run)return;this.run=1;let l=performance.now();
  const f=n=>{if(this.off){this.run=0;return}const s=this.S,dt=Math.min(.032,(n-l)/1000)||.008;l=n;s.t+=dt;const o=this.on,x=o?45:19;
   for(let i=0;i<2;i++){const h=dt/2;s.va+=((x-s.a)*520-s.va*27)*h;s.a+=s.va*h;s.vb+=((x-s.b)*230-s.vb*22)*h;s.b+=s.vb*h}
   s.p+=((o?1:0)-s.p)*Math.min(1,dt*9);s.r+=((s.pr?16:14)-s.r)*Math.min(1,dt*18);this.draw();
   if(Math.abs(x-s.a)+Math.abs(x-s.b)+Math.abs(s.va)*.02+Math.abs((o?1:0)-s.p)*20+Math.abs((s.pr?16:14)-s.r)>.12)requestAnimationFrame(f);else{Object.assign(s,{a:x,b:x,va:0,vb:0,p:+o});this.draw();this.run=0}};requestAnimationFrame(f)}});

/* ---------- a pill that flows to the pressed button of its parent */
customElements.define('liq-pill',class extends HTMLElement{
 connectedCallback(){this.innerHTML='<svg aria-hidden="true"><path/></svg>';this.p=this.querySelector('path');this.s=null;const P=this.parentNode;this.mo=new MutationObserver(()=>this.go());this.mo.observe(P,{attributes:true,subtree:true,attributeFilter:['aria-pressed']});this.ro=new ResizeObserver(()=>{this.s=null;this.go()});this.ro.observe(P)}
 disconnectedCallback(){this.mo.disconnect();this.ro.disconnect()}
 go(){const b=this.parentNode.querySelector('[aria-pressed=true]');if(!b||!b.offsetWidth)return;const T=this.T=[b.offsetLeft,b.offsetLeft+b.offsetWidth,b.offsetTop,b.offsetHeight];if(!this.s||calm){this.s={l:T[0],r:T[1],vl:0,vr:0};return this.draw()}if(this.run)return;this.run=1;let q=performance.now();
  const f=n=>{const s=this.s,dt=Math.min(.032,(n-q)/1000)||.008;q=n;if(!s){this.run=0;return}const T=this.T,right=T[0]>s.l;for(let i=0;i<2;i++){const h=dt/2,K=[[430,26],[190,21]],[kl,zl]=K[right?1:0],[kr,zr]=K[right?0:1];s.vl+=((T[0]-s.l)*kl-s.vl*zl)*h;s.l+=s.vl*h;s.vr+=((T[1]-s.r)*kr-s.vr*zr)*h;s.r+=s.vr*h}
   if(Math.abs(T[0]-s.l)+Math.abs(T[1]-s.r)+(Math.abs(s.vl)+Math.abs(s.vr))*.02>.3)requestAnimationFrame(f);else{Object.assign(s,{l:T[0],r:T[1],vl:0,vr:0});this.run=0}this.draw()};requestAnimationFrame(f)}
 draw(){const{l,r}=this.s,[tl,tr,y,h]=this.T,ex=Math.max(0,(r-l)-(tr-tl)),w=Math.min(h*.24,ex*.13),R=Math.min(26,h/2,(r-l)/2),m=(l+r)/2,k=(r-l)*.2,b=y+h;
  this.p.setAttribute('d',`M${l+R} ${y}C${l+R+k} ${y} ${m-k*.8} ${y+w} ${m} ${y+w}S${r-R-k} ${y} ${r-R} ${y}Q${r} ${y} ${r} ${y+R}V${b-R}Q${r} ${b} ${r-R} ${b}C${r-R-k} ${b} ${m+k*.8} ${b-w} ${m} ${b-w}S${l+R+k} ${b} ${l+R} ${b}Q${l} ${b} ${l} ${b-R}V${y+R}Q${l} ${y} ${l+R} ${y}Z`)}});

function draw(t){if(!ok)return;const bb=[],cc=[];for(const b of B){bb.push(b.x,b.y,.1,b.r);cc.push(...b.c)}bb.push(drop.x,drop.y,-.05,Math.max(drop.r,.001));cc.push(...drop.c);
 const idle=gp>=1&&performance.now()-moving>900,top=idle?Math.min(cv.height,Math.ceil(HH*q*zoom)):cv.height;gl.enable(gl.SCISSOR_TEST);gl.scissor(0,cv.height-top,cv.width,top);gl.uniform2f(U.R,cv.width,cv.height);gl.uniform1f(U.hh,HH*q*zoom);gl.uniform1f(U.t,t);gl.uniform1f(U.gp,gp);gl.uniform1f(U.wob,wob);gl.uniform3fv(U.g0,g0);gl.uniform3fv(U.g1,g1);gl.uniform2fv(U.gc,gc);gl.uniform4fv(U.b,bb);gl.uniform3fv(U.c,cc);gl.drawArrays(gl.TRIANGLES,0,3)}
function drip(){const b=B[0];Object.assign(drop,{x:b.x-.12,y:b.y-b.r*.55,r:.115,vy:.05,c:[...b.c],on:1,mode:0})}
function rain(){Object.assign(drop,{x:B[0].x,y:1.35,r:.13,vy:-.6,c:[...B[0].c],on:1,mode:1})}
/* the lean of the phone, -1..1 on both axes: the liquid runs to the lower side */
let lean=[0,0];
let revived=0,last=0,next=2.2,slow=0,fr=0,before=0,before_q=0,fixed=0;
/* without motion the picture is redrawn only when something in it has changed */
let loop=false;
function still(){if(!calm||document.hidden)return;if(!ok||gl.isContextLost()){if(performance.now()-lostAt>1500){revive();draw(0)}return}
 let c=gp<1||drop.on;gp=1;drop.on=0;drop.r=0;drop.y=9;B.forEach(b=>{const T=b.T;if(b.x!=T[0]||b.y!=T[1]||b.r!=T[2]||T[3].some((v,i)=>v!=b.c[i])){Object.assign(b,{x:T[0],y:T[1],r:T[2],vx:0,vy:0,c:[...T[3]]});c=1}});
 if(c||zoom!=still.z){still.z=zoom;draw(0)}}
setInterval(still,90);
function motion(){if(calm){ea=ev=0;wob=.02;wv=0;ptr=null;ta=tb=tt;tav=tbv=0;gp=1;edge();blob();still();draw(0);SL.forEach(x=>x.sync())}else if(!loop){loop=true;last=performance.now();moving=last;requestAnimationFrame(tick)}}
function setCalm(v){try{localStorage.setItem('anim',v?'0':'1')}catch{}if(v==calm)return;calm=v;document.documentElement.classList.toggle('calm',v);motion()}
function tick(ms){if(calm){loop=false;return}requestAnimationFrame(tick);if(document.hidden)return;if(ok&&gl.isContextLost())gone();if(!ok&&performance.now()-lostAt>(revived<5?700:15000)){revived++;revive()}else if(ok&&revived&&performance.now()-moving>5e3)revived=0;
 const raw=(ms-last)/1000,dt=Math.min(.033,raw||.016),t=ms/1000;last=ms;
 /* fewer pixels only if that really makes it faster: a phone that saves battery draws 30 frames a second at any size */
 if(raw<.2&&performance.now()-moving>900&&fixed<2){fr++;slow+=raw;if(fr>=45){const a=slow/fr;fr=0;slow=0;if(before){if(a>before*.86){q=before_q;fixed=2;size()}before=0}else if(a>.024&&q>1.5){before=a;before_q=q;q=Math.max(1.5,q*.78);size()}else if(a<=.024)fixed+=.25}}
 gp=Math.min(1,gp+Math.min(.1,raw||.016)*1.25);wv+=((.012-wob)*60-wv*5)*dt;wob=Math.max(0,Math.min(.05,wob+wv*dt*.35));
 B.forEach((b,i)=>{const T=b.T;let x=T[0]+.035*Math.sin(t*.7+b.ph),y=T[1]+.045*Math.sin(t*.9+b.ph*2);
  if(ptr&&ptr.i===i){x=ptr[0]+ptr.dx;y=ptr[1]+ptr.dy}else if(ptr&&ptr.i<0&&(i==1||i==2)){x=ptr[0]+(i-1.5)*.16;y=ptr[1]+.05}
  if(!ptr){x+=lean[0]*(.10+.16*(1-Math.min(1,b.r*2)));y-=lean[1]*(.07+.12*(1-Math.min(1,b.r*2)))}
  const k=i?46:34,z=i?6.5:5.2;b.vx+=((x-b.x)*k-b.vx*z)*dt;b.vy+=((y-b.y)*k-b.vy*z)*dt;b.x+=b.vx*dt;b.y+=b.vy*dt;b.r+=(T[2]-b.r)*Math.min(1,dt*5);b.c=b.c.map((c,j)=>c+(T[3][j]-c)*Math.min(1,dt*7))});
 if(drop.on){drop.vy-=(drop.mode?3.4:drop.y>B[0].y-B[0].r-.16?.9:5.2)*dt;drop.y+=drop.vy*dt;
  if(drop.mode&&drop.y<B[0].y+.1){drop.on=0;drop.r=0;drop.y=9;B[0].vy-=2.6;B[0].r+=.06;wv+=1.6}
  if(!drop.mode&&drop.y<-1.02){const a=cv.clientWidth/HH;ex=(drop.x/a+1)/2;ev+=250;drop.on=0;drop.y=9;drop.r=0}}
 else if(t>next){next=t+4.6;const v=$('#v-'+view);if(v&&v.scrollTop<60&&view!='game')drip()}
 if(B.some(b=>!isFinite(b.x+b.y+b.r+b.vx+b.vy+b.c[0])))B.forEach(b=>Object.assign(b,{x:b.T[0],y:b.T[1],r:b.T[2],vx:0,vy:0,c:[...b.T[3]]}));if(!isFinite(wob+wv)){wob=.02;wv=0}
 const v0=$('#v-'+view);if(!v0||v0.scrollTop<HH)draw(t%600);
 ev+=(-ea*260-ev*8.5)*dt;ea+=ev*dt;edge();SL.forEach(x=>x.v==view&&x.step(dt));
 tav+=((tt-ta)*420-tav*30)*dt;ta+=tav*dt;tbv+=((tt-tb)*170-tbv*21)*dt;tb+=tbv*dt;blob()}
const at=e=>{const r=cv.getBoundingClientRect();return[(2*(e.clientX-r.left)-r.width)/HH,-(2*(e.clientY-r.top)-HH)/HH]};
/* a finger on a ball drags that ball and the page stands still; past the balls the page scrolls as usual */
const ball=p=>{let k=-1,m=.05;B.forEach((b,i)=>{const d=Math.hypot(p[0]-b.x,p[1]-b.y)-b.r;if(d<m){m=d;k=i}});return k},inHead=e=>e.target.closest('.head')&&!e.target.closest('button');
$('#app').addEventListener('touchstart',e=>{if(!calm&&inHead(e)&&e.touches.length==1&&e.cancelable&&ball(at(e.touches[0]))>=0)e.preventDefault()},{passive:false});
$('#app').addEventListener('pointerdown',e=>{if(calm||!inHead(e))return;const p=at(e),i=ball(p);ptr=p;ptr.i=i;if(i>=0){ptr.dx=B[i].x-p[0];ptr.dy=B[i].y-p[1];tap('soft')}wv+=.6});
addEventListener('pointermove',e=>{if(ptr){const p=at(e);p[0]=Math.max(-1.1,Math.min(1.1,p[0]));p[1]=Math.max(-1,Math.min(1.1,p[1]));ptr=Object.assign(p,{i:ptr.i,dx:ptr.dx,dy:ptr.dy})}});for(const n of['pointerup','pointercancel'])addEventListener(n,()=>ptr=null);


/* ---------- drop sliders ---------- */
const tap=k=>{const h=self.Telegram?.WebApp?.HapticFeedback;if(h)k=='success'||k=='warning'?h.notificationOccurred(k):k?h.impactOccurred(k):h.selectionChanged();else if(navigator.vibrate&&navigator.userActivation?.hasBeenActive)navigator.vibrate(k?12:5)};
/* obj() holds the value under key; opt: v view, txt text in the drop, lab labels under the marks, done after release */
function slider(id,key,min,max,step,marks,fmt,opt={}){const obj=opt.obj||(()=>F),vw=opt.v||'new',el=$('#s-'+id),o=$('#o-'+id),M=36,Y=44;let w=300,x=0,v=0,tx=0,L_=0,lv=0,q0=0,qv=0,hold=false,was=null;
 el.innerHTML=`<svg aria-hidden="true"><rect class="tr" x="${M-10}" y="${Y-6}" height="12" rx="6"/><g></g><path class="fi"/><ellipse class="fi"/><text></text></svg>`;
 const S_=el.firstChild,rect=S_.querySelector('rect'),dots=S_.querySelector('g'),path=S_.querySelector('path'),txt=S_.lastChild,th=S_.querySelector('ellipse');
 const X=n=>M+(n-min)/(max-min)*(w-2*M),V=p=>Math.max(min,Math.min(max,min+Math.round((p-M)/(w-2*M)*(max-min)/step)*step));
 const lay=()=>{w=el.clientWidth||300;rect.setAttribute('width',Math.max(0,w-2*M+20));dots.innerHTML=marks.map(m=>`<circle class="dt" cx="${X(m)}" cy="${Y}" r="2.5" data-n="${m}"/><text class="lb" x="${X(m)}" y="93">${opt.lab?opt.lab(m):m||'0'}</text>`).join('');
  /* a long word under the first or the last mark steps inside, so it never leans on the edge of the card */
  dots.querySelectorAll('.lb').forEach(e=>{const h=(e.getComputedTextLength?.()||e.textContent.length*7.4)/2+24;e.setAttribute('x',Math.max(h,Math.min(w-h,+e.getAttribute('x'))))})};
 const paint=()=>{const n=obj()[key];txt.textContent=opt.txt?opt.txt(n):n;if(o.textContent!=fmt(n)){o.textContent=fmt(n);if(!calm&&was!==null)o.animate([{transform:`translateY(${n>was?9:-9}px)`,opacity:.35},{transform:'none',opacity:1}],{duration:190,easing:'cubic-bezier(.2,1.3,.4,1)'})}was=n;
  dots.querySelectorAll('.dt').forEach(d=>{d.setAttribute('r',+d.dataset.n==n?0:2.5)});el.setAttribute('aria-valuemin',min);el.setAttribute('aria-valuemax',max);el.setAttribute('aria-valuenow',n);el.setAttribute('aria-valuetext',fmt(n));
  if(id=='n'&&view=='new'){B[0].T=[.40,.30,.24+.30*(n-min)/(max-min),W]}else if(id=='p'&&view=='new')B[1].T=[-.10,.40,.09+.17*n/max,P]};
 const set=n=>{if(n===obj()[key])return;const m=marks.includes(n);obj()[key]=n;tap(m?'light':0);q0+=m?.16:.05;paint()};
 const draw_=()=>{const s=Math.min(.34,Math.abs(v)/2400),over=x<M?M-x:x>w-M?x-w+M:0,R=26-7*Math.min(1,Math.max(0,L_))+q0*10,rx=R*(1+s-Math.min(.25,over/60)),ry=R*(1-s*.45+Math.min(.2,over/80)),sx=Math.max(M-4,x-rx*2.1),l=Math.max(0,L_);
  th.setAttribute('cx',x);th.setAttribute('cy',Y);th.setAttribute('rx',Math.max(1,rx));th.setAttribute('ry',Math.max(1,ry));
  let d=x-rx*.9<M+4?`M${M-4} ${Y-6}a6 6 0 0 0 0 12L${Math.max(M-4,x)} ${Y+6}V${Y-6}Z`:`M${M-4} ${Y-6}A6 6 0 0 0 ${M-4} ${Y+6}L${sx} ${Y+6}C${(sx+x-rx)/2} ${Y+6} ${x-rx*.9} ${Y+ry} ${x} ${Y+ry}A${rx} ${ry} 0 0 0 ${x} ${Y-ry}C${x-rx*.9} ${Y-ry} ${(sx+x-rx)/2} ${Y-6} ${sx} ${Y-6}Z`;
  const by=Y-l*70,bx=x-v*.012*l,br=26+6*l+q0*6;
  if(l>.02){d+=`M${bx-br} ${by}a${br} ${br} 0 1 1 ${2*br} 0a${br} ${br} 0 1 1 ${-2*br} 0Z`;
   if(l<.86){const k=1-l/.86,nk=2+20*k,my=(Y+by)/2,a=Math.min(rx,R)*.86,c_=br*.86;d+=`M${x-a} ${Y-ry*.45}Q${(x+bx)/2-nk} ${my} ${bx-c_} ${by+br*.5}L${bx+c_} ${by+br*.5}Q${(x+bx)/2+nk} ${my} ${x+a} ${Y-ry*.45}Z`}}
  path.setAttribute('d',d);txt.setAttribute('x',bx);txt.setAttribute('y',by+7);txt.style.fontSize=(txt.textContent.length>3?17:20)+4*l+'px'};
 /* a finger on its way down the page must not move the drop: it answers to a sideways pull, or to a short hold on the drop itself */
 let off=0,wait_=null,from=0,own=0,pan=null;
 /* a touch on the drop belongs to us alone, otherwise the iPhone opens its text magnifier over the number; the page is then scrolled by hand */
 el.addEventListener('touchstart',e=>{const p=e.touches[0].clientX-el.getBoundingClientRect().left;own=e.touches.length==1&&Math.abs(p-x)<44&&e.cancelable;if(own)e.preventDefault()},{passive:false});
 const glide=()=>{const{v:b,s:s0}=pan;pan=null;let s=s0,l=performance.now();if(calm||Math.abs(s)<.05)return;const f=n=>{const d=Math.min(32,n-l);l=n;b.scrollTop-=s*d;s*=Math.exp(-d/325);if(Math.abs(s)>.02&&!pan&&!hold)requestAnimationFrame(f)};requestAnimationFrame(f)};
 const move=e=>{let p=e.clientX-el.getBoundingClientRect().left+off;set(V(p));tx=p<M?M-(M-p)*.22:p>w-M?w-M+(p-w+M)*.22:p;if(calm){x=tx=X(obj()[key]);draw_()}};
 const grab=e=>{clearTimeout(wait_?.t);wait_=null;hold=true;from=obj()[key];try{el.setPointerCapture(e.pointerId)}catch{}move(e);tap('soft')};
 el.addEventListener('pointerdown',e=>{if(e.button||hold)return;const p=e.clientX-el.getBoundingClientRect().left,near=Math.abs(p-x)<34;if(e.pointerType=='mouse'){off=0;return grab(e)}
  off=X(obj()[key])-p;wait_={x:e.clientX,y:e.clientY,t:near?setTimeout(()=>wait_&&grab(e),220):0}});
 const drop_=()=>{clearTimeout(wait_?.t);wait_=null};
 el.addEventListener('pointermove',e=>{if(hold)return move(e);if(pan){const n=performance.now(),d=e.clientY-pan.y,k=Math.max(1,n-pan.t);pan.v.scrollTop-=d;pan.s=pan.s*.6+d/k*.4;pan.y=e.clientY;pan.t=n;return}if(!wait_)return;const dx=Math.abs(e.clientX-wait_.x),dy=Math.abs(e.clientY-wait_.y);if(dy>7&&dy>=dx*.8){if(own){pan={v:el.closest('.view'),y:e.clientY,t:performance.now(),s:0};try{el.setPointerCapture(e.pointerId)}catch{}}drop_()}else if(dx>9&&dx>dy*1.6){off+=wait_.x-e.clientX;grab(e)}});
 const up=e=>{drop_();if(pan)glide();if(!hold)return;hold=false;if(e?.type=='pointercancel'&&obj()[key]!==from){obj()[key]=from;paint()}tx=X(obj()[key]);tap('light');opt.done?.(obj()[key]);qv-=3;if(calm){x=tx;draw_()}};el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up);
 el.addEventListener('keydown',e=>{const k={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1,PageUp:5,PageDown:-5}[e.key],n=e.key=='Home'?min:e.key=='End'?max:k?Math.max(min,Math.min(max,obj()[key]+k*step)):null;if(n===null)return;e.preventDefault();set(n);opt.done?.(n);tx=X(n);if(calm){x=tx;draw_()}});
 const ro2=new ResizeObserver(()=>{lay();paint();x=tx=X(obj()[key]);draw_()});ro2.observe(el);
 return{v:vw,held:()=>hold,sync(){lay();paint();if(!hold){tx=X(obj()[key]);if(calm){x=tx;draw_()}}},step(dt){for(let i=0;i<2;i++){const h=dt/2,k=hold?900:260,z=hold?46:19;v+=((tx-x)*k-v*z)*h;x+=v*h;lv+=(((hold?1:0)-L_)*(hold?330:240)-lv*(hold?22:17))*h;L_+=lv*h;qv+=(-q0*420-qv*15)*h;q0+=qv*h}draw_()}}}
const wait=ms=>new Promise(r=>setTimeout(r,calm?0:ms));
async function fly(from,to,color){if(calm||!from||!to)return;const A=$('#app').getBoundingClientRect(),s=from.getBoundingClientRect(),e=to.getBoundingClientRect(),fl=document.createElement('div');fl.className='fly';fl.style.background=color;$('#app').append(fl);
 const c=q=>[q.left-A.left+q.width/2-32,q.top-A.top+q.height/2-32],[x0,y0]=c(s),[x1,y1]=c(e),top=Math.min(y0,y1)-90,K_=[],s0=Math.min(1,s.height/64),s1=e.height/64;let px=x0,py=y0;
 for(let i=0;i<=24;i++){const k=i/24,m=1-k,x=m*m*x0+2*m*k*((x0+x1)/2)+k*k*x1,y=m*m*y0+2*m*k*top+k*k*y1,dx=x-px,dy=y-py,sp=Math.min(.45,Math.hypot(dx,dy)/70),a=i?Math.atan2(dy,dx):-1.57,z=s0+(s1-s0)*k;K_.push({transform:`translate(${x}px,${y}px) rotate(${a}rad) scale(${(1+sp)*z},${(1-sp*.6)*z})`});px=x;py=y}
 await fl.animate(K_,{duration:620,easing:'cubic-bezier(.45,.05,.6,1)'}).finished;fl.remove()}
async function show(el,at=.5){if(!el)return;const v=$('#v-game'),A=$('#app').getBoundingClientRect(),q=el.getBoundingClientRect();if(q.bottom>A.bottom-110||q.top<A.top+60){v.scrollTo({top:v.scrollTop+q.top-A.top-A.height*at,behavior:calm?'auto':'smooth'});await wait(420)}}
const land=i=>{const x=$$('.seat')[i]?.querySelector('i');x&&!calm&&x.animate([{transform:'scale(1.5,.45)'},{transform:'scale(.8,1.25)',offset:.35},{transform:'scale(1.1,.92)',offset:.65},{transform:'none'}],{duration:700,easing:'ease-out'})};
