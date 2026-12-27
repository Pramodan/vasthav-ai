import json,os
from txt import C,T
for k,v in C.items(): assert len(v)==6,k
for k,v in T.items(): assert len(v)==6 and all(len(x)==7 for x in v),k
PAL={'solar':('#0f2a43','#ffc83d','#f3f7fa'),'clinic':('#0b4a46','#ff9d7a','#f1f8f6'),'stay':('#1f3d2b','#f2b84b','#f5f7ef'),'build':('#3a2a24','#e2a06f','#f8f4f0')}
SC={
'solar':'<circle cx="470" cy="110" r="58" fill="var(--b)"/><path d="M60 330 300 170 540 330V460H60z" fill="#fff" opacity=".12"/><g transform="translate(150 215) skewX(-24)"><g fill="#2f6aa3" stroke="#9cc6ea" stroke-width="3"><path d="M90 0h70v46H90zM166 0h70v46h-70zM242 0h70v46h-70zM90 52h70v46H90zM166 52h70v46h-70zM242 52h70v46h-70z"/></g></g><path d="M130 460V370h70v90M260 370h110v55H260z" fill="var(--b)" opacity=".85"/>',
'clinic':'<rect x="110" y="120" width="380" height="340" rx="24" fill="#fff" opacity=".12"/><path d="M270 160h60v55h55v60h-55v55h-60v-55h-55v-60h55z" fill="var(--b)"/><path d="M40 400h120l28-60 40 110 36-80 20 30h276" fill="none" stroke="#fff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>',
'stay':'<circle cx="190" cy="150" r="52" fill="var(--b)"/><path d="M470 460C462 380 470 300 492 236" stroke="#fff" stroke-opacity=".45" stroke-width="12" fill="none"/><path d="M492 236c-40-34-84-26-104 8 40-14 74-10 104-8zm0 0c-22-50-66-62-96-44 42 6 72 22 96 44zm0 0c34-38 78-34 100-6-40-8-72-2-100 6zm0 0c40 0 70 26 74 62-24-32-48-50-74-62zm0 0c-36 8-56 38-54 70 14-34 32-54 54-70z" fill="#fff" fill-opacity=".45"/><path d="M0 460C120 360 220 400 320 370s180 20 280 0v90z" fill="#fff" opacity=".2"/><path d="M210 350 300 280l90 70v110H210z" fill="var(--b)"/><path d="M275 460v-62h50v62z" fill="var(--a)"/><path d="M110 460v-70m0-60 42 80H68z" stroke="var(--b)" stroke-width="6" fill="var(--b)" opacity=".7"/>',
'build':'<path d="M70 110h460v350H70z" fill="#fff" opacity=".1"/><path d="M110 150h150v170H110zM290 150h200v70H290zM290 236h95v84h-95zM401 236h89v84h-89z" fill="var(--b)"/><path d="M110 345h380v26H110z" fill="#fff" opacity=".85"/><path d="M130 371v89m340-89v89M400 60v60m-30 0h60" stroke="#fff" stroke-width="8" stroke-linecap="round"/>'}
F=['Anek+Latin','Anek+Malayalam','Anek+Devanagari','Anek+Tamil','Anek+Telugu','Anek+Kannada']
H='''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Sample site by Doondo</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?'''+'&'.join('family='+f+':wght@400;600;800' for f in F)+'''&display=swap" rel="stylesheet">
<style>:root{--a:@A;--b:@B;--c:@C}*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font:18px/1.6 "Anek Latin","Anek Malayalam","Anek Devanagari","Anek Tamil","Anek Telugu","Anek Kannada",system-ui,sans-serif;color:var(--a);background:var(--c)}
.w{max-width:1120px;margin:auto;padding:0 22px}.bar{background:#111;color:#fff;font-size:15px;position:sticky;top:0;z-index:5}.bar .w{display:flex;gap:14px;align-items:center;flex-wrap:wrap;padding-block:8px}.bar span{flex:1 1 170px}.bar a{color:#fff;font-weight:600}
select{font:inherit;padding:6px 10px;min-height:40px;border-radius:8px;border:1px solid #777;background:#222;color:#fff}
.hero{background:var(--a);color:#fff;overflow:hidden}.hero .w{display:grid;grid-template-columns:1.1fr .9fr;gap:30px;align-items:end;min-height:min(78vh,640px)}.hero .x{padding:64px 0}.nm{font-weight:600;font-size:21px;color:var(--b);margin:0 0 26px;overflow-wrap:anywhere}
h1{font-size:clamp(38px,6.2vw,74px);line-height:1.12;font-weight:800;margin:0 0 20px;text-wrap:balance}.hero p.s{font-size:20px;max-width:32em;margin:0 0 30px;opacity:.92}.hero svg{width:100%;display:block;align-self:end}
.btn{display:inline-block;background:var(--b);color:#1a1a1a;font-weight:600;padding:13px 26px;border-radius:10px;text-decoration:none}a:focus-visible,select:focus-visible{outline:3px solid #4aa3ff;outline-offset:3px}
section{padding:72px 0}h2{font-size:clamp(28px,4vw,44px);line-height:1.2;font-weight:800;margin:0 0 30px}
.sv{list-style:none;margin:0;padding:0}.sv li{font-size:clamp(22px,3vw,32px);font-weight:600;padding:18px 0;border-top:2px solid color-mix(in srgb,var(--a) 22%,transparent)}.sv li:last-child{border-bottom:2px solid color-mix(in srgb,var(--a) 22%,transparent)}
.ph{display:grid;grid-template-columns:2fr 1fr 1fr;gap:14px}.ph div{min-height:230px;border-radius:14px;background:color-mix(in srgb,var(--a) 14%,var(--c));display:grid;place-items:center;text-align:center;padding:14px;font-size:16px}
.of{background:#111;color:#fff}.of .w{display:grid;grid-template-columns:1fr 1fr;gap:40px}.pr{font-size:clamp(52px,8vw,92px);line-height:1;font-weight:800;color:var(--b);margin:0 0 8px}.of ul{margin:0;padding-left:1.1em}.of li{margin:0 0 12px}footer{background:#111;color:#bbb;font-size:15px;padding:0 0 34px}footer a{color:#fff}
@media(max-width:760px){.hero .w,.of .w{grid-template-columns:1fr}.hero .x{padding:44px 0 0}.ph{grid-template-columns:1fr 1fr}.ph div:first-child{grid-column:1/-1}section{padding:52px 0}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}</style></head><body>
<div class="bar"><div class="w"><span data-t="sample"></span><a href="#offer" data-t="see"></a><select id="l"></select></div></div>
<header class="hero"><div class="w"><div class="x"><p class="nm" id="n"></p><h1 id="h"></h1><p class="s" id="s"></p><a class="btn" href="#find" data-t="call"></a></div><svg viewBox="0 0 600 460" aria-hidden="true">@S</svg></div></header>
<main><section><div class="w"><h2 data-t="serv"></h2><ul class="sv" id="v"></ul></div></section>
<section style="padding-top:0"><div class="w"><h2 data-t="pics"></h2><div class="ph"><div data-t="pic"></div><div data-t="pic"></div><div data-t="pic"></div></div></div></section>
<section id="find" style="padding-top:0"><div class="w"><h2 data-t="find"></h2><p data-t="addr"></p></div></section>
<section class="of" id="offer"><div class="w"><div><h2 data-t="own"></h2><p class="pr">₹9,999</p><p data-t="once"></p></div><div><ul><li data-t="o4"></li><li data-t="o3"></li><li data-t="o1"></li><li data-t="o2"></li><li data-t="o5"></li></ul><p><a class="btn" id="m" data-t="want"></a></p></div></div></section></main>
<footer><div class="w">Doondo · <a href="mailto:hello@doondo.co.in">hello@doondo.co.in</a></div></footer>
<script>const C=@J,T=@T,K=['en','ml','hi','ta','te','kn'],N=['English','മലയാളം','हिन्दी','தமிழ்','తెలుగు','ಕನ್ನಡ'],$=i=>document.getElementById(i),q=new URLSearchParams(location.search),co=(q.get('co')||'').trim().slice(0,60);
const sel=$('l');N.forEach((n,i)=>sel.add(new Option(n,i)));let i=Math.max(0,K.indexOf(q.get('lang')||'en'));
function d(){const t=T[i],nm=co||t[0];document.documentElement.lang=K[i];document.title=nm;sel.value=i;sel.setAttribute('aria-label',C.lang[i]);document.querySelectorAll('[data-t]').forEach(e=>e.textContent=C[e.dataset.t][i]);$('n').textContent=nm;$('h').textContent=t[1];$('s').textContent=t[2];$('v').replaceChildren(...t.slice(3).map(x=>{const l=document.createElement('li');l.textContent=x;return l}));
$('m').href='mailto:hello@doondo.co.in?subject='+encodeURIComponent('Website for '+nm)+'&body='+encodeURIComponent('Hello Doondo,\\n\\nWe would like this website for '+nm+'.\\n')}
sel.onchange=()=>{i=+sel.value;d()};d()</script></body></html>'''
for k in T:
    a,b,c=PAL[k];os.makedirs('public/'+k,exist_ok=True)
    h=H.replace('@A',a).replace('@B',b).replace('@C',c).replace('@S',SC[k]).replace('@J',json.dumps(C,ensure_ascii=False)).replace('@T',json.dumps(T[k],ensure_ascii=False))
    open(f'public/{k}/index.html','w',encoding='utf8').write(h)
open('public/index.html','w').write('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Doondo sample sites</title><meta http-equiv="refresh" content="0;url=/solar/"><a href="/solar/">Sample site</a>')
open('public/_headers','w').write('/*\n  X-Robots-Tag: noindex\n')
