import * as T from './three.min.js';
const V=T.Vector3,rnd=(s=>()=>(s=Math.imul(s^s>>>15,2246822519)^Math.imul(s^s>>>13,3266489917),((s^=s>>>16)>>>0)/4294967296))(7);
const LOOK={lamp:{bg:'#120703',wall:'#8a3716',warm:'#ffae4a',floor:'#0d0502',gold:'#d99a3a'},candle:{bg:'#060b18',wall:'#3a5796',warm:'#ffcf8a',floor:'#04070f',gold:'#d9ae62'},lantern:{bg:'#02120f',wall:'#14705c',warm:'#ffc062',floor:'#010b09',gold:'#d6a243'}};
const lathe=(p,n=64)=>new T.LatheGeometry(new T.SplineCurve(p.map(([x,y])=>new T.Vector2(x,y))).getPoints(p.length*7),n);
const sharp=(p,n=64)=>new T.LatheGeometry(p.map(([x,y])=>new T.Vector2(x,y)),n);
export function start(canvas,kind){
 const L=LOOK[kind],R=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.05;R.setPixelRatio(Math.min(devicePixelRatio,innerWidth<700?1.75:1.6));
 const S=new T.Scene();S.background=new T.Color(L.bg);S.fog=new T.Fog(L.bg,kind=='lamp'?10:13,kind=='lamp'?24:30);const cam=new T.PerspectiveCamera(32,1,.1,60);
 // warm room for the brass to reflect
 const E=new T.Scene();E.background=new T.Color('#0b0502');const pan=(x,y,z,w,h,c,i)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i),side:2}));m.position.set(x,y,z);m.lookAt(0,0,0);E.add(m)};
 pan(-6,3,3,2,7,'#ffd9a0',9);pan(6,2,2,1.2,6,'#ffb765',6);pan(0,7,1,7,2,'#ffe7c4',5);pan(0,1,-7,12,2.4,'#ff8a2a',2.2);pan(3,1,8,1,4,'#fff0d8',4);pan(-3,-5,2,8,3,'#5a1c06',1.2);pan(0,-6,3,14,9,'#d07a2c',1.5);pan(-7,-1,0,1,9,'#ffc27a',3);pan(7,-2,-1,1,7,'#ff9d4a',2.4);
 const pm=new T.PMREMGenerator(R);S.environment=pm.fromScene(E,.035).texture;
 const brass=new T.MeshStandardMaterial({color:L.gold,metalness:1,roughness:.24,envMapIntensity:.22}),dull=new T.MeshStandardMaterial({color:L.gold,metalness:1,roughness:.42,envMapIntensity:.18}),wax=new T.MeshStandardMaterial({color:'#f4e6cd',roughness:.55,emissive:'#ff9a3c',emissiveIntensity:0,envMapIntensity:.25});
 const G=new T.Group(),FL=[];S.add(G);const add=(g,m,x=0,y=0,z=0,s=1)=>{const o=new T.Mesh(g,m);o.position.set(x,y,z);o.scale.setScalar(s);G.add(o);return o};
 const flame=(x,y,z,s,t)=>FL.push([x,y,z,s,t,rnd()*9]);
 const inst=(g,m,L)=>{const o=new T.InstancedMesh(g,m,L.length),d=new T.Object3D();L.forEach(([x,y,z,s=1,ry=0,rx=0,rz=0],i)=>{d.position.set(x,y,z);d.scale.setScalar(s);d.rotation.set(rx,ry,rz);d.updateMatrix();o.setMatrixAt(i,d.matrix)});o.frustumCulled=false;G.add(o);return o};
 let topY=3.35;
 if(kind=='lamp'){
  add(sharp([[0,0],[1.02,0],[1.05,.05],[1.02,.1],[.97,.12],[.95,.17],[.8,.2]]),brass);
  add(lathe([[.86,.17],[.8,.24],[.55,.32],[.32,.42],[.2,.56],[.16,.68]]),brass);
  const ring=(y,r,h=.035)=>{const g=new T.TorusGeometry(r,h,14,56);g.rotateX(Math.PI/2);add(g,brass,0,y)};
  ring(.24,.8,.03);ring(.68,.2,.05);ring(.77,.15,.03);
  add(lathe([[.1,.76],[.2,.86],[.255,.98],[.2,1.1],[.1,1.18]]),brass);ring(1.19,.17,.04);ring(1.26,.12,.025);
  add(lathe([[.09,1.25],[.13,1.36],[.155,1.52],[.12,1.7],[.085,1.8]]),brass);ring(1.82,.16,.04);ring(1.89,.11,.025);
  add(lathe([[.08,1.88],[.17,1.95],[.2,2.03],[.15,2.12],[.09,2.18]]),brass);ring(2.19,.15,.035);
  add(lathe([[.1,2.2],[.34,2.24],[.68,2.32],[.9,2.44],[.985,2.55]]),brass);add(sharp([[.985,2.55],[1.02,2.575],[1.02,2.6],[.96,2.605],[.9,2.52],[.6,2.45],[.1,2.43]]),brass);
  const oil=new T.Mesh(new T.CircleGeometry(.9,48),new T.MeshStandardMaterial({color:'#5b2a05',metalness:.2,roughness:.05,envMapIntensity:1}));oil.rotation.x=-Math.PI/2;oil.position.y=2.53;G.add(oil);
  add(lathe([[.09,2.44],[.1,2.58],[.17,2.68],[.12,2.78],[.07,2.85],[.13,2.92],[.17,2.99]]),brass);add(lathe([[.17,2.99],[.2,3.03],[.13,3.12],[.07,3.2],[.09,3.27],[.035,3.38],[.0,3.46]]),brass);
  const wick=new T.MeshStandardMaterial({color:'#e9dcc0',roughness:1});for(let i=0;i<5;i++){const a=Math.PI/2+i*Math.PI*2/5,x=Math.cos(a),z=Math.sin(a);const w=add(new T.CylinderGeometry(.02,.028,.3,8),wick,x*.86,2.6,z*.86);w.rotation.set(z*1.1,0,-x*1.1);flame(x*.99,2.66,z*.99,.36,i*.32)}
  const cup=sharp([[0,-.1],[.04,-.1],[.09,-.05],[.15,.03],[.165,.05],[.13,.05],[0,.02]],18),P=[];for(let r=0;r<13;r++)for(let c=-13;c<=13;c++){const x=c*.62+(r%2?.31:0),y=.42+r*.5;P.push([x,y,-3.2]);flame(x,y+.06,-3.1,.2,1.7+Math.hypot(x,y-2.6)*.42+rnd()*.35)}
  inst(cup,dull,P);const wood=new T.MeshStandardMaterial({color:'#3a1608',roughness:.6,envMapIntensity:.25});for(let r=0;r<13;r++){add(new T.BoxGeometry(19,.05,.34),wood,0,.29+r*.5,-3.3)}
 }
 if(kind=='candle'){
  add(sharp([[0,0],[1,0],[1.03,.05],[1,.1],[.84,.13]]),brass);add(lathe([[.86,.12],[.6,.2],[.26,.32],[.12,.52],[.1,.72],[.22,.84],[.12,.96],[.2,1.06],[.7,1.14],[1.25,1.22]]),brass);add(sharp([[1.25,1.22],[1.31,1.25],[1.31,1.29],[1.2,1.3],[0,1.28]]),brass);
  const c=(x,z,r,h,t,y=1.29,s=.34)=>{add(sharp([[0,0],[r,0],[r,h-.05],[r*.96,h],[r*.82,h+.015],[r*.7,h-.05],[0,h-.07]],40),wax,x,y,z);add(new T.CylinderGeometry(.012,.014,.12,6),new T.MeshBasicMaterial({color:'#1c0f06'}),x,y+h-.02,z);flame(x,y+h+.05,z,s,t)};
  c(0,0,.27,1.75,.7);c(-.68,.12,.23,1.15,0);c(.68,.12,.23,1.3,.35);c(-.3,.66,.17,.62,1);c(.34,.68,.17,.5,1.2);topY=3.2;
  const g=sharp([[0,0],[.13,0],[.13,.96],[.1,1],[0,.93]],18),P=[];for(let r=0;r<7;r++)for(let k=-12;k<=12;k++){const x=k*.62+(r%2?.3:0)+(rnd()-.5)*.14,z=-1.9-r*.42,y=.0+r*.5,s=.55+rnd()*.7;if(Math.abs(x)<1.1&&r<1)continue;P.push([x,y,z,s]);flame(x,y+s*.97+.03,z,.19,1.8+Math.hypot(x,y-2)*.4+rnd()*.4)}
  const wx2=wax.clone();S.userData.w2=wx2;inst(g,wx2,P);const st=new T.MeshStandardMaterial({color:'#16233f',roughness:.8,envMapIntensity:.3});for(let r=1;r<7;r++)add(new T.BoxGeometry(18,.5,.42),st,0,r*.5-.25,-1.9-r*.42);
 }
 if(kind=='lantern'){
  const glass=new T.MeshStandardMaterial({color:'#ffb84d',emissive:'#ff9a2a',emissiveIntensity:0,transparent:true,opacity:.62,roughness:.2,side:2,envMapIntensity:.2,depthWrite:false});S.userData.glass=glass;
  const mk=(X,Y,Z,s,full,t)=>{const o=new T.Group();o.position.set(X,Y,Z);o.scale.setScalar(s);G.add(o);const a=(g,m,y=0)=>{const q=new T.Mesh(g,m);q.position.y=y;o.add(q);return q},n=8;
   a(lathe([[.0,1.95],[.05,1.86],[.12,1.74],[.42,1.55],[.62,1.32],[.7,1.12]],full?64:16),brass);a(new T.CylinderGeometry(.76,.76,.08,n),brass,1.08);a(new T.CylinderGeometry(.66,.54,1.42,n,1,true),glass,.34);a(new T.CylinderGeometry(.62,.62,.08,n),brass,-.4);a(lathe([[.56,-.44],[.46,-.6],[.2,-.76],[.08,-.86],[.1,-.93],[0,-1.05]],full?48:12),brass);
   const h=new T.Mesh(new T.TorusGeometry(.12,.025,10,28),brass);h.position.y=2.06;o.add(h);const st=new T.Mesh(new T.CylinderGeometry(.012,.012,12,5),dull);st.position.y=8.15;o.add(st);
   for(let i=0;i<n;i++){const A=(i+.0)*Math.PI*2/n,p=new T.Mesh(new T.BoxGeometry(.045,1.46,.045),brass);p.position.set(Math.sin(A)*.605,.34,Math.cos(A)*.605);p.rotation.set(Math.cos(A)*.085,0,-Math.sin(A)*.085);o.add(p);
    if(full){const B=A+Math.PI/n;for(let k=0;k<3;k++){const y=-.1+k*.46,r=(.54+(y+.37)/1.42*.12)*Math.cos(Math.PI/n)+.006,sh=new T.Shape(),q=.17;for(let j=0;j<16;j++){const w=j*Math.PI/8,u=j%2?q*.5:q;sh[j?'lineTo':'moveTo'](Math.cos(w)*u,Math.sin(w)*u)}const ho=new T.Path();ho.absarc(0,0,q*.3,0,7);sh.holes.push(ho);const m=new T.Mesh(new T.ShapeGeometry(sh,8),dull);m.material.side=2;m.position.set(Math.sin(B)*r,y,Math.cos(B)*r);m.rotation.y=B;o.add(m)}}}
   flame(X,Y-.18*s,Z,full?.62:.42*s*1.5,t)};
  mk(0,1.55,0,1,true,0);topY=3.4;for(let i=0;i<26;i++){const sd=i%2?1:-1,x=sd*(1.5+rnd()*5.4),z=-1.2-rnd()*5,y=1.3+rnd()*3.6;mk(x,y,z,.3+rnd()*.28,false,1.3+Math.abs(x)*.33+rnd()*.5)}
 }
 // flames: one draw call, each a soft teardrop with a halo
 const q=new T.PlaneGeometry(1,1),fg=new T.InstancedBufferGeometry();fg.index=q.index;fg.attributes.position=q.attributes.position;fg.attributes.uv=q.attributes.uv;fg.setAttribute('o',new T.InstancedBufferAttribute(new Float32Array(FL.flatMap(f=>f.slice(0,3))),3));fg.setAttribute('p',new T.InstancedBufferAttribute(new Float32Array(FL.flatMap(f=>f.slice(3))),3));fg.instanceCount=FL.length;
 const U={t:{value:0},lit:{value:-1},w:{value:new T.Color(L.warm)},mir:{value:1}};
 const fm=m=>new T.ShaderMaterial({uniforms:{...U,mir:{value:m}},transparent:true,depthWrite:false,blending:T.AdditiveBlending,vertexShader:`attribute vec3 o,p;uniform float lit,t,mir;varying vec2 v;varying float a,h;void main(){v=uv*2.-1.;a=smoothstep(p.y,p.y+.45,lit);h=p.z;float pop=a*(1.+.35*exp(-3.*max(lit-p.y,0.)));vec4 m=modelViewMatrix*vec4(o.x,o.y+p.x*.42,o.z,1.);m.xyz+=vec3(position.x,position.y*mir,.0)*p.x*3.8*pop;m.z+=.06;gl_Position=projectionMatrix*m;}`,fragmentShader:`uniform float t;uniform vec3 w;varying vec2 v;varying float a,h;void main(){vec2 p=v*1.9;float y=p.y+.5;p.x+=sin(t*5.+h*7.+y*3.)*.035*max(y,0.)+sin(t*9.3+h*3.)*.02*max(y,0.);float k=1.+.07*sin(t*11.+h*5.)+.05*sin(t*17.3+h);y/=k;float wd=.17*sqrt(max(y+.02,0.))*pow(max(1.-y/1.15,0.),.72)*1.75;float f=smoothstep(wd,wd*.25,abs(p.x))*step(-.02,y)*step(y,1.15);float c=smoothstep(wd*.62,0.,abs(p.x))*smoothstep(.95,.1,y);float d=length(v*vec2(1.,.92)+vec2(0.,.06));float g=pow(max(1.-d,0.),2.6);vec3 col=mix(vec3(1.,.36,.05),vec3(1.,.78,.32),c)*f*1.5+vec3(1.,.95,.75)*c*f*1.3+vec3(.15,.3,1.)*smoothstep(.16,0.,y)*f*.6+w*g*.72;gl_FragColor=vec4(col*a,1.);}`});
 const F=new T.Mesh(fg,fm(1));F.frustumCulled=false;F.renderOrder=5;S.add(F);
 // wall that warms as the light spreads
 const wall=new T.Mesh(new T.PlaneGeometry(40,18),new T.ShaderMaterial({uniforms:{...U,b:{value:new T.Color(L.bg)},c:{value:new T.Color(L.wall)}},vertexShader:'varying vec2 v;void main(){v=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`uniform vec3 b,c;uniform float lit,t;varying vec2 v;void main(){float d=length(v+vec2(0.,${kind=='lantern'?'1.':'3.5'}));float r=smoothstep(d*.4+1.2,d*.4+3.6,lit);float n=.96+.04*sin(t*2.1);vec3 k=b+c*(r*n*1.05*exp(-d*.12)+.05*smoothstep(8.,0.,d));gl_FragColor=vec4(k,1.);}`}));wall.position.set(0,6.5,kind=='lamp'?-3.6:kind=='candle'?-5.2:-7);S.add(wall);
 // polished floor
 const M=G.clone();M.scale.y=-1;const F2=new T.Mesh(fg,fm(-1));F2.scale.y=-1;F2.frustumCulled=false;F2.renderOrder=2;S.add(M);S.add(F2);const fl=new T.Mesh(new T.PlaneGeometry(60,30),new T.MeshBasicMaterial({color:L.floor,transparent:true,opacity:kind=='lamp'?.8:.72}));fl.rotation.x=-Math.PI/2;fl.position.set(0,-.004,8);fl.renderOrder=3;S.add(fl);
 // jasmine and marigold strings across the top, placed from the size of the view
 const top=new T.Group();S.add(top);const bud=lathe([[0,-.05],[.018,-.035],[.03,0],[.026,.035],[.0,.065]],8),pet=new T.MeshStandardMaterial({color:'#fff8ea',roughness:.6,emissive:'#ffcf92',emissiveIntensity:.03,envMapIntensity:.5}),mar=new T.MeshStandardMaterial({color:kind=='candle'?'#f7d8d4':'#ff8a12',roughness:.8,emissive:kind=='candle'?'#8a3a30':'#a83200',emissiveIntensity:.05,envMapIntensity:.5}),lf=new T.MeshStandardMaterial({color:'#2f6a2c',roughness:.7,envMapIntensity:.5,side:2});
 const ruf=(()=>{const g=new T.IcosahedronGeometry(.1,3),p=g.attributes.position,v=new V;for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const n=v.clone().normalize(),k=.82+.2*Math.abs(Math.sin(n.x*19)*Math.sin(n.y*17+1)*Math.sin(n.z*23+2))**.35;v.copy(n).multiplyScalar(.1*k);p.setXYZ(i,v.x,v.y,v.z)}g.computeVertexNormals();return g})();
 function strings(W){while(top.children.length)top.remove(top.children[0]);if(kind=='lantern')return;const n=2*Math.round(Math.max(0,W-1.6)/5)+1,A=[],B=[],C=[],w=(W-.6)/n;const str=(f,len)=>{const N=Math.round(len/.034);for(let i=0;i<=N;i++){const [x,y]=f(i/N);for(let k=0;k<3;k++){const a=i*1.9+k*2.1;A.push([x+Math.cos(a)*.034,y+(rnd()-.5)*.02,Math.sin(a)*.034,.95+rnd()*.35,rnd()*6,Math.sin(a)*1.1,-Math.cos(a)*1.1])}}};
  for(let i=0;i<n;i++){const x0=-W/2+.3+i*w,s=.42;str(u=>[x0+u*w,-s*4*u*(1-u)+.02],w*1.15);str(u=>[x0+u*w,-s*2.3*4*u*(1-u)*.75+.02],w*1.45)}
  for(let i=0;i<=n;i++){const x=-W/2+.3+i*w,l=.95+(i%2)*.35;str(u=>[x,-u*l],l);for(let k=0;k<3;k++)B.push([x,-l-.07-k*.15,0,.95-k*.14,rnd()*6]);B.push([x,-.02,.04,1.5,rnd()*6]);for(let k=0;k<4;k++)C.push([x+Math.cos(k*1.6+.8)*.15,-.02+Math.sin(k*1.6+.8)*.12,-.02,1,0,0,k*1.6+.8-Math.PI/2])}
  const ls=new T.Shape();ls.moveTo(0,-.1);ls.quadraticCurveTo(.075,0,0,.17);ls.quadraticCurveTo(-.075,0,0,-.1);const g0=G;const put=(g,m,l)=>{const o=inst(g,m,l);G.remove(o);top.add(o)};put(bud,pet,A);put(ruf,mar,B);put(new T.ShapeGeometry(ls,6),lf,C)}
 // falling petals
 const PN=46,pg=new T.InstancedMesh((()=>{const s=new T.Shape();s.moveTo(0,-.05);s.bezierCurveTo(.05,-.03,.05,.04,0,.06);s.bezierCurveTo(-.05,.04,-.05,-.03,0,-.05);return new T.ShapeGeometry(s,5)})(),new T.MeshBasicMaterial({color:kind=='lantern'?'#ffd58a':'#ffe9c8',side:2,transparent:true,opacity:0}),PN);pg.frustumCulled=false;S.add(pg);const PP=[...Array(PN)].map(()=>[(rnd()-.5)*7,rnd()*6,rnd()*3-1,rnd()*6,.25+rnd()*.3]),D=new T.Object3D();
 const li=new T.PointLight(L.warm,0,14,1.6),l2=new T.PointLight(L.warm,0,12,1.8);li.position.set(0,topY+.1,1.1);l2.position.set(0,3.4,3.6);S.add(li,l2);const rim=new T.DirectionalLight(kind=='lamp'?'#8fa6ff':'#b9c8ff',1.1);rim.position.set(-4,5,-1);S.add(rim);
 let dist=9,lookY=1.5,litAt=null,px=0,py=0,sx=0,sy=0,on=true,first=true;const ck=new T.Clock();
 function size(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;R.setSize(w,h,false);const a=cam.aspect=w/h,tan=Math.tan(Math.PI*16/180);const need=kind=='lantern'?3.9:3.75;dist=Math.max(need/(2*tan*.56),3.15/(2*tan*a));const vh=2*tan*dist;lookY=(kind=='lantern'?.35:-.12)+vh*(.5-(a<.8?.43:.385));cam.updateProjectionMatrix();const gz=1.3,vd=2*tan*(dist-gz);top.position.set(0,lookY+.25+vd/2-.0,gz);strings(vd*a+.6);first=true}
 new ResizeObserver(size).observe(canvas);size();const io=new IntersectionObserver(([e])=>{on=e.isIntersecting});io.observe(canvas);
 const mv=e=>{px=(e.clientX/innerWidth-.5);py=(e.clientY/innerHeight-.5)};addEventListener('pointermove',mv,{passive:true});
 const ease=x=>x<0?0:x>1?1:1-Math.pow(1-x,3);let dead=false;
 function frame(){if(dead)return;requestAnimationFrame(frame);if(!on||document.hidden)return;const t=ck.getElapsedTime(),s=litAt==null?-1:(performance.now()-litAt)/1000;draw(t,s)}
 function draw(t,s){U.t.value=t;U.lit.value=s;const k=ease(s/2.2),k2=ease((s-1.4)/3.5),fk=1+.05*Math.sin(t*9)+.04*Math.sin(t*14.7);brass.envMapIntensity=.42+k*.85+k2*.45;dull.envMapIntensity=.12+k2*1;li.intensity=k*9*fk;l2.intensity=k2*13;wax.emissiveIntensity=.02+k*.2;if(S.userData.w2)S.userData.w2.emissiveIntensity=.01+k2*.34;if(S.userData.glass)S.userData.glass.emissiveIntensity=(k*.35+k2*1.15)*fk;pet.emissiveIntensity=.03+k2*.28;mar.emissiveIntensity=.05+k2*.4;pg.material.opacity=k2*.9;
  sx+=(px-sx)*.04;sy+=(py-sy)*.04;const z=dist*(1.06-.06*ease(s/6));cam.position.set(sx*1.1+Math.sin(t*.17)*.12,lookY+.55-sy*.4,z);cam.lookAt(0,lookY+.25,0);if(kind=='lantern')G.rotation.z=Math.sin(t*.7)*.004;
  if(k2>0){PP.forEach((p,i)=>{const y=6-((p[1]+t*p[4])%6.4);D.position.set(p[0]+Math.sin(t*.6+p[3])*.35,y,p[2]);D.rotation.set(t*.9+p[3],t*.7+p[3]*2,p[3]);D.updateMatrix();pg.setMatrixAt(i,D.matrix)});pg.instanceMatrix.needsUpdate=true}
  R.render(S,cam)}
 frame();
 return{light(fast){litAt=performance.now()-(fast||0)},still(s){dead=true;draw(1.3,s)},stop(){dead=true;removeEventListener('pointermove',mv);R.dispose()}}
}
