// One plan feeds the price, the cabinet list and the factory cutting list.
export const LIM={a:[3,5.4],b:[2.2,3.8]};
export function plan(o){
 const a=+o.a,b=+o.b,L=o.lay!='I',U=o.lay=='U',t=o.tall?.62:0,w=a-t,ww=Math.min(1.7,Math.max(1.1,w*.42)),snap=(x,s,e)=>{const n=Math.max(1,Math.round((e-s)/.58)),k=(e-s)/n;return s+k*(Math.min(n-1,Math.max(0,Math.floor((x-s)/k+1e-6)))+.5)},m0=L?.6:0,m1=w-(U?.6:0),sink=snap(L?(m0+m1)/2:w*.36,m0,m1),hob=L?snap((b-.6)*.5,0,b-.6):snap(w*.76,m0,m1),M=[];
 const mm=x=>Math.round(x*1000);let nb=0,nw=0;
 const base=(from,to,wall,hb,sk)=>{const n=Math.max(1,Math.round((to-from)/.58)),k=(to-from)/n;for(let i=0;i<n;i++){const x=from+k*(i+.5),big=hb!=null&&Math.abs(x-hb)<k*.5,sn=sk!=null&&Math.abs(x-sk)<k*.5,dr=big||(!sn&&i%3==1);M.push({id:'B'+ ++nb,t:dr?'drawer':'base',use:big?'Below the hob':sn?'Below the sink':dr?'Drawers':'Cupboard',wall,w:mm(k),h:760,d:560,fr:dr?(big?[360,400]:[170,270,320]):[760],sink:sn&&!dr})}};
 if(L){M.push({id:'C1',t:'corner',use:'Corner',wall:'Back wall',w:600,h:760,d:560,fr:[]});if(U)M.push({id:'C2',t:'corner',use:'Corner',wall:'Back wall',w:600,h:760,d:560,fr:[]})}
 base(L?.6:0,w-(U?.6:0),'Back wall',L?null:hob,sink);if(L)base(0,b-.6,'Left wall',hob,null);if(U)base(.6,b,'Right wall',null,null);
 const upp=(s,e,wall)=>{const n=Math.max(1,Math.round((e-s)/.5)),k=(e-s)/n;for(let i=0;i<n;i++)M.push({id:'W'+ ++nw,t:'wall',use:'Wall cabinet',wall,w:mm(k),h:740,d:320,fr:[740]})};
 const l1=sink-ww/2-.06,r0=sink+ww/2+.06;if(l1>.35)upp(0,l1,'Back wall');if(L){if(w-r0>.35)upp(r0,w,'Back wall');const e=b-.35;if(e-(hob+.47)>.35)upp(hob+.47,e,'Left wall');if(hob-.47>.4)upp(.02,hob-.47,'Left wall')}else{if(hob-.46-r0>.35)upp(r0,hob-.46,'Back wall');if(w-hob-.46>.3)upp(hob+.46,w,'Back wall')}
 if(t)M.push({id:'T1',t:'tall',use:'Tall unit with oven',wall:'Back wall',w:620,h:2100,d:560,fr:[620,480]});
 const iw=o.isl?Math.min(1.9,a*.5):0;if(iw){const n=Math.round(iw/.6),k=(iw-.04)/n;for(let i=0;i<n;i++)M.push({id:'I'+(i+1),t:'island',use:'Island cabinet',wall:'Island',w:mm(k),h:780,d:550,fr:[780]})}
 const run=w+(L?b-.6:0)+(U?b-.6:0);
 return{M,iw,run,ww,sink,hob,front:M.reduce((s,m)=>s+(m.t=='corner'?0:m.w*(m.t=='tall'?2200:m.h+(m.t=='wall'?0:100))/1e6),0),counter:run*.62+iw*.85,splash:w*.56+(L?b*.56:0)-ww*.38,handles:M.reduce((s,m)=>s+m.fr.length,0)}}
export function parts(o){const P=[],{M,iw}=plan(o),add=(cab,name,mat,q,l,w,grain)=>P.push({cab,name,mat,q,l:Math.round(l),w:Math.round(w),grain:!!grain});
 for(const m of M){const W=m.w,I=W-36,c=m.id,F=m.t=='wall'?'up':'low';add(c,'Side','c18',2,m.h,m.d);
  if(m.t=='tall'){add(c,'Top, bottom and fixed shelf','c18',5,m.d,I);add(c,'Back','c6',1,m.h-2,W-2)}
  else if(m.t=='wall'){add(c,'Top and bottom','c18',2,I,m.d);add(c,'Shelf','c18',2,I-2,m.d-20);add(c,'Back','c6',1,m.h-2,W-2)}
  else{add(c,'Bottom','c18',1,m.d,I);add(c,'Top rail','c18',2,I,100);if(m.t!='drawer'&&!m.sink)add(c,'Shelf','c18',1,m.d-30,I-2);if(!m.sink)add(c,'Back','c6',1,m.h-2,W-2)}
  if(m.t=='drawer')for(const f of m.fr){const h=f-70,bw=I-26;add(c,'Drawer side','c12',2,500,h);add(c,'Drawer front and back','c12',2,bw-24,h);add(c,'Drawer base','c6',1,498,bw-2)}
  for(const f of m.fr)add(c,m.t=='drawer'?'Drawer front':'Door',F,1,f-3,W-3,true)}
 if(iw){add('I','End panel','low',2,880,550,true);const n=M.filter(m=>m.t=='island').length;add('I','Finished back','low',n,777,(iw*1000-40)/n-3,true)}
 return P}
const SL=2440,SW=1220,K=4;
export function nest(P){const all=[];for(const p of P)for(let i=0;i<p.q;i++)all.push(p);all.sort((x,y)=>Math.max(y.l,y.w)*1e4+y.l*y.w/1e3-Math.max(x.l,x.w)*1e4-x.l*x.w/1e3);const S=[];
 const fit=(s,p)=>{let b=null;s.free.forEach((f,i)=>{for(const[l,w]of p.grain?[[p.l,p.w]]:[[p.l,p.w],[p.w,p.l]])if(l<=f.l&&w<=f.w){const sc=Math.min(f.l-l,f.w-w);if(!b||sc<b.sc)b={i,l,w,sc}}});return b};
 const put=(s,p,b)=>{const f=s.free.splice(b.i,1)[0];s.pcs.push({p,x:f.x,y:f.y,l:b.l,w:b.w});const rl=f.l-b.l-K,rw=f.w-b.w-K;if(rl*f.w>rw*f.l){if(rl>0)s.free.push({x:f.x+b.l+K,y:f.y,l:rl,w:f.w});if(rw>0)s.free.push({x:f.x,y:f.y+b.w+K,l:b.l,w:rw})}else{if(rw>0)s.free.push({x:f.x,y:f.y+b.w+K,l:f.l,w:rw});if(rl>0)s.free.push({x:f.x+b.l+K,y:f.y,l:rl,w:b.w})}};
 for(const p of all){let done=false;for(const s of S){const b=fit(s,p);if(b){put(s,p,b);done=true;break}}if(!done){const s={free:[{x:0,y:0,l:SL,w:SW}],pcs:[]};const b=fit(s,p);if(!b)throw Error('Too big: '+p.name);put(s,p,b);S.push(s)}}
 for(const s of S)s.used=s.pcs.reduce((a,c)=>a+c.l*c.w,0)/(SL*SW);return S}
export function hardware(o){const{M,handles}=plan(o);let hin=0,sl=0,leg=0,sup=0,br=0;for(const m of M){if(m.t=='drawer')sl+=m.fr.length;else hin+=m.fr.length*2;if(m.t!='wall')leg+=4;else br+=2;if(!['drawer','tall'].includes(m.t)&&!m.sink)sup+=m.t=='wall'?8:4}const eb=parts(o).filter(p=>['low','up'].includes(p.mat)).reduce((s,p)=>s+p.q*2*(p.l+p.w),0)/1000;
 return[['Soft-close hinges',hin+' pieces'],['Drawer slides, 500 mm',sl+' pairs'],['Handles',handles+' pieces'],['Adjustable legs',leg+' pieces'],['Shelf supports',sup+' pieces'],['Wall cabinet brackets',br+' pieces'],['Edge band for doors',Math.ceil(eb*1.1)+' metres']].filter(r=>!/^0 /.test(r[1]))}
// ---- words to kitchen: English, Malayalam and Malayalam typed in English letters
const NW=[['പതിനൊന്ന',11],['പന്ത്രണ്ട',12],['പതിമൂന്ന',13],['പതിനാല',14],['പതിനഞ്ച',15],['പതിനാറ',16],['പതിനേഴ',17],['പതിനെട്ട',18],['ഒന്നര',1.5],['രണ്ടര',2.5],['മൂന്നര',3.5],['നാലര',4.5],['അഞ്ചര',5.5],['ഒന്ന',1],['ഒരു',1],['രണ്ട',2],['മൂന്ന',3],['നാല',4],['അഞ്ച',5],['ആറ',6],['ഏഴ',7],['എട്ട',8],['ഒമ്പത',9],['ഒൻപത',9],['പത്ത',10]],
 NE=[['eleven|pathinonnu',11],['twelve|panthrandu',12],['thirteen',13],['fourteen',14],['fifteen',15],['sixteen',16],['one and (?:a )?half|onnara',1.5],['two and (?:a )?half|randara',2.5],['three and (?:a )?half|moonnara',3.5],['one|onnu|oru',1],['two|randu',2],['three|moonnu',3],['four|naalu',4],['five|anchu',5],['six|aaru',6],['seven|ezhu',7],['eight|ettu',8],['nine|onpathu',9],['ten|pathu',10]];
const CW=[['w6a4329','walnut|dark wood|വാൽനട്ട'],['wa8703f','teak|thekku|തേക്ക'],['wc79a63','light wood|oak|wood(?:en)?|മരത്തിന്റെ|മരം|വുഡ|ഓക്ക'],['#8fa392','sage|light green|ഇളം ?പച്ച'],['#2f5148','(?:dark |bottle )?green|pacha|പച്ച'],['#27394f','(?:dark |navy |ink )?blue|neela|നീല|ബ്ലൂ'],['#7d2f2a','red|maroon|chuvappu|ചുവ|ചുമ'],['#d6b46a','yellow|mustard|manja|മഞ്ഞ'],['#2b2c2f','black|charcoal|karuppu|karutha|കറു'],['#c9c3b6','gr[ea]y|stone|beige|ഗ്രേ|ചാര'],['#f1ede4','white|ivory|cream|vella|വെള്ള|വൈറ്റ|ക്രീം']];
export function hear(txt){let s=' '+txt.toLowerCase().replace(/[൦-൯]/g,d=>d.charCodeAt(0)-0xd66).replace(/(\d),(?=\d)/g,'$1')+' ',o={},said=[];
 for(const[k,v]of NW)s=s.replace(new RegExp(k+'[്ുി]?','g'),' '+v+' ');for(const[k,v]of NE)s=s.replace(new RegExp('\\b(?:'+k+')\\b','g'),v);s=s.replace(/\s+/g,' ');
 const N='(\\d+(?:\\.\\d+)?)\\s*';let bud=0,m;if(m=s.match(new RegExp(N+'(?:lakhs?|lacs?|laksham|lakham|ലക്ഷ|ലാക്)')))bud+=m[1]*1e5;if(m=s.match(new RegExp(N+'(?:thousand|aayiram|ayiram|ആയിര|k\\b)')))bud+=m[1]*1e3;if(!bud&&(m=s.match(/(?:₹|rs\.?|rupees)?\s*(\d{5,7})\b/)))bud=+m[1];
 const D=[];let z;const re=new RegExp(N+"(feet|foot|ft|'|adi\\b|അടി|ടി|metres?|meters?|mtr|m\\b|മീറ്റ)",'g');if(m=s.match(new RegExp(N+'(?:x|×|by|\\*)\\s*'+N+"(m\\b|met|മീ)?"))){const f=m[3]||(+m[1]<7)?1:.3048;D.push(m[1]*f,m[2]*f)}else while(z=re.exec(s))D.push(z[1]*(/^m|മീ/.test(z[2])?1:.3048));
 const has=r=>new RegExp(r).test(s);if(has('\\bu[ -]?(?:shape|kitchen|aakrithi)|യു ?(?:ഷേ|ആ)'))o.lay='U';else if(has('\\bl[ -]?(?:shape|kitchen|aakrithi)|എൽ ?(?:ഷേ|ആ)'))o.lay='L';else if(has('straight|single wall|one wall|നേരെ|സ്ട്രെയ'))o.lay='I';else if(D.length>1)o.lay='L';
 ['a','b'].forEach((k,i)=>{if(D[i]){const v=Math.round(D[i]*100)/100,c=Math.min(LIM[k][1],Math.max(LIM[k][0],v));o[k]=c;const n=k=='a'?'Back wall ':'Side wall ';if(k=='b'&&o.lay=='I')return;said.push(n+(c*3.2808).toFixed(1)+' ft'+(Math.abs(c-v)>.05?` (this sample goes from ${(LIM[k][0]*3.2808).toFixed(1)} to ${(LIM[k][1]*3.2808).toFixed(1)} ft)`:''))}});
 if(o.lay)said.push({I:'Straight',L:'L shape',U:'U shape'}[o.lay]);
 const take=(k,r,v,n)=>{const x=new RegExp(r);if(o[k]==null&&x.test(s)){o[k]=v;said.push(n);s=s.replace(x,' ')}};
 take('ct','(?:gr[ea]y|ഗ്രേ|ചാര\\S*) ?(?:granite|ഗ്രാന\\S*)','grey','Grey granite');take('ct','(?:(?:black|karutha|karuppu|കറു\\S*) ?)?(?:granite|ഗ്രാന\\S*)','black','Black granite');take('ct','(?:(?:white|vella|വെള്ള|വൈറ്റ\\S*) ?)?(?:quartz|marble|ക്വാർ\\S*|മാർബ\\S*)','marble','White quartz');take('ct','(?:wood(?:en)?|teak) (?:counter\\S*|top)','teak','Solid wood counter');
 take('fin','laminate|lamination|mica|ലാമിന\\S*|മൈക്ക\\S*','lam','Laminate');take('fin','acr[yi]lic|glossy|അക്രി\\S*','acr','Acrylic');take('fin','\\bpu\\b|paint\\S*|പെയിന്റ\\S*|പിയു','pu','PU paint');
 const no='(?:no|without|not?) ',nm=' ?(?:venda|illathe|വേണ്ട|ഇല്ലാ\\S*)';take('hd','(?:no|without) handles?|handles? ?(?:venda|illathe)|ഹാൻഡിൽ ?(?:വേണ്ട|ഇല്ലാ\\S*)','edge','Edge handles');
 for(const[k,r,n]of[['isl','island|ഐലൻ\\S*|ഐലന്റ\\S*','Island'],['tall','oven|tall unit|ഓവ[നൻ]\\S*','Oven unit']]){if(new RegExp(no+'(?:an? )?(?:'+r+')|(?:'+r+')'+nm).test(s)){o[k]=0;said.push('No '+n.toLowerCase())}else if(has(r)){o[k]=1;said.push(n)}}
 const C=[];let q=s;for(const[v,r]of CW){const x=new RegExp(`(?:^|[^a-z])(?:${r})`,'g');q=q.replace(x,(a,i)=>{C.push([i,v]);return'~'.repeat(a.length)})}C.sort((x,y)=>x[0]-y[0]);
 const PQ=[];s.replace(/lower|bottom|base|below|down|thaazhe|thazhe|താഴ|(upper|\bup\b|wall cab|above|top|mukalil|മുകള)/g,(a,u,i)=>{PQ.push([i,u?'up':'low'])});
 const cols=C.map(c=>c[1]);if(cols.length){if(cols.length>1){const f=PQ[0]&&PQ[0][1]=='up';o.low=cols[f?1:0];o.up=cols[f?0:1]}else if(PQ.length)o[PQ[0][1]]=cols[0];else{o.low=cols[0];o.up='#f1ede4'}}
 return{o,bud,said}}
