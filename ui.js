/* واجهات اللوحة الخمس. الأقسام الأصلية (بأزرارها) تنتقل لمكانها بكل واجهة، فكلشي يبقى شغال */
const SEC={stats:'الأرقام',short:'الشورت اليومي',owner:'بوتك الخاص',today:'بوستات اليوم',times:'الأوقات',alerts:'التنبيهات العاجلة',weekend:'السبت والأحد',products:'منتجات MQL5',extra:'بوست إضافي',details:'شكل البوست',plan:'الخطة والأخبار',vplan:'خطة فيديوهات القناة',sort:'الفرز',radar:'الرادار',brain:'عقل التحليل',planner:'التخطيط',quality:'الجودة',health:'صحة النظام',routesN:'نشر الأخبار',routesE:'نشر التعليم',results:'نتائج البوستات',comments:'التعليقات',tasks:'المهام المجدولة',log:'سجل التشغيل',report:'تقرير الذهب'};
const SI={today:'📰',short:'🎬',owner:'🤖',extra:'📤',products:'🧩',alerts:'🚨',times:'⏰',weekend:'🏖',plan:'🧠',vplan:'🎬',sort:'🗂',radar:'📡',brain:'🧠',planner:'🗓',quality:'✅',health:'📈',routesN:'📰',routesE:'🎓',results:'📈',comments:'💬',details:'🎨',report:'🔍',tasks:'🗓',log:'📜'};
const FORM=['times','alerts','weekend','routesN','routesE','short'];
const NAV=['today','short','extra','products','routesN','routesE','alerts','times','weekend','radar','brain','plan','sort','quality','vplan','planner','health','owner','results','comments','details','report','tasks','log'];
const UIS=[
 [6,'المكاتب التسعة','شنو يحتاجك، وكل مكتب بضوء وسطر، تضغط وتدخل','repeating-linear-gradient(90deg,#1b2130 0 31%,#e8ae3c 31% 33%)'],
 [1,'نظرة وحدة','كلشي بشاشة وحدة بدون ما تنزل','linear-gradient(90deg,#143838 22%,#0d2b2b 22% 24%,#f2bd45 24% 74%,#0d2b2b 74% 76%,#143838 76%)'],
 [2,'طابق المكاتب','تشوف المكاتب السبعة وتدخل لأي واحد','repeating-linear-gradient(90deg,#f3cf8e 0 31%,#26325c 31% 34%)'],
 [3,'خط اليوم','يومك على خط زمني من الصبح لليل','linear-gradient(#e9eff5 58%,#1f5fd0 58% 72%,#e9eff5 72%)'],
 [4,'البسيط','شنو يحتاجك هسه، وأزرار چبيرة','linear-gradient(90deg,#0a6b4d 49%,#fff 49% 51%,#ffd25e 51%)'],
 [5,'القائمة الجانبية','كل الأقسام بقائمة مرتبة مثل البرامج','linear-gradient(270deg,#ffc34a 20%,#2c3038 20%)'],
 [0,'الشكل القديم','الواجهة اللي چانت قبل','linear-gradient(#161a23 48%,#0a0c10 48% 52%,#161a23 52%)']];
const ROOMS=[
 {k:1,n:'المكتب الأول',j:'البحث والرادار',p:'think',w:'#cfe3dd',s:['radar','brain','report']},
 {k:2,n:'المكتب الثاني',j:'التصميم والكتابة',p:'explain',w:'#f6d9a8',s:['today','short','extra','details']},
 {k:3,n:'المكتب الثالث',j:'النشر والمتابعة',p:'phone',w:'#c9d8ef',s:['health','owner','stats','results','comments']},
 {k:4,n:'غرفة التحكم',j:'الأوقات والجدول',p:'point',w:'#e3d3ea',s:['times','weekend','tasks','log']},
 {k:5,n:'المكتب الخامس',j:'التخطيط والأخبار',p:'warn',w:'#f3c9b9',s:['plan','routesN','alerts']},
 {k:6,n:'المكتب السادس',j:'منتجات MQL5',p:'thumb',w:'#d9e5b8',s:['routesE','products']},
 {k:7,n:'المكتب السابع',j:'خطة فيديوهات القناة',p:'win',w:'#cde0f2',s:['planner','vplan']},
 {k:8,n:'مكتب الفرز',j:'تصنيف ومنع التكرار',p:'cross',w:'#e8dcc4',s:['sort','quality']}];

const OFF9=[
 {k:1,n:'الرادار',j:'الأسعار والمواقع الرسمية والبنوك والأخبار',p:'think',w:'#cfe3dd',s:['radar','report']},
 {k:2,n:'عقل التحليل',j:'المؤشرات والترند والكسر والاقتصاد والمشاعر',p:'explain',w:'#f6d9a8',s:['brain']},
 {k:3,n:'الفرز والتوزيع',j:'أخبار، تعليم، إعلان، ومنع التكرار',p:'cross',w:'#e8dcc4',s:['sort']},
 {k:4,n:'التصميم والإنتاج',j:'البوستات والفيديوهات والريلز',p:'point',w:'#e3d3ea',s:['today','short','extra','details']},
 {k:5,n:'نشر الأخبار',j:'قناة الأخبار والتنبيهات العاجلة',p:'warn',w:'#f3c9b9',s:['routesN','alerts']},
 {k:6,n:'نشر التعليم والإعلانات',j:'القناة التعليمية ومنتجات MQL5',p:'thumb',w:'#d9e5b8',s:['routesE','products']},
 {k:7,n:'التخطيط والجدولة',j:'الجدول والتوازن وخطة فيديوهات القناة',p:'win',w:'#cde0f2',s:['planner','vplan','plan','times','weekend']},
 {k:8,n:'المراجعة والجودة',j:'وعود الأرباح والتحذير والصور والروابط',p:'phone',w:'#d6eadf',s:['quality']},
 {k:9,n:'المتابعة والتعلّم',j:'النتائج والتعليقات وصحة النظام',p:'think',w:'#dfe3f0',s:['health','owner','stats','results','comments','tasks','log']}];
const RMS=()=>ui==6?OFF9:ROOMS;

if(!localStorage.getItem('goV6')){localStorage.setItem('goV6',1);localStorage.setItem('goUi',6)}      // أول مرة: الشكل الجديد
let ui=+(new URLSearchParams(location.search).get('ui')??localStorage.getItem('goUi')??6), cur=null, room=null, sel=null, lastR=null;
const ui$=q=>document.querySelector('#ui '+q), store=document.createElement('div'), nodes={};

(function(){                                     // نعلّم كل قسم ونحفظ مكانه الأصلي
  const card=id=>$(id).closest('.card');
  const M={stats:$('sFollow').closest('.grid'),today:card('todayBox'),times:card('mOn'),alerts:$('alertCard'),weekend:card('wkBox'),products:$('prodCard'),extra:$('extraCard'),details:card('slidesBox'),plan:card('planBox'),vplan:$('vplanCard'),sort:$('sortCard'),radar:$('radarCard'),brain:$('brainCard'),planner:$('plannerCard'),short:$('shortCard'),owner:$('ownerCard'),quality:$('qualityCard'),health:$('healthCard'),routesN:$('routesNCard'),routesE:$('routesECard'),results:card('postsBody'),comments:card('cmBox'),tasks:card('taskBody'),log:card('logBox')};
  const rep=document.createElement('div');rep.className='card';rep.innerHTML='<h2>🔍 تقرير المكتب الأول <small class="repAt"></small></h2><div class="repBox"></div>';M.report=rep;
  for(const [k,n] of Object.entries(M)){n.classList.add('sec');n.dataset.s=k;const home=document.createComment(k);if(n.parentNode)n.parentNode.insertBefore(home,n);nodes[k]={n,home}}
  store.hidden=true;document.body.append(store);
  const r=document.createElement('div');r.id='ui';document.body.prepend(r);
  const m=document.createElement('div');m.id='uiMenu';m.onclick=e=>{if(e.target==m)m.style.display='none'};document.body.append(m);
  const b=document.createElement('button');b.className='btn';b.textContent='🎨 الشكل';b.onclick=uiMenu;document.querySelector('.wrap header').append(b);
})();

function uiMenu(){
  const m=$('uiMenu');
  m.innerHTML=`<div role="dialog" aria-label="اختار شكل اللوحة"><h2>اختار شكل اللوحة</h2><div class="opts">${UIS.map(u=>`<button class="${u[0]==ui?'on':''}" onclick="uiSet(${u[0]})"><i style="background:${u[3]}"></i><b>${u[1]}</b><span>${u[2]}</span></button>`).join('')}</div></div>`;
  m.style.display='grid';m.querySelector('.on')?.focus();
}
function uiSet(n){ui=n;cur=room=sel=null;localStorage.setItem('goUi',n);$('uiMenu').style.display='none';if(location.search)history.replaceState(0,'',location.pathname);uiBuild();scrollTo(0,0)}

const park=()=>Object.values(nodes).forEach(x=>store.append(x.n));
function mount(host,keys){                       // ينقل الأقسام للمكان المطلوب
  if(!host)return;
  host.querySelectorAll('.sec').forEach(n=>store.append(n));host.innerHTML='';
  keys.forEach(k=>host.append(nodes[k].n));
  if(keys.some(k=>FORM.includes(k))){
    const d=document.createElement('div');d.className='uiSave';d.innerHTML='<button class="btn gold">💾 احفظ التغييرات</button>';
    d.firstChild.onclick=()=>$('saveBtn').click();host.append(d);
  }
}

const mins=t=>{const [h,m]=t.split(':');return +h*60+ +m}, nowM=()=>mins(S.now.slice(11,16)), day=()=>S.now.slice(0,10);
const items=()=>S.products?S.products.items:[];
function agenda(){                               // كل بوستات اليوم بمكان واحد
  const st=S.settings, n=nowM(), A=[], off=S.weekday<5&&!st.days.includes(S.weekday);
  const TM=S.weekday<5?['morning','noon','afternoon','evening']:Object.keys(S.weekend).filter(m=>S.weekend[m]==S.weekday);
  for(const m of TM){
    const t=S.today[m],x=st[m],done=t&&t.status=='منشور';if(!x.on&&!t)continue;
    const s=done?['done','انتشر']:(!x.on||off)?['wait','مطفي']:t&&t.status.includes('انمسح')?['miss','انمسح من فيسبوك']:mins(x.time)+180<n?['miss','فات وقته']:t?['ready','جاهز']:['wait','ينتظر وقته'];
    A.push({id:m,ic:IC[m],name:S.modes[m],time:x.time,s,img:t&&t.images[0],go:'today'});
  }
  const pr=st.products;
  if(S.products&&pr){
    const I=items(),d=I.find(p=>p.posted_at.slice(0,10)==day()),ok=I.some(p=>p.approved&&!p.problem);
    if(pr.on||d)A.push({id:'product',ic:'🧩',name:d?d.name:'منتج MQL5',time:d?d.posted_at.slice(11,16):pr.time,s:d?['done','انتشر']:!ok?['miss','ينتظر موافقتك']:mins(pr.time)+180<n?['miss','فات وقته']:['ready','جاهز'],img:d&&d.image,go:'products'});
  }
  for(const e of S.extras)A.push({id:'x'+e.key,ic:'📤',name:S.extra_kinds[e.kind]||'بوست إضافي',time:e.at,s:e.status=='منشور'?['done','انتشر']:['ready','جاهز'],img:e.images[0],go:'extra'});
  for(const e of S.alerts.filter(e=>e.date==day()))A.push({id:'a'+e.time,ic:'🚨',name:e.title,time:e.time,s:['done','تنبيه'],go:'alerts'});
  return A.sort((a,b)=>a.time.localeCompare(b.time));
}
function needs(){                                // شنو يحتاج المستخدم هسه
  const N=[];
  if(!S.key)N.push(['🔑','فيسبوك مو مربوط','جدد المفتاح حتى ترجع البوستات','tasks']);
  const w=items().filter(p=>!p.approved).length;if(w)N.push(['🧩',w==1?'منتج واحد ينتظر موافقتك':`${w} منتج ينتظر موافقتك`,'شوف التصميم ووافق حتى ينتشر','products']);
  if(S.gold&&S.gold.age>20&&S.weekday<5)N.push(['📉','MetaTrader مسدود','المكاتب تستعمل سعر النت لحد ما تفتحه','report']);
  for(const a of agenda())if(a.s[0]=='miss'&&a.go=='today')N.push(['⏳',`بوست ${a.name}: ${a.s[1]}`,'افتحه وسويه هسه إذا تريد','today',a.id]);
  const c=S.comments.filter(c=>!c.replied).length;if(c)N.push(['💬',c==1?'تعليق واحد بدون رد':`${c} تعليق بدون رد`,'الرد يكون منك على فيسبوك','comments']);
  if(!S.settings.auto_publish)N.push(['⏸','النشر التلقائي مطفي','البوستات تنسوي وما تنتشر','times']);
  return N;
}
const cut=(s,n)=>esc(s.length>n?s.slice(0,n-1)+'…':s);
const needH=N=>N.length?`<ul class="need">${N.map(x=>`<li><button onclick="uiGo('${x[3]}','${x[4]||''}')">${x[0]} <b>${esc(x[1])}</b><small>${esc(x[2])}</small></button></li>`).join('')}</ul>`:'<p class="sub">ماكو شي يحتاجك. المكاتب ماشية وحدها.</p>';
const selId=()=>sel||((cur||'today')=='today'?tab:null);
const agH=a=>`<button class="ag ${selId()==a.id?'on':''}" onclick="uiGo('${a.go}','${a.id}')"><time>${a.time}</time><span style="min-width:0"><b>${a.ic} ${cut(a.name,34)}</b><small class="st-${a.s[0]}">${a.s[1]}</small></span>${a.img?`<img class="th" src="${a.img}" alt="">`:''}</button>`;
const price=()=>S.gold&&S.gold.price?'$'+S.gold.price.toLocaleString('en-US',{minimumFractionDigits:2}):'—';
const bias=()=>S.report&&S.report.frames.H4?S.report.frames.H4.trend:'—';
const pickB='<button class="uiPick" onclick="uiMenu()">🎨 الشكل</button>', dirB='<button class="uiPick" onclick="post(\'/api/open\',{})">📂 الملفات</button>';

function uiGo(sec,id){
  if(sec=='today'&&id&&S.modes[id])tab=id;
  sel=id||null;cur=sec;
  if(ui==2||ui==6)openRoom((RMS().find(r=>r.s.includes(sec))||RMS()[0]).k,sec);
  else if(ui==4)v4page(sec);
  else{place();if(ui==3)ui$('.paper').scrollIntoView({block:'nearest',behavior:'smooth'})}
  render();
}
function place(){                                // يحط القسم المختار بمكان العرض
  const h=ui$('.host');if(!h)return;const k=cur||'today';
  if(h.dataset.k!=k||!h.querySelector('.sec')){
    park();
    if(ui==5&&k=='today'){
      h.innerHTML='<div class="st0"></div><div class="hm"><div class="bx td"></div><aside><div class="bx"><h3>شنو يحتاجك</h3><div data-l="need"></div></div><div class="bx"><h3>جدول اليوم</h3><div data-l="ag"></div></div></aside></div>';
      mount(ui$('.st0'),['stats']);mount(ui$('.td'),['today']);
    }else if(ui==5){h.innerHTML='<div class="bx"></div>';mount(h.firstChild,[k])}
    else mount(h,[k]);
    h.scrollTop=0;if(ui==5)ui$('main').scrollTop=0;
  }
  h.dataset.k=k;h.classList.toggle('day',ui==1&&k=='today');
}
function openRoom(k,sec){
  const r=RMS().find(x=>x.k==k),d=ui$('.drawer');if(!room)lastR=k;room=k;d.style.setProperty('--w',r.w);
  park();
  d.innerHTML=`<div class="dh"><img src="/pose/${r.p}" alt=""><div><h2>${ui==6?r.k+'. ':''}${r.n}</h2><span>${r.j}</span></div><button class="uiPick" onclick="closeRoom()">✕ اطلع</button></div><div class="body"></div>`;
  mount(d.querySelector('.body'),r.s);d.classList.add('open');d.querySelector('.uiPick').focus({preventScroll:true});render();
  if(sec&&r.s[0]!=sec)setTimeout(()=>nodes[sec].n.scrollIntoView({block:'start'}),60);
}
function closeRoom(){ui$('.drawer').classList.remove('open');room=sel=null;document.querySelector(`.room[data-k="${lastR}"],.o9[data-k="${lastR}"]`)?.focus({preventScroll:true})}
function v4page(sec){
  const r=ui$('.v4');
  if(!sec){cur=null;uiBuild();scrollTo(0,0);return}
  park();r.dataset.p=sec;
  r.innerHTML=`<div class="pg"><button class="uiPick" onclick="v4page()">رجوع</button><h1>${SEC[sec]}</h1></div><div class="host4"></div>`;
  mount(ui$('.host4'),sec=='results'?['stats','results','comments']:[sec]);scrollTo(0,0);
}
const QS=[['auto','النشر التلقائي'],['ig','ينزل بإنستغرام هم'],['tg','ينزل بالتلكرام هم'],['tt','ينزل بالتيك توك هم'],['tgn','أخبار التلكرام كل نص ساعة'],['alOn','التنبيهات العاجلة'],['prOn','منتج كل يوم']];
function quick(id){$(id).click();$('saveBtn').click()}

function uiBuild(){
  document.body.dataset.ui=ui;const U=$('ui');park();
  if(ui==0){for(const {n,home} of Object.values(nodes))if(home.parentNode)home.parentNode.insertBefore(n,home.nextSibling);U.innerHTML='';return}
  if(ui==6)U.innerHTML=`<div class="v6"><header><div class="t"><h1>مكاتب الذهب</h1><span data-l="px6"></span></div><span data-l="run"></span>${dirB}${pickB}</header><section class="nd6" aria-label="شنو يحتاجك هسه"><h2>يحتاجك هسه</h2><div data-l="need6"></div></section><div class="g9" data-l="o9"></div></div><div class="drawer" role="dialog" aria-label="المكتب"></div>`;
  if(ui==1)U.innerHTML='<div class="v1"><header data-l="top"></header><div class="main"><section class="col"><h2>يومك</h2><div data-l="ag"></div></section><section class="stage"><div class="top"><h2 data-l="ttl"></h2><span data-l="run"></span></div><div class="host"></div></section><section class="col"><h2>يحتاجك</h2><div data-l="need"></div><h2 style="margin-top:14px">مفاتيح سريعة</h2><div data-l="qs"></div></section></div><nav aria-label="الأقسام" data-l="nav"></nav></div>';
  if(ui==2)U.innerHTML=`<div class="v2"><header><div><h1>مكاتب الذهب</h1><div class="sub" data-l="sum"></div></div><div class="sp"></div><span data-l="run"></span>${dirB}${pickB}</header><div class="bld" data-l="rooms"></div></div><div class="drawer" role="dialog" aria-label="المكتب"></div>`;
  if(ui==3)U.innerHTML=`<div class="v3"><header><div><h1 data-l="ttl3"></h1><div class="sub" data-l="sum"></div></div><div class="sp"></div><span data-l="run"></span>${dirB}${pickB}</header><div class="river"><div data-l="river"></div></div><div class="two"><div class="paper host"></div><aside><h3>يحتاجك</h3><div data-l="need"></div><h3>الأقسام</h3><div data-l="lk"></div></aside></div></div>`;
  if(ui==4)U.innerHTML=`<div class="v4"><header><b style="font-size:20px">مكاتب الذهب</b><div class="sp"></div><span data-l="run"></span>${pickB}</header><p class="hi" data-l="hi"></p><div class="todo" data-l="todo"></div><div class="big" data-l="big"></div><div class="more">${['report','weekend','details','plan','comments','tasks','log'].map(k=>`<button onclick="uiGo('${k}')">${SEC[k]}</button>`).join('')}<button onclick="post('/api/open',{})">مجلد الملفات</button></div></div>`;
  if(ui==5)U.innerHTML=`<div class="v5"><nav class="side" data-l="side" aria-label="الأقسام"></nav><main><div class="tt"><h2 data-l="ttl"></h2><span data-l="run"></span>${dirB}${pickB}</div><div class="host"></div></main></div>`;
  if(S)render();
}
function L(k,h){                                 // ما نعيد الرسم إذا ماكو تغيير، ونرجع التركيز لنفس الزر
  document.querySelectorAll(`#ui [data-l="${k}"]`).forEach(e=>{
    if(e._h===h)return;const f=e.contains(document.activeElement)?[...e.querySelectorAll('button')].indexOf(document.activeElement):-1;
    e.innerHTML=h;e._h=h;if(f>=0)e.querySelectorAll('button')[f]?.focus({preventScroll:true});
  });
}
function draw6(A,N,next,done,wait,al){
  const B=S.brain||{},R=S.radar||{},SO=S.sort||{count:{}},PL=S.planner||{},QA=S.quality||{},H=S.health||{},age=t=>t?Math.round((new Date(S.now.replace(' ','T'))-new Date(t.replace(' ','T')))/60000):1e9;
  const g=R.markets?.gold, cnt=Object.values(SO.count||{}).reduce((a,b)=>a+b,0), miss=A.filter(a=>a.s[0]=='miss'&&a.go=='today').length, tip=(PL.balance?.tips||[])[0]||'', hb=(H.checks||[]).find(c=>c.level!='ok');
  const O={
   1:[!R.at?'bad':age(R.at)>70||(R.errors||[]).length>2?'warn':'ok', g?`الذهب ${g.last} (${g.chg_pct>0?'+':''}${g.chg_pct}%) · ${(R.banks||[]).length} توقع بنك`:'ما اشتغل بعد'],
   2:[!B.at?'bad':age(B.at)>70||B.stale?'warn':'ok', B.bias?`${B.bias} بثقة ${B.confidence}% · خوف وطمع ${B.sentiment?.fear_greed}`:'ما اشتغل بعد'],
   3:[(SO.stopped||0)?'warn':'ok', `${cnt} مفروز اليوم${SO.stopped?`، وقف ${SO.stopped}`:''}`],
   4:[miss?'bad':'ok', `انتشر ${done}${next?`، الجاي ${next.name} ${next.time}`:''}${miss?`، ${miss} فات وقته`:''}`],
   5:[al.on?'ok':'warn', `${SO.count?.news||0} خبر اليوم · التنبيهات ${al.on?'شغالة':'مطفية'}`],
   6:[wait?'warn':'ok', wait?`${wait} منتج ينتظر موافقتك`:`${SO.count?.edu||0} تعليم و${SO.count?.ad||0} إعلان اليوم`],
   7:[tip&&tip!='التوازن زين'?'warn':'ok', tip||'التوازن زين'],
   8:[(QA.stopped||0)?'warn':'ok', `فحص ${QA.checked||0}، وقف ${QA.stopped||0}، صلح ${QA.fixed||0}`],
   9:[H.level||'warn', hb?`${hb.name}: ${hb.text}`:H.at?'كلشي سليم':'ما اشتغل بعد']};
  const LW={ok:'شغال',warn:'تنبيه',bad:'مشكلة'};
  L('px6',`<span class="num">${price()}</span>${B.bias?`<em class="b-${B.bias=='صعود'?'up':B.bias=='نزول'?'dn':'nt'}">${B.bias} · ${B.confidence}%</em>`:''}`);
  const N6=[...N];for(const c of (H.checks||[]).filter(c=>c.level!='ok'&&!/الميتاتريدر/.test(c.name)))N6.push([c.level=='bad'?'⛔':'⚠️',`${c.name}: ${c.text}`,'افتح مكتب المتابعة','health']);
  for(const f of (H.failed||[]))N6.push(['✖',`${f.status}: ${f.where}`,f.why||'','today']);
  L('need6',N6.length?`<ul class="need">${N6.slice(0,6).map(x=>`<li><button onclick="uiGo('${x[3]}','${x[4]||''}')">${x[0]} <b>${esc(x[1])}</b><small>${esc(x[2])}</small></button></li>`).join('')}</ul>`:'<p class="sub">ماكو شي يحتاجك. المكاتب ماشية وحدها.</p>');
  L('o9',OFF9.map(r=>`<button class="o9 l-${O[r.k][0]}" data-k="${r.k}" onclick="openRoom(${r.k})"><span class="no">${r.k}</span><span class="nm"><b>${r.n}</b><i aria-label="${LW[O[r.k][0]]}"></i></span><span class="ln">${esc(O[r.k][1])}</span><small>${r.j}</small></button>`).join(''));
}
function uiDraw(){
  drawReport();if(ui==0)return;
  if([1,3,5].includes(ui))place();
  const A=agenda(), N=needs(), k=cur||'today', done=A.filter(a=>a.s[0]=='done').length;
  const next=A.find(a=>mins(a.time)>=nowM()&&a.s[0]!='done'&&a.s[1]!='مطفي'), views=S.posts.reduce((a,x)=>a+(x.views||0),0), fol=(S.followers[Object.keys(S.followers).sort().at(-1)]||{}).followers;
  const wait=items().filter(p=>!p.approved).length, al=S.settings.alerts;
  L('run',S.running.length?'<span class="pill warn"><span class="spin"></span>المكاتب تشتغل</span>':'');
  L('need',needH(N));L('ag',A.map(agH).join('')||'<p class="sub">ماكو بوستات اليوم.</p>');
  L('sum',`الذهب <span class="num">${price()}</span>، انتشر ${done} اليوم${next?`، والجاي ${cut(next.name,24)} الساعة ${next.time}`:''}`);
  if(ui==6)draw6(A,N,next,done,wait,al);
  L('ttl',k=='today'?(ui==5?'اليوم':`${IC[tab]} بوست ${S.modes[tab]}`):SEC[k]);
  if(ui==1){
    const kv=(t,v)=>`<div class="kv"><span class="k">${t}</span><b>${v}</b></div>`;
    L('top',`<div><span class="k">سعر الذهب هسه</span><span class="px num">${price()}</span></div>${kv('اتجاه 4 ساعات',bias())}${kv('المتابعين',fmt(fol))}${kv('المشاهدات',fmt(views))}${kv('البوست الجاي',next?`${cut(next.name,16)} ${next.time}`:'خلص اليوم')}<div class="sp"></div>${dirB}${pickB}`);
    L('qs',QS.map(([i,t])=>`<label class="qs">${t}<span class="sw"><input type="checkbox" ${$(i).checked?'checked':''} onchange="quick('${i}')"><span></span></span></label>`).join(''));
    L('nav',NAV.map(x=>`<button class="${x==k?'on':''}" onclick="uiGo('${x}')"><span>${SI[x]}</span>${SEC[x].replace('التنبيهات العاجلة','التنبيهات').replace('نتائج البوستات','النتائج').replace('المهام المجدولة','المهام')}</button>`).join(''));
  }
  if(ui==2){
    const last=[...A].reverse().find(a=>a.img&&a.id!='product'), pr=items().find(p=>p.posted_at.slice(0,10)==day())||items().find(p=>p.approved)||items()[0];
    const scr={1:`<strong class="num">${price()}</strong>اتجاه 4 ساعات: ${bias()}`,
     2:`${last?`<img src="${last.img}" alt="">`:''}<strong>${A.filter(a=>a.img).length}</strong>بوست مصمم اليوم`,
     3:`<strong>${fmt(views)}</strong>مشاهدة، و${fmt(fol)} متابع`,
     4:`<strong class="num">${S.now.slice(11,16)}</strong>${next?`الجاي ${cut(next.name,18)} ${next.time}`:'خلص شغل اليوم'}`,
     5:`<strong>${S.news.count||0}</strong>خبر ذهب قريته اليوم`,
     6:`${pr?`<img src="${pr.image}" alt="">`:''}<strong>${items().length}</strong>منتج بالسوق`};
    const VP=S.vplan||{};scr[7]=`<strong>${VP.done||0}/${VP.total||0}</strong>فيديو قناة انتشر`;const SO=S.sort||{count:{}};scr[8]=`<strong>${Object.values(SO.count||{}).reduce((a,b)=>a+b,0)}</strong>بوست مفروز اليوم${SO.stopped?`، وقف ${SO.stopped}`:''}`;
    const say={1:S.gold&&S.gold.age>20?'MetaTrader مسدود، أستعمل سعر النت':'السعر يوصلني من MetaTrader',2:last?`آخر شغلي: ${last.name}`:'أنتظر التقرير حتى أصمم',3:`نشرت ${done} اليوم`,4:S.settings.auto_publish?'النشر التلقائي شغال':'النشر التلقائي مطفي',5:al.on?'أراقب الأخبار كل 5 دقايق':'التنبيهات مطفية',6:wait?`${wait} تنتظر موافقتك`:'كلهم موافق عليهم',7:VP.next&&VP.next[0]?`الجاي: ${VP.next[0].title}`:'خلصت فيديوهات القناة',8:'أفرز كل بوست وأوقف المكرر'};
    const dark={4:!S.settings.auto_publish,5:!al.on,6:!S.settings.products?.on};
    L('rooms',ROOMS.map(r=>`<button class="room ${dark[r.k]?'off':''}" data-k="${r.k}" style="--w:${r.w}" onclick="openRoom(${r.k})">${r.k==6&&wait?`<span class="flag">${wait}</span>`:''}<span class="nm"><b>${r.n}</b><small>${r.j}</small></span><span class="scr">${scr[r.k]}</span><img class="me" src="/pose/${r.p}" alt=""><span class="desk"></span><span class="say">${esc(say[r.k])}</span></button>`).join(''));
  }
  if(ui==3){
    const X=m=>Math.min(Math.max((m-360)/1080,0),1)*91+4.5, P=A.filter(x=>x.go!='alerts'), pos=P.map(x=>X(mins(x.time)));
    for(let i=1;i<pos.length;i++)pos[i]=Math.max(pos[i],pos[i-1]+9.3);                            // الكروت ما تركب فوق بعض
    if(pos.length&&pos.at(-1)>95.5){pos[pos.length-1]=95.5;for(let i=pos.length-2;i>=0;i--)pos[i]=Math.min(pos[i],pos[i+1]-9.3)}
    L('ttl3',`${['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد'][S.weekday]}: انتشر ${done}، وبعده ${P.filter(x=>['ready','wait'].includes(x.s[0])&&x.s[1]!='مطفي').length}`);
    L('river',`<div class="line"><i style="width:${X(nowM())}%"></i></div>${[6,9,12,15,18,21,24].map(h=>`<span class="hr" style="right:${X(h*60)}%">${String(h%24).padStart(2,'0')}:00</span>`).join('')}${P.map(x=>`<span class="pin st-${x.s[0]}" style="right:${X(mins(x.time))}%"></span>`).join('')}<span class="now" style="right:${X(nowM())}%">هسه ${S.now.slice(11,16)}</span>${P.map((x,i)=>`<button class="nd st-${x.s[0]} ${selId()==x.id?'on':''}" style="right:${pos[i]}%" onclick="uiGo('${x.go}','${x.id}')"><div class="pic" style="${x.img?`background-image:url('${x.img}')`:''}">${x.img?'':x.ic}</div><b>${cut(x.name,17)}</b><small>${x.time}، ${x.s[1]}</small></button>`).join('')}`);
    L('lk',NAV.map(x=>`<button class="lk ${x==k?'on':''}" onclick="uiGo('${x}')"><span>${SEC[x]}</span></button>`).join(''));
  }
  if(ui==4&&!ui$('.v4').dataset.p){
    L('hi',N.length?`${N.length==1?'شغلة وحدة تحتاجك':N.length==2?'شغلتين يحتاجنك':N.length+' شغلات تحتاجك'}، والباقي ماشي وحده`:'كلشي ماشي وحده، وماكو شي يحتاجك');
    L('todo',N.map(x=>`<button onclick="uiGo('${x[3]}','${x[4]||''}')"><span style="font-size:26px">${x[0]}</span><span><b>${esc(x[1])}</b><small>${esc(x[2])}</small></span><span>افتح</span></button>`).join(''));
    L('big',[['today','بوستات اليوم',next?`انتشر ${done}، والجاي ${next.name} الساعة ${next.time}`:`انتشر ${done} اليوم`,'#0a6b4d','#fff'],['extra','سوّي بوست هسه','اختار الموضوع، وشوفه قبل ما ينتشر','#ffd25e','#2d2100'],
     ['products','منتجات MQL5',`${items().length-wait} من ${items().length} موافق عليها`,'#dff3ea','#0c3d2e'],['times','غيّر الأوقات',`${A.filter(a=>a.go=='today').length} بوستات أساسية اليوم`,'#e6ebff','#1c2c66'],
     ['alerts','التنبيهات العاجلة',al.on?'شغالة وتراقب السوق':'مطفية','#ffe3dc','#6b2113'],['results','شلون النتائج؟',`${fmt(views)} مشاهدة، ${fmt(fol)} متابع`,'#eef1ef','#14201b']]
     .map(b=>`<button style="--c:${b[3]};--ink:${b[4]}" onclick="uiGo('${b[0]}')"><b>${b[1]}</b><span>${esc(b[2])}</span></button>`).join(''));
  }
  if(ui==5){
    const c=S.comments.filter(c=>!c.replied).length, bd={products:wait,comments:c}, it=x=>`<button class="i ${x==k?'on':''}" onclick="uiGo('${x}')"><span>${SI[x]}</span>${x=='today'?'اليوم':SEC[x]}${bd[x]?`<em>${bd[x]}</em>`:''}</button>`;
    L('side',`<h1>مكاتب الذهب</h1>${['today','extra','products'].map(it).join('')}<h3>المتابعة</h3>${['results','comments','plan','report'].map(it).join('')}<h3>الإعدادات</h3>${['times','weekend','alerts','details'].map(it).join('')}<h3>النظام</h3>${['tasks','log'].map(it).join('')}`);
  }
}
function drawReport(){
  const r=S.report, n=nodes.report.n;if(!r)return;
  const T={H1:'ساعة',H4:'4 ساعات',D1:'يومي'}, lv=r.levels;
  n.querySelector('.repAt').textContent='آخر تقرير '+r.made;
  n.querySelector('.repBox').innerHTML=`<p style="font-size:30px;font-weight:900"><span class="num">${price()}</span></p><p class="sub">${S.gold&&S.gold.age>20?'MetaTrader مسدود، وهذا سعر آخر تقرير':'السعر مباشر من MetaTrader'}</p><label class="f">الاتجاه</label>${Object.entries(r.frames).map(([k,f])=>`<div class="slot"><span></span><b>فريم ${T[k]}</b><b class="${f.trend=='صاعد'?'ok':f.trend=='هابط'?'bad':'warn'}">${f.trend}</b></div>`).join('')}<label class="f">مستويات اليوم</label><table><tbody>${[['r2','مقاومة 2'],['r1','مقاومة 1'],['pivot','المحور'],['s1','دعم 1'],['s2','دعم 2']].map(([k,t])=>`<tr><td>${t}</td><td class="n"><span class="num">${lv[k].toLocaleString('en-US',{minimumFractionDigits:2})}</span></td></tr>`).join('')}</tbody></table>`;
}
document.addEventListener('keydown',e=>{
  if(e.key!='Escape')return;
  if($('uiMenu').style.display=='grid')$('uiMenu').style.display='none';
  else if(room&&$('pv').style.display!='block'&&$('zoom').style.display!='grid')closeRoom();
});
const _render=render;render=function(){_render();uiDraw()};
uiBuild();
(function(){const b=document.createElement('button');b.id='uiFab';b.textContent='🎨 الشكل';b.onclick=uiMenu;document.body.append(b)})();
