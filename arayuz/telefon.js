'use strict';
// --- telefon düzeni: bilgisayardaki sayfanın aynısını, aynı düğme ve hesaplarla üç sade bölüme toplar.
// Bölüm adresleri: #mac, #oyuncular, #oyuncular/5, #oyuncular/isimler, #analiz, #analiz/kacan, #duzeltme, #maclar. Bilgisayar ekranında hiçbir şey yapmaz.
const TEL=()=>telefon.matches,ikon=(d,c='')=>`<svg class="ik ${c}" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const IK={geri:'M15 5l-7 7 7 7',ileri:'M9 5l7 7-7 7',asagi:'M6 9l6 6 6-6',ayar:'M4 7h9M17 7h3M4 17h3M11 17h9M15 4.500v5M9 14.500v5',video:'M4 6h16v12H4zM10 9.500l4.500 2.500-4.500 2.500z',arti:'M12 5v14M5 12h14'};
let telAlt=null;
// her konunun küçük saha çizimi: listede ne olduğunu okumadan ayırt ettirir
const cz=(...p)=>p.map(([x,y,x2,y2,c='#fff',ek=''])=>`<path d="M${x} ${y}L${x2} ${y2}" stroke="${c}" ${ek}/>`).join(''),nk=(L,c,r=2.6)=>L.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`).join(''),
  KONU={
  takim:['Takımlar',()=>soz.takim,'<path d="M8 25V14M16 25V9M24 25v-7" stroke="#fff" stroke-width="5"/><path d="M34 25v-8M42 25V11M50 25V7" stroke="#17231e" stroke-width="5"/>'],
  gol:['Goller',()=>takGol(bos).soz,cz([22,27,50,18,'#f2c014','stroke-width="2"'])+'<path d="M50 11v14" stroke="#fff" stroke-width="3"/>'+nk([[22,27]],'#fff',3.6)+nk([[34,14],[38,28]],'#17231e')],
  kacan:['Kaçan goller',()=>takKacan(bos).soz,cz([18,12,49,5,'#fff','stroke-width="2" stroke-dasharray="3 3"'],[24,28,44,21,'#fff','stroke-width="2"'])+'<path d="M50 11v14" stroke="#fff" stroke-width="3"/>'+nk([[18,12],[24,28]],'#fff',3.4)+nk([[46,20]],'#f2c014',3.2)],
  sekil:['Diziliş',()=>takSekil(bos).soz,'<rect x="10" y="8" width="20" height="20" fill="#fff5" stroke="#fff" stroke-width="1.500"/>'+nk([[12,18],[19,11],[19,25],[28,18]],'#fff')],
  alan:['Boş alanlar',()=>takAlan(bos).soz,'<path d="M0 0h30c-8 10 6 22-4 36H0z" fill="#fff9"/><path d="M56 0H30c-8 10 6 22-4 36h30z" fill="#17231e88"/>'],
  tut:['Kim kimi tuttu',()=>takTut(bos).soz,cz([14,10,21,12],[18,26,26,24],[36,14,48,24,'#ff8a78','stroke-dasharray="2.500 2.500"'])+nk([[14,10],[18,26],[36,14]],'#fff',3)+nk([[21,12],[26,24],[48,24]],'#17231e',3)],
  pas:['Paslar',()=>takPas(bos).soz,cz([12,18,26,8,'#f2c014','stroke-width="3"'],[26,8,42,14],[12,18,28,28],[28,28,42,14])+nk([[12,18],[26,8],[42,14],[28,28]],'#fff',3)],
  yorgun:['Yorgunluk',()=>takYorgun(bos).soz,'<path d="M10 28V8M18 28V10M26 28V9M34 28V15M42 28V18M49 28V21" stroke="#fff" stroke-width="4.500"/>'],
  yedi:['Maçın 7’si',()=>{const q=yediKur(),Y=q.h.flat(),e=Y.reduce((x,y)=>yerPuan(y)>yerPuan(x)?y:x,Y[0]);return`Maçın en iyi kadrosu. En yüksek puan ${ad(e)}.`},nk([[8,18],[19,10],[19,26],[31,10],[31,26],[44,11],[44,25]],'#f2c014',3)],
  kur:['Takım kur',()=>'Gelenleri seç, iki dengeli takım çıksın.',nk([[10,10],[10,26],[20,18]],'#fff',3)+nk([[46,10],[46,26],[36,18]],'#17231e',3)+'<path d="M28 5v26" stroke="#f2c014" stroke-width="2" stroke-dasharray="3 3"/>']},
  bos=()=>{},konular=()=>Object.keys(KONU).filter(k=>!(k==='pas'&&!M.pas||k==='kacan'&&!M.sut)),
  saha_k=d=>`<svg class="kk" viewBox="0 0 56 36" aria-hidden="true"><rect width="56" height="36" fill="#3c7d33"/><path d="M28 0v36" stroke="#fff6"/><circle cx="28" cy="18" r="6" stroke="#fff6"/>${d}</svg>`;

// --- üst çubuk: yalnızca başlık. Maç adına basınca maç listesi, içerideyken geri
const tBas=el('div',{className:'telg telBas'}),tGeri=el('button',{type:'button',className:'tGeri'}),tAd=el('button',{type:'button',className:'tAd'}),tVid=el('button',{type:'button',className:'tVid'});
tGeri.innerHTML=ikon(IK.geri);tVid.innerHTML=ikon(IK.video);tBas.append(tGeri,tAd,tVid);$('.ust').append(tBas);
const ust_=()=>bolum==='maclar'||bolum==='duzeltme'?'mac':telAlt?bolum:null,USTAD={mac:'Maç',oyuncular:'Oyuncular',analiz:'Analiz'};
function telBasCiz(){if(!M||!TEL())return;const u=ust_(),d=tarihOku(M.altbaslik),an=!isNaN(d.t)&&d.t.getTime()>0;tGeri.hidden=!u;tGeri.setAttribute('aria-label',u?USTAD[u]+' sayfasına dön':'');
  const ad_=bolum==='maclar'?'Maçlar':bolum==='duzeltme'?'Düzeltme':bolum==='analiz'?telAlt?KONU[telAlt][0]:'Analiz':bolum==='oyuncular'?telAlt==='isimler'?'Oyuncuların adları':telAlt?ad(sec):'Oyuncular':null;
  tAd.disabled=!!ad_;tAd.replaceChildren(el('b',{textContent:ad_||M.baslik}));if(!ad_){tAd.append(el('small',{textContent:an?d.t.toLocaleDateString('tr-TR',{day:'numeric',month:'long',weekday:'long'})+`, ${d.t.toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'})}`:M.altbaslik}));tAd.insertAdjacentHTML('beforeend',ikon(IK.asagi));tAd.setAttribute('aria-label',`${M.baslik}. Başka maç aç`)}else tAd.removeAttribute('aria-label');
  tVid.hidden=bolum==='mac'||bolum==='maclar'||bolum==='oyuncular'&&!telAlt||bolum==='analiz'&&!telAlt;tVid.setAttribute('aria-pressed',mini);tVid.setAttribute('aria-label',mini?'Videoyu gizle':'Videoyu göster');
  document.querySelectorAll('.bolumler a').forEach(a=>{const b=a.hash.slice(1);if(b===(bolum==='maclar'||bolum==='duzeltme'?'mac':bolum))a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')})}
tAd.onclick=()=>telGit('maclar');tVid.onclick=()=>miniYap(!mini);
tGeri.onclick=()=>{const u=ust_();if(history.state?.tel)history.back();else telGit(u||'mac',true)};

// --- sayfalar arası geçiş: bölüm değişince geçmişe yazılmaz, içeri girince yazılır ki geri kaydırma çalışsın
const kaydi=new Map();let buAdres=location.hash.slice(1)||'mac';
function telGit(h,yerine){kaydi.set(buAdres,scrollY);history[yerine?'replaceState':'pushState']({tel:!yerine},'','#'+h);buAdres=h;bolumSec(h);scrollTo(0,0)}
addEventListener('popstate',()=>{if(!TEL())return;kaydi.set(buAdres,scrollY);buAdres=location.hash.slice(1)||'mac';const y=kaydi.get(buAdres)||0;setTimeout(()=>scrollTo(0,y),30)});
document.querySelector('.bolumler').addEventListener('click',e=>{const a=e.target.closest('a');if(!a||!TEL()||!M)return;e.preventDefault();const b=a.hash.slice(1);if(buAdres===b)scrollTo({top:0,behavior:'smooth'});else telGit(b,true)});
const eskiBolum=bolumSec;
bolumSec=function(h){if(location.hash==='#'+h)buAdres=h;if(!TEL()){telAlt=null;return eskiBolum(h.split('/')[0])}
  let[b,a]=h.split('/');if(b==='oyuncular'&&a&&a!=='isimler'){const i=indis(+a);if(i<0)a=null;else{if(sec!==i)kars=null;sec=i;otoSec=false}}
  if(b==='analiz'&&!TK)b='mac';if(b==='analiz'&&a&&!konular().includes(a))a=null;if(b!=='oyuncular'&&b!=='analiz')a=null;
  if(taktik.gol||taktik.sut!==null){durdur();izleBitir();taktik.gol=taktik.sut=null;taktik.isaret=false}if(mini&&v2.paused&&!oynatBekler)miniYap(false);
  if(b==='analiz'){if(a==='takim'||!a)sonGor.analiz='takim';else if(a==='yedi'||a==='kur'){sonGor.analiz='secme';secme.alt=a}else{sonGor.analiz='taktik';taktik.alt=a}}
  telAlt=a||null;$('main').dataset.alt=!a?'liste':a==='isimler'?'isimler':'ic';eskiBolum(b);if(b==='oyuncular'&&!a&&otoSec){sec=null;otoSec=false;isiKur()}
  if(b==='analiz'){if(!a)sonucCiz();else siradaki(a)}else if(b==='oyuncular'&&a==='isimler')isimCiz();telBasCiz()};
{const e=ustYaz;ustYaz=function(){e();telBasCiz()}}
{const e=miniYap;miniYap=function(a){e(a);telBasCiz()}}
{const e=sahaYerle;sahaYerle=function(){e();if(TEL()&&bolum==='analiz'&&gor==='secme')$('#yerAnaliz').append($('#sahaBlok'))}}

// --- Maç: oynatıcı, bekleyen kararlar satırı, seçenekler penceresi
const atla=n=>{const b=el('button',{type:'button',className:'telg atla',textContent:n>0?'+5':'−5',onclick:()=>{izleBitir();git(kf+n*FPS)}});b.setAttribute('aria-label',n>0?'5 saniye ileri':'5 saniye geri');return b};
$('#oynat').before(atla(-5));$('#oynat').after(atla(5));
const tSec=el('button',{type:'button',className:'telg tSec',onclick:()=>secenekAc()});$('#tamEkran').after(tSec);
const karar=el('button',{type:'button',className:'telg telKarar',onclick:()=>telGit('duzeltme')});$('#skor').after(karar);
const bekSay=el('span',{className:'telg bekSay',hidden:true});$('.bolumler a').append(bekSay);
{const e=bekleyenYaz;bekleyenYaz=function(){e();const g=onaysiz().length,s=acik().length,n=g+s;$('main').dataset.once=g?'gol':'numara';bekSay.hidden=!n;bekSay.textContent=n;karar.classList.toggle('var',!!n);karar.innerHTML=`<span><b>${n?`${n} karar bekliyor`:'Golleri ve numaraları düzelt'}</b>${n?`<small>${[g&&`${g} gol pozisyonu`,s&&`${s} karışık numara`].filter(Boolean).join(', ')}</small>`:''}</span>${ikon(IK.ileri)}`}}
// alttan açılan pencere: aşağı kaydırınca ya da boşluğa basınca kapanır
function alttan(id,baslik){const d=el('dialog',{id,className:'alttan'}),k=el('button',{type:'button',className:'kapat',textContent:'Kapat',onclick:()=>d.close()}),u=el('header',{},el('h2',{textContent:baslik}),k),ic=el('div',{className:'ic'});d.append(u,ic);document.body.append(d);d.ic=ic;d.bas=u.firstChild;
  d.addEventListener('click',e=>{if(e.target===d&&e.clientY<d.getBoundingClientRect().top)d.close()});let y0=null,dy=0;u.addEventListener('touchstart',e=>{y0=e.touches[0].clientY;dy=0},{passive:true});u.addEventListener('touchmove',e=>{if(y0===null)return;dy=Math.max(0,e.touches[0].clientY-y0);d.style.transform=`translateY(${dy}px)`},{passive:true});u.addEventListener('touchend',()=>{y0=null;d.style.transform='';if(dy>70)d.close()});return d}
const sn_=alttan('secenek','Seçenekler'),KAM=[['yakin','Yakın çekim'],['oto','Topu izle'],['2','Sol kale'],['1','Sağ kale'],['ikisi','Yan yana']];
function secenekAc(){const bas=(t,f,ok)=>{const b=el('button',{type:'button',textContent:t,onclick:()=>{f();secenekCiz()}});b.setAttribute('aria-pressed',ok);return b},grup=(t,c,...k)=>{const g=el('div',{className:'secim5 '+c},...k);g.setAttribute('role','group');g.setAttribute('aria-label',t);return el('section',{},el('h3',{textContent:t}),g)};
  const secenekCiz=()=>{const is=el('input',{type:'checkbox',checked:isaretli,onchange:()=>isaretYap(is.checked)}),satir=(t,a,f)=>{const b=el('button',{type:'button',className:'sSatir',onclick:()=>{sn_.close();f()}});b.innerHTML=`<span><b>${t}</b><small>${a}</small></span>${ikon(IK.ileri)}`;return b};is.setAttribute('role','switch');
    sn_.ic.replaceChildren(grup('Kamera','uc3',...KAM.filter(([k])=>!$(`[data-kam="${k}"]`).hidden).map(([k,t])=>bas(t,()=>$(`[data-kam="${k}"]`).click(),gorus===k))),grup('Hız','dort',...[...$('#hiz').options].map(o=>bas(o.textContent,()=>{$('#hiz').value=o.value;$('#hiz').onchange({target:$('#hiz')});secYaz()},$('#hiz').value===o.value))),
      el('label',{className:'sSatir'},el('span',{},el('b',{textContent:'Oyuncu işaretleri'}),el('small',{textContent:'Numaralar ve halkalar videoda görünür'})),is),
      ...($('#ucMac').hidden?[]:[satir('3 boyutlu izle','Maçı bu andan canlandırma olarak aç',()=>$('#ucMac').click())]),satir('Kesit al','Seçtiğin aralığı video olarak indir',()=>{if(dolu)doluYap(false);if($('#kesit').hidden)$('#kesitAc').click();$('#kBas').blur();scrollTo(0,0)}))};secenekCiz();sn_.showModal()}
const secYaz=()=>{const h=$('#hiz').value;tSec.innerHTML=ikon(IK.ayar)+`<span>${h==='1'?'Seçenekler':`${h.replace('.',',')}× hız`}</span>`};secYaz();
$('.kesitSon').prepend(el('button',{type:'button',className:'dugme telg',textContent:'Vazgeç',onclick:()=>$('#kesitAc').click()}));

// yanlış numara: doğru kişi, videonun altında açılan listeden seçilir
const km=alttan('telKim','Bu kişi aslında kim?');km.addEventListener('close',()=>{if(bekle!==null){bekle=null;seciliCiz();ciz()}});
function kimSor(){if(bekle===null||bolum!=='mac'){if(km.open)km.close();return}const t=tNo(bekle);km.ic.replaceChildren(el('p',{className:'ipucu',textContent:`Video ${sn(kf)} anında duruyor. ${ad(bekle)} olarak işaretlenen kişiyi seç, ikisinin numarası bu andan sonra yer değişir.`}),el('div',{className:'kimler'},...M.oyuncu.map((_,i)=>i).filter(i=>tNo(i)===t&&i!==bekle).map(i=>{const b=el('button',{type:'button',onclick:()=>tikla(i)});b.innerHTML=forma(i);b.append(el('span',{textContent:ad(i)}));return b})));if(!km.open)km.showModal()}

// --- Oyuncular: önce liste. Bir sayı seçilince bütün oyuncular o sayıya göre dizilir
const tL=el('div',{className:'telg telListe'}),tI=el('div',{className:'telg telIsim'});$('#takimlar').before(tL,tI);let olcu='takim';
const golAs=i=>{const g=golSay(i),a=asistVar()?asSay(i):0;return[g&&`${g} gol`,a&&`${a} asist`].filter(Boolean).join(', ')},isimsiz=()=>M.oyuncu.filter(o=>!D.isim[o.no]).length;
function listeCiz(){const K=[['takim','Takımlar'],['gol','Gol',golSay,v=>v],...(asistVar()?[['asist','Asist',asSay,v=>v]]:[]),['m','Koşu',i=>ist[i].m,v=>`${sayi(v/1000,1)}<small> km</small>`],['ust','Hız',i=>ist[i].ust,v=>`${Math.round(v)}<small> km/s</small>`]],q=K.find(k=>k[0]===olcu)||K[0],n=isimsiz();
  const sek=el('div',{className:'sekme'},...K.map(([k,t])=>{const b=el('button',{type:'button',textContent:t,onclick:()=>{olcu=k;listeCiz()}});b.setAttribute('aria-pressed',k===q[0]);return b}));sek.setAttribute('role','group');sek.setAttribute('aria-label','Neye göre dizilsin');
  const sat=(i,orta,son)=>{const b=el('button',{type:'button',className:'tSatir',onclick:()=>telGit('oyuncular/'+M.oyuncu[i].no)});b.innerHTML=`${forma(i)}<span><b>${temiz(ad(i))}</b>${orta}</span>${son}${ikon(IK.ileri)}`;return el('li',{},b)},hepsi_=M.oyuncu.map((_,i)=>i);
  const L=q[2]?[el('ol',{},...hepsi_.sort((a,b)=>q[2](b)-q[2](a)||a-b).map((i,_,A)=>sat(i,`<i class="bar" style="width:${(100*q[2](i)/(q[2](A[0])||1)).toFixed(1)}%"></i>`,`<strong>${q[3](q[2](i))}</strong>`)))]:[0,1].flatMap(t=>[el('h2',{textContent:`${TAD[t]} takım`}),el('ol',{},...hepsi_.filter(i=>tNo(i)===t).map(i=>sat(i,kaleciMi(i)&&ad(i)!=='Kaleci'?'<small>Kaleci</small>':'',`<em>${golAs(i)}</em>`)))]);
  const is=el('button',{type:'button',className:'telKarar'+(n?' var':''),onclick:()=>telGit('oyuncular/isimler')});is.innerHTML=`<span><b>${n?`${n} oyuncunun adı yazılmamış`:'Adları düzenle'}</b>${n?'<small>Adları yaz, her yerde numara yerine ad görünsün</small>':''}</span>${ikon(IK.ileri)}`;tL.replaceChildren(sek,...(n?[is]:[]),...L,...(n?[]:[is]))}
{const e=kadroCiz;kadroCiz=function(){e();if(TEL())listeCiz()}}
const kartYol=no=>`/veri/${kimlik}/kart_${no}_${kartFoto(no)}.jpg`,adYaz=(i,v)=>{const I=$(`#takimlar .satir[data-i="${i}"] input`);I.value=v;I.dispatchEvent(new Event('change'))};
function isimCiz(){tI.replaceChildren(...[0,1].flatMap(t=>[el('h2',{textContent:`${TAD[t]} takım`}),...M.oyuncu.map((o,i)=>[o,i]).filter(([,i])=>tNo(i)===t).map(([o,i])=>{const I=el('input',{value:D.isim[o.no]||'',placeholder:`${o.no} numara`,maxLength:24,enterKeyHint:'next'});I.autocapitalize='words';I.autocomplete='off';I.setAttribute('aria-label',`${o.no} numaranın adı`);I.onchange=()=>adYaz(i,I.value);I.onkeydown=e=>{e.stopPropagation();if(e.key==='Enter'){const A=[...tI.querySelectorAll('input')],s=A[A.indexOf(I)+1];s?s.focus():I.blur()}};const g=el('img',{src:kartYol(o.no),alt:'',onerror:()=>g.style.visibility='hidden'});const l=el('label',{},g);l.insertAdjacentHTML('beforeend',forma(i));l.append(I);return l})]))}

// --- oyuncunun sayfası: fotoğraf, dört sayı, kart. Kalanı "Daha fazla" altında
const acikDf=new Set();
const df=(ad_,ic,k=ad_)=>{const d=el('details',{className:'df',open:acikDf.has(k)});d.innerHTML=`<summary><b>${ad_}</b>${ikon(IK.asagi)}</summary>`;d.append(el('div',{className:'dfIc'},...[].concat(ic)));d.ontoggle=()=>{d.open?acikDf.add(k):acikDf.delete(k)};return d};
function kisiCiz(){const S=$('#secili'),i=sec,o=M.oyuncu[i],x=ist[i],dl=S.querySelector('dl'),fo=S.querySelector('.foto'),O=[...S.querySelectorAll('.ozel')],kr=O.find(d=>d.classList.contains('kars')),an=O.find(d=>d.querySelector('.anlar')),vd=O.find(d=>d!==kr&&d!==an),[kart,karne]=S.querySelectorAll('.sira .dugme.ana');
  const r=el('img',{src:kartYol(o.no),alt:`${ad(i)} fotoğrafı`,onerror:()=>r.remove()}),h=el('div',{className:'kisi '+['beyaz','koyu'][tNo(i)]},r,el('div',{},el('h2',{textContent:ad(i)}),el('p',{textContent:`${TAD[tNo(i)]} takım${kaleciMi(i)?', kaleci':''}`}),el('b',{textContent:o.no})));
  const d4=el('dl',{className:'dort'});d4.innerHTML=[[golSay(i),'Gol'],...(asistVar()?[[asSay(i),'Asist']]:[]),[sayi(x.m/1000,1)+'<small> km</small>','Koşu'],[Math.round(x.ust)+'<small> km/s</small>','En hızlı']].map(([v,t])=>`<div><dd>${v}</dd><dt>${t}</dt></div>`).join('');
  for(const d of[an,vd,kr])d?.querySelector('h3')?.remove();const I=el('input',{value:D.isim[o.no]||'',placeholder:`${o.no} numara`,maxLength:24});I.setAttribute('aria-label','Oyuncunun adı');I.onkeydown=e=>{e.stopPropagation();if(e.key==='Enter')I.blur()};I.onchange=()=>adYaz(i,I.value);
  const yan=el('button',{type:'button',className:'df dfBas',onclick:()=>{durdur();telGit('mac');sec=bekle=i;otoSec=false;isiKur();seciliCiz();ciz()}});yan.innerHTML=`<b>Videoda yanlış kişide görünüyor</b>${ikon(IK.ileri)}`;
  S.replaceChildren(h,d4,el('div',{className:'ikiTus'},kart,...(karne?[karne]:[])),el('h3',{className:'dahaBas',textContent:'Daha fazla'}),...(an?[df('İzlemesi gereken anlar',an)]:[]),...(vd?[df('Videosu',vd)]:[]),df('Bütün sayıları',[dl]),df('Başka oyuncuyla karşılaştır',kr),...(fo?[df('Maçtan görüntüler',fo)]:[]),df('Adını değiştir',I),yan)}
{const e=seciliCiz;seciliCiz=function(){if(!TEL())return e();const k=bolum==='oyuncular';if(k&&(!telAlt||telAlt==='isimler'||sec===null)){macKadroCiz();$('#secili').replaceChildren();return}if(k&&bekle!==null)bekle=null;e();if(k){kisiCiz();telBasCiz()}kimSor()}}
{const e=macKadroCiz;macKadroCiz=function(){e();if(TEL())$('.mkSec p')?.append(el('button',{type:'button',className:'kapat',textContent:'Bırak',onclick:()=>tikla(sec)}))}}
{const e=tikla;tikla=function(i){if(!TEL()||bolum!=='oyuncular'||i===null||i===undefined)return e(i);if(telAlt&&telAlt!=='isimler'&&i!==sec){buAdres='oyuncular/'+M.oyuncu[i].no;history.replaceState(history.state,'','#'+buAdres);bolumSec(buAdres)}}}
const isAc=el('button',{type:'button',className:'telg df dfBas sagAc',onclick:()=>{$('.sag').classList.toggle('ac');isAcYaz();ciz()}}),isAcYaz=()=>isAc.setAttribute('aria-expanded',$('.sag').classList.contains('ac'));isAc.innerHTML=`<b>Isı haritası ve yeri</b>${ikon(IK.asagi)}`;$('.sag').prepend(isAc);isAcYaz();
$('#macKadro').addEventListener('click',e=>{const a=e.target.closest('a[href="#oyuncular"]');if(a&&TEL()){e.preventDefault();e.stopPropagation();const n=M.oyuncu[sec].no;telGit('oyuncular/'+n)}},true);

// --- Analiz: bütün sonuçlar tek sayfada, basınca ayrıntısı
const tS=el('div',{className:'telg telSonuc'}),tN=el('button',{type:'button',className:'telg telKarar sonra'});$('.analiz').prepend(tS);$('.analiz').append(tN);let sozOn={a:'',s:{}};
// sahanın ortalama paylaşımı uzun hesap: parça parça yapılır ki ekran donmasın
async function alanParca(sur){if(alanOrt)return true;const c=new Float32Array(AX*AY),H=harita,m=kimlik;let n=0,t=performance.now();for(let k=0;k<N;k+=FPS*2){alanHesap(k,c);n++;if(performance.now()-t>12){await new Promise(r=>setTimeout(r));if(!sur()||H!==harita||m!==kimlik)return false;t=performance.now()}}for(let i=0;i<c.length;i++)c[i]/=n;alanOrt??=c;return true}
async function sonucCiz(){const a=kimlik+JSON.stringify(D);if(sozOn.a!==a)sozOn={a,s:{}};const Z=sozOn.s,S={};tS.replaceChildren(el('ol',{},...konular().map(k=>{const b=el('button',{type:'button',onclick:()=>telGit('analiz/'+k)}),p=el('small',{textContent:Z[k]??'Hesaplanıyor'});S[k]=p;b.innerHTML=saha_k(KONU[k][2]);b.append(el('span',{},el('b',{textContent:KONU[k][0]}),p));b.insertAdjacentHTML('beforeend',ikon(IK.ileri));return el('li',{className:k==='yedi'?'ayir':''},b)})));
  const ayni=()=>sozOn.s===Z&&bolum==='analiz'&&!telAlt;for(const k of konular().sort((x,y)=>(x==='alan')-(y==='alan')))if(Z[k]===undefined){await new Promise(r=>setTimeout(r,16));if(!ayni()||k==='alan'&&!await alanParca(ayni))return;try{Z[k]=KONU[k][1]()||''}catch{Z[k]=''}S[k].textContent=Z[k]}}
function siradaki(a){const L=konular(),s=L[L.indexOf(a)+1];tN.hidden=!s;if(!s)return;tN.innerHTML=`<span><small>Sıradaki</small><b>${KONU[s][0]}</b></span>${ikon(IK.ileri)}`;tN.onclick=()=>{kaydi.delete(buAdres);buAdres='analiz/'+s;history.replaceState(history.state,'','#'+buAdres);bolumSec(buAdres);scrollTo(0,0)}}
{const e=hepsi;hepsi=function(){e();if(TEL()&&bolum==='analiz'&&!telAlt)sonucCiz()}}

// --- Maçlar sayfası: yeni maç düğmesi listenin başında
const tY=el('button',{type:'button',className:'telg telYeni',onclick:()=>$('#yeniAc').click()}),yeniYaz=()=>{const b=$('#yeniAc');tY.hidden=b.hidden;tY.innerHTML=ikon(IK.arti)+`<b>${temiz(b.textContent)}</b>`};$('#macIs').before(tY);new MutationObserver(yeniYaz).observe($('#yeniAc'),{childList:true,attributes:true,attributeFilter:['hidden']});yeniYaz();
new MutationObserver(()=>{const t=$('#kayit').textContent;if(TEL()&&t.startsWith('Kaydedilemedi'))bildir(t)}).observe($('#kayit'),{childList:true});

// --- pencereler: hepsinde üstte ad ve Kapat, altta tek ana düğme
for(const[id,t]of[['kart','Oyuncu kartı'],['yedi','Maçın 7’si'],['karne','Oyuncu karnesi'],['yeniMac','Yeni maç ekle']]){const d=$('#'+id),k=el('button',{type:'button',className:'kapat',textContent:'Kapat',onclick:()=>{if(id!=='yeniMac'||!yeni.gonder)d.close()}});d.prepend(el('header',{className:'telg penUst'},el('h2',{textContent:t}),k))}

// --- karne: resim telefonda okunmayacak kadar küçük kalıyor, aynı bilgiler burada yazı olarak durur. İndirilen yine resimdir
const tK=el('div',{className:'telg telKarne'});$('#karneC').before(tK);
function karneYaz(i){const o=M.oyuncu[i],A=uyeAnlar(i),kl=kaleciMi(i),r=el('img',{src:kartYol(o.no),alt:'',onerror:()=>r.remove()}),P=[el('div',{className:'kisi kucuk '+['beyaz','koyu'][tNo(i)]},r,el('div',{},el('h2',{textContent:ad(i)}),el('p',{textContent:[`${TAD[tNo(i)]} takım`,kl&&'kaleci',golAs(i)].filter(Boolean).join(', ')}),el('b',{textContent:o.no})))],ek=(b,h)=>{const s=el('section');s.innerHTML=`<h3>${b}</h3>${h}`;P.push(s)};
  if(kl){const e=tNo(i),gx=e?M.saha.L:0,G=golleri().filter(q=>(q.takim==='beyaz'?1:0)===e),b=G.filter(q=>boslar(Math.max(0,q.k-FPS*2),e).bos.length).length;let t=0,n=0,d=0;for(let k=basla();k<N;k+=5){const p=yer(i,k);if(!p||!p.g)continue;n++;const u=Math.abs(p.x-gx);t+=u;if(u>M.saha.cd||Math.abs(p.y-M.saha.W/2)>M.saha.cw/2)d++}
    ek('Maçı sayılarla',`<dl>${[[G.length,'Yediği gol'],[b,'Golde rakip boştaydı'],[m1(t/(n||1)),'Kaleden ortalama uzaklığı'],['%'+Math.round(100*d/(n||1)),'Ceza sahası dışında geçen süre'],[sayi(ist[i].m)+' m','Koştuğu mesafe'],[sureYaz(TI.oy[i]/FPS)+' dk','Topla görüldüğü']].map(([v,y])=>`<div><dt>${y}</dt><dd>${v}</dd></div>`).join('')}</dl>`)}
  else{const Q=olcuKur(i),iyi=[...Q].sort((a,b)=>a.sira-b.sira),gel=Q.filter(q=>!q.az).sort((a,b)=>b.sira-a.sira),I=iyi.filter(q=>q.sira<=4).slice(0,3),U=gel.filter(q=>q.sira>=9).slice(0,3);if(!I.length)I.push(iyi[0]);if(!U.length&&gel[0]&&gel[0]!==I[0])U.push(gel[0]);
    const l=(L,f)=>`<ul>${L.map(q=>`<li><b>${q[f]}</b><small>${q.ad}: ${q.yazi}, ${q.n} oyuncuda ${q.sira}.</small></li>`).join('')}</ul>`;ek('Güçlü yanı',l(I,'iyi'));if(U.length)ek('Geliştirebileceği',l(U,'gel'));
    ek('Diğer oyuncular arasındaki yeri',`<p class="ipucu">Kırmızı nokta ${temiz(ad(i))}. Sağa yakın olan daha yüksek.</p>${Q.map(q=>{const mn=Math.min(...q.D),mx=Math.max(...q.D),X=v=>(100*(v-mn)/(mx-mn||1)).toFixed(1);return`<div class="olcu"><b>${q.ad}</b><small>${q.yazi}</small><strong>${q.sira}.</strong><div>${q.D.map(v=>`<i style="left:${X(v)}%"></i>`).join('')}<i class="ben" style="left:${X(q.v)}%"></i></div></div>`}).join('')}`);
    const t=tempoKur(),ust=Math.max(...t[i].d);ek('Temposu',`${tempoSvg(i,ust,320,84)}<p class="ipucu">Beşer dakikalık bölümler. Dakikada ${Math.round(t[i].ilk)} m ile başladı, ${Math.round(t[i].son)} m ile bitirdi.</p>`);
    const z=tutKur(),R_=saha_(1-tNo(i)).map(a=>[a,100*z.cift[i][a]/(z.n[i]||1)]).sort((a,b)=>b[1]-a[1]).slice(0,3);ek('Savunmada en çok tuttukları',`<ul class="tutL">${R_.map(([a,v])=>`<li>${forma(a)}<b>${temiz(ad(a))}</b><strong>%${Math.round(v)}</strong></li>`).join('')}</ul>`)}
  const s=el('section',{},el('h3',{textContent:'İzlemesi gereken anlar'}),el('ol',{className:'anlar'},...A.map(q=>{const t=el('button',{type:'button',onclick:()=>{$('#karne').close();izleBitir();listeOynat([[q.a,q.b]],'yakin',false)}});t.innerHTML=`<time>${sn(q.k)}</time>`;t.append(el('span',{},el('b',{textContent:q.bas}),el('small',{textContent:q.yazi})));return el('li',{},t)})));if(A.length)P.push(s);P.push(el('p',{className:'ipucu',textContent:'Sayılar görüntüden hesaplandı, yaklaşıktır.'}));tK.replaceChildren(...P)}
{const e=karneAc;karneAc=async function(i){if(TEL())karneYaz(i);await e(i)}}

telefon.addEventListener('change',()=>{if(M){buAdres=location.hash.slice(1)||'mac';bolumSec(buAdres);hepsi()}});
if(M){hepsi();bolumSec(buAdres)}
// sayfanın içindeki öteki bağlantılar (Büyüt, Gol ekle gibi) da aynı geçişi kullanır
document.addEventListener('click',e=>{const a=e.target.closest?.('a[href^="#"]');if(!a||!TEL()||!M||e.defaultPrevented)return;e.preventDefault();telGit(a.hash.slice(1),a.hash==='#mac')});
