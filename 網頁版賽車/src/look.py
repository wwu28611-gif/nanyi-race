# 光影強化：接在 fast.patch 後面。單獨重做：python3 look.py 舊race.js 新race.js
import os,sys
H=os.path.dirname(os.path.abspath(__file__))
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    J=open(H+'/look.js').read()
    r("/* ---------- 賽道設施 ---------- */",J+"/* ---------- 賽道設施 ---------- */")
    # 大氣：順便把距離寫進透明色版（框架只留 0～1，所以存倒數），後面的動態模糊就不必讀深度（原本讀寫同一張深度圖，精緻／極致畫質會整道被丟掉）
    r(" o=vec4(c,i.a);}`, { attributes: 1, uniforms: atmU })"," o=vec4(c,1./(1.+(sky?3000.:min(L,2900.))));}`, { attributes: 1, uniforms: atmU })")
    r("if (q.bloom) { comp.addPass(new PP.EffectPass(cam, new AtmoEffect));","if (q.bloom) { if (q.ao) comp.addPass(passP = new PP.EffectPass(cam, new PassEffect)); comp.addPass(new PP.EffectPass(cam, new AtmoEffect));")
    # 手機變慢會自動關環境遮蔽，中繼那一道要跟著關，不然讀寫又撞在一起，整個畫面會糊掉
    r("let comp, ao;","let comp, ao, passP;")
    r("if (ao) ao.enabled = false;","if (ao) ao.enabled = false; if (passP) passP.enabled = false;")
    r("class SharpEffect extends EffB","class PassEffect extends EffB { constructor() { super('Pass', 'void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){o=i;}') } }\nclass SharpEffect extends EffB")
    # 動態模糊：每一點照自己在畫面上的移動量拉，車子保持清楚
    a=s.index("class RadialEffect extends"); b=s.index("\n",a)
    s=s[:a]+"""class RadialEffect extends Object.getPrototypeOf(PP.VignetteEffect) { constructor() { const N = q.ao ? 12 : 7; super('Radial', `uniform float amt,ln,tt,mK;uniform vec2 ctr;uniform mat4 iVP,pVP;uniform vec3 cP;uniform vec4 mC[4];float h1(float n){return fract(sin(n*91.7)*4375.5);}
void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){vec2 d=uv-ctr;float r=length(d*vec2(aspect>1.?1.:aspect,aspect>1.?1./aspect:1.)*1.6);float k=amt*.55*smoothstep(.22,1.1,r);vec3 c=clamp(i.rgb,0.,60.);vec2 v=-d*k;float L=1./max(i.a,1e-4)-1.;
 if(mK>.001&&i.a<.98){vec4 w=iVP*vec4(uv*2.-1.,1.,1.);vec3 P=cP+normalize(w.xyz/w.w-cP)*min(L,1500.);bool car=false;for(int n=0;n<4;n++){vec3 e=P-mC[n].xyz;if(dot(e,e)<9.){float S=sin(mC[n].w),C=cos(mC[n].w);if(abs(e.x*C-e.z*S)<1.25&&abs(e.x*S+e.z*C)<2.75&&e.y>.13)car=true;}}
  vec4 z=pVP*vec4(P,1.);if(car)v=vec2(0.);else{vec2 m=(uv-(z.xy/max(z.w,.05)*.5+.5))*mK;float l=length(m);v+=m*min(1.,.036/max(l,1e-5));}}
 if(dot(v,v)>1e-7){float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5,w=1.;for(int n=0;n<@N;n++){float t=(float(n)+.5+j)/float(@N)-.5;vec4 e=texture2D(inputBuffer,clamp(uv+v*t,vec2(.001),vec2(.999)));float g=step(min(L*.86,L-.5),1./max(e.a,1e-4)-1.);c+=clamp(e.rgb,0.,10.)*g;w+=g;}c/=w;}
 if(ln>.01){float a=atan(d.y,d.x)*34.;float id=floor(a);float s=h1(id+floor(tt*17.)*7.);float f=smoothstep(.5,.0,abs(fract(a)-.5))*step(.80,s)*smoothstep(.38,1.,r)*ln;c+=f*vec3(.55,.75,1.)*.5;}o=vec4(c,1.);}`.replace(/@N/g, N), { uniforms: new Map([...blurU, ['mK', mbU.k], ['iVP', atmU.get('iVP')], ['pVP', mbU.p], ['cP', atmU.get('cP')], ['mC', mbU.c]]) }) } }"""+s[b:]
    r("stepCube(cubeI === 0 && !cubeU.once ? (cubeU.once = 1) : 0); gradeU.get('ex').value = expo * autoE; comp.render(dt) }","stepCube(cubeI === 0 && !cubeU.once ? (cubeU.once = 1) : 0); gradeU.get('ex').value = expo * autoE; lookPre(dt); gdU.t.value = clock % 97; comp.render(dt); lookPost() }")
    # 調色：各時段各自的暗部／亮部色調、綠色偏橄欖、底片顆粒
    r("{ uniforms: gradeU }","{ uniforms: new Map([...gradeU, ['gA', gdU.a], ['gB', gdU.b], ['gV', gdU.v], ['gT', gdU.t]]) }")
    r("'uniform float sat,ex;vec3 rrt","'uniform float sat,ex,gT;uniform vec3 gA,gB;uniform vec2 gV;vec3 rrt")
    r("c=mix(vec3(l),c,1.+.30*(1.-(mx-mn)));vec3 s=c*c*(3.-2.*c);c=mix(c,s,.12);c+=vec3(-.012,.002,.018)*(1.-smoothstep(0.,.35,l))+vec3(.022,.010,-.018)*smoothstep(.45,1.,l);}",
      "c=mix(vec3(l),c,(1.+.22*(1.-(mx-mn)))*gV.x);float gd=max(0.,c.g-max(c.r,c.b));c+=vec3(.55,-.22,.06)*gd*gV.y;vec3 s=c*c*(3.-2.*c);c=mix(c,s,.24);c+=gA*(1.-smoothstep(0.,.38,l))+gB*smoothstep(.35,1.,l);float gn=fract(sin(dot(floor(gl_FragCoord.xy)+gT*61.,vec2(12.9898,78.233)))*43758.5453)-.5;c+=gn*.012*smoothstep(0.,.12,l)*(1.-l*.6);}")
    r("lfU.k.value = (1 - n * .85) * (rn ? .25 : 1);","lfU.k.value = (1 - n * .85) * (rn ? .25 : 1); lookGrade();")
    # 樹葉透光（次表面散射的簡化版）：逆光時葉子透出黃綠色
    r("clearcoatSpecularIndirect*=sO;\n","clearcoatSpecularIndirect*=sO;\n")
    r(" vec3 aR=reflect(-aV,aN);float so=","${k === 1 && !LITE ? `\n#if NUM_DIR_LIGHTS > 0\n{vec3 sL=directionalLights[0].direction,vV=normalize(vViewPosition);float bk=pow(clamp(dot(-vV,sL),0.,1.),3.),wr=clamp(-dot(normal,sL)*.6+.4,0.,1.);reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.92,1.08,.62)*directionalLights[0].color*(bk*.17+wr*.035)*smoothstep(.25,.95,A);}\n#endif\n` : ''} vec3 aR=reflect(-aV,aN);float so=")
    # 水窪邊緣不再是一刀切
    r("pud=wet*smoothstep(.60,.70,pn)*kw;","pn+=(n4-.5)*.07+(ns(p*4.7)-.5)*.05+(ns(p*13.)-.5)*.02;pud=wet*smoothstep(.57,.76,pn)*kw;")
    # 車燈
    r("lh.map(pos).forEach(p => add(p, 0xfff2da, 1, 1, .1));","const hg = LITE ? (lh.map(pos).forEach(p => add(p, 0xfff2da, 1, 1, .1)), null) : lh.map(pos).map(p => { const s = new T.Sprite(new T.SpriteMaterial({ map: glareT, color: 0xfff0d4, blending: T.AdditiveBlending, transparent: true, depthWrite: false, fog: false })); s.position.copy(p).add(V(0, .01, .22)); tilt.add(s); return s }); let beam = null; if (beamM) { beam = new T.Mesh(beamG(lh.map(pos)), beamM); beam.renderOrder = 6; beam.visible = false; tilt.add(beam) }")
    r("return { g, tilt, root, root0, wheels, tail, head, glow,","return { g, tilt, root, root0, hg, beam, wheels, tail, head, glow,")
    r("c.glow.forEach(s => s.visible = n > .3);","c.glow.forEach(s => s.visible = n > .3); lookCar(e, c, n);")
    r("map: softT, color: col,","map: LITE ? softT : glareT, color: col,")
    # 車漆
    r("clearcoat: 1, clearcoatRoughness: .025, envMapIntensity: 1.5, ...A });","clearcoat: 1, clearcoatRoughness: .025, envMapIntensity: 1.5, ...A }), player && !LITE && (b.onBeforeCompile = coat);")
    r("clearcoat: .9, clearcoatRoughness: .06, ...A });","clearcoat: .9, clearcoatRoughness: .06, ...A }), player && !LITE && (b.onBeforeCompile = coat);")
    # 粒子：雨天輪胎甩出水花尾巴，乾地壓到路邊揚塵
    r("const PN = 340,","const PN = LITE ? 340 : 640,")
    r("Math.random() < dt * v * 1.15)","Math.random() < dt * v * (LITE ? 1.15 : 2.6))")
    r(".4 + v * .008, .4 + Math.random() * .3, .07 + v * .0032) } }",".4 + v * .008, .4 + Math.random() * .3, .07 + v * .0032) } else if (!LITE && v > 14 && !e.air && Math.abs(e.o || 0) > TW[e.seg] - 1.9 && Math.random() < dt * v * .8) { const sd = Math.sign(e.o); puff(e.x - s * 1.5 - k * .85 * sd, e.y + .1, e.z - k * 1.5 + s * .85 * sd, e.vx * .3, .5 + Math.random() * .8, e.vz * .3, .5, .7 + Math.random() * .5, .16) } }")
    # 柔影：離遮擋物越遠邊緣越糊（只有精緻／極致）
    r("{ const c = T.ShaderChunk; let s = c.lights_fragment_begin; const a = s.indexOf('directionalLight =","""if (q.ao) { const c = T.ShaderChunk, k = 'shadowCoord.z += shadowBias;'; if (c.shadowmap_pars_fragment.split(k).length < 2) throw new Error('柔影'); const i = c.shadowmap_pars_fragment.indexOf('float getShadow('), h = c.shadowmap_pars_fragment.slice(0, i), t = c.shadowmap_pars_fragment.slice(i); c.shadowmap_pars_fragment = h + t.replace(k, k + `
 if ( shadowRadius > 1.9 ) { vec3 sx = dFdx( shadowCoord.xyz ), sy = dFdy( shadowCoord.xyz ); if ( shadowCoord.x < .004 || shadowCoord.x > .996 || shadowCoord.y < .004 || shadowCoord.y > .996 || shadowCoord.z > 1. ) return 1.;
  float dt = sx.x * sy.y - sx.y * sy.x; vec2 gz = abs( dt ) < 1e-14 ? vec2( 0. ) : vec2( sy.y * sx.z - sx.y * sy.z, sx.x * sy.z - sy.x * sx.z ) / dt; gz = clamp( gz, -.7, .7 );
  float ph = 6.2831853 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) ), bz = 0., bn = 0.;
  for ( int n = 0; n < 7; n ++ ) { float a = float( n ) * 2.399963 + ph; vec2 o = vec2( cos( a ), sin( a ) ) * sqrt( ( float( n ) + .5 ) / 7. ) * .0085; float z = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + o ) ), q = shadowCoord.z + dot( gz, o ) - .0004; if ( z < q ) { bz += q - z; bn += 1.; } }
  if ( bn < .5 ) return 1.; float w = clamp( bz / bn * .20, 1.1 / shadowMapSize.x, .0085 ), s = 0.;
  for ( int n = 0; n < 14; n ++ ) { float a = float( n ) * 2.399963 + ph; vec2 o = vec2( cos( a ), sin( a ) ) * sqrt( ( float( n ) + .5 ) / 14. ) * w; s += texture2DCompare( shadowMap, shadowCoord.xy + o, shadowCoord.z + dot( gz, o ) ); }
  return mix( 1., s / 14., shadowIntensity ); }
` ) }
{ const c = T.ShaderChunk; let s = c.lights_fragment_begin; const a = s.indexOf('directionalLight =""")
    # ---- 第二輪：傍晚低角度逆光、壓彩度、路面細節、火焰 ----
    r("dir: [-.80, .40, .44], sun: 6.2, sc: '#ffb070', env: 1.35, amb: .40, fog: '#c79f80', fk: .62, fd: .00075, exp: 1.0,","dir: [-.80, .27, .44], low: 1, sun: 8.2, sc: '#ffa05a', env: 1.10, amb: .32, fog: '#b98f78', fk: .62, fd: .00085, exp: .98,")
    r("const dir = V(...c.dir).normalize();","const dir = V(...c.dir).normalize(); if (c.low) { let sx = 0, sz = 0; for (let i = START; i < FIN; i++) { sx += Math.sin(TH[i]); sz += Math.cos(TH[i]) } const l = Math.hypot(sx, sz) || 1, a = Math.atan2(sx / l, sz / l) + .30, y = .25; dir.set(Math.sin(a) * Math.sqrt(1 - y * y), y, Math.cos(a) * Math.sqrt(1 - y * y)) }")
    r("[[.52, .47, .50], [2.0, 1.05, .46], .0019, .85]","[[.40, .39, .47], [1.55, .80, .34], .0021, .72]")
    # 除了紅、橘，其他顏色都收一點，讓紅車當主角
    r("float gd=max(0.,c.g-max(c.r,c.b));","{float wm=smoothstep(.15,.40,c.r-c.g),ll=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(ll),c,mix(gC,1.04,wm));}float gd=max(0.,c.g-max(c.r,c.b));")
    r("uniform float sat,ex,gT;","uniform float sat,ex,gT,gC;")
    r("['gT', gdU.t]]","['gT', gdU.t], ['gC', gdU.c]]")
    # 路面：補丁、裂縫邊、落葉、亮度不均，粗糙度降低才接得到逆光
    r("krg=mix(krg,.035,pud);b*=1.-.55*pud;","""krg=mix(krg,.035,pud);b*=1.-.55*pud;
    {float fl=smoothstep(70.,22.,fd);krg-=(1.-wet)*(.20+.16*n2+.10*(n4-.5)+.10*smoothstep(.55,.75,ns(p*.6)));
     float ci=floor(k.x/13.),h0=fract(sin(ci*91.7)*4375.5),h1=fract(sin(ci*47.3)*2731.3);if(h0>.45){vec2 pc=vec2(fract(k.x/13.)*13.-6.5,k.y-(h1-.5)*hw*1.1),ph=vec2(1.6+h1*3.2,.7+h0*.8);vec2 pd=abs(pc+vec2(ns(p*1.9)-.5,ns(p*2.3+9.)-.5)*.10)-ph;float pe=max(pd.x,pd.y),pi=smoothstep(.03+aa,-.03,pe);b*=mix(1.,.86+.08*n4,pi*(1.-kb));b*=1.-.45*smoothstep(.05+aa,.0,abs(pe))*(1.-kb);krg+=pi*.07*(1.-wet);}
     float ed=smoothstep(3.4,.3,hw-ao)*.75+.10*smoothstep(.55,.8,ns(p*.23+3.));if(fl>0.){for(int q=0;q<${q.ao ? 2 : 1};q++){vec2 lp=p*(q==0?5.2:8.1)+float(q)*31.,li=floor(lp);vec3 lh=fract(sin(vec3(dot(li,vec2(127.1,311.7)),dot(li,vec2(269.5,183.3)),dot(li,vec2(419.2,371.9))))*43758.5453);if(lh.z<ed*.14){vec2 lf2=fract(lp)-.5-(lh.xy-.5)*.4;float la=lh.x*6.283;lf2=mat2(cos(la),-sin(la),sin(la),cos(la))*lf2;float ld=length(lf2*vec2(1.,2.1+lh.y));float lm=smoothstep(.30,.24,ld)*fl;vec3 lc=mix(vec3(.23,.12,.035),mix(vec3(.30,.20,.05),vec3(.13,.07,.03),lh.y),step(.45,lh.x));b=mix(b,lc*(.8+.5*lh.y),lm*.9);krg=mix(krg,.7,lm);}}}}""")
    r("nm=mix(nm,an,max(rd,gm));","nm=mix(nm,an,max(rd,gm));nm.xy*=1.+rd*.7;nm.xy+=rd*(1.-wet)*(vec2(ns(p*.8),ns(p*.8+40.))-.5)*.10;")
    r("for(int n=0;n<14;n++){float t=(float(n)+j)/14.*.94;","for(int n=0;n<${q.ao ? 26 : 14};n++){float t=(float(n)+j)/${q.ao ? '26.' : '14.'}*.94;")
    r("f.position.set(x, .36, -2.2); f.visible = false;","f.position.set(x, .36, -2.2); if (!LITE) { const s = new T.Sprite(nozM); s.scale.set(.62, .62, 1); s.position.z = -.10; f.add(s) } f.visible = false;")
    # 氮氣火焰
    r("flG = new T.CylinderGeometry(.13, .01, 1.9, 12, 6, true).rotateX(Math.PI / 2).translate(0, 0, -.95)","flG = !LITE ? flameG() : new T.CylinderGeometry(.13, .01, 1.9, 12, 6, true).rotateX(Math.PI / 2).translate(0, 0, -.95)")
    a=s.index("flM = new T.ShaderMaterial("); s=s[:a]+"flM = !LITE ? flameM : new T.ShaderMaterial("+s[a+len("flM = new T.ShaderMaterial("):]
    r("const flT = { value: 0 },","const flT = { value: 0 }, flameM = LITE ? null : flameMk(flT),")
    # ---- 第三輪：髒污、路面起伏、收色、鏡頭 ----
    r("else b = SM({ color: 0x17181a, metalness: .35, roughness: .5, ...A }); b.name = n;","else { b = SM({ color: 0x17181a, metalness: .35, roughness: .5, ...A }); player && !LITE && (b.onBeforeCompile = coat) } b.name = n;")
    r("o=vec4(c,1./(1.+(sky?3000.:min(L,2900.))));}`, { attributes: 1, uniforms: atmU })","o=vec4(c,1./(1.+(sky?3000.:min(L,2900.))));}`, { attributes: 1, uniforms: new Map([...atmU, ['skD', gdU.s]]) })")
    r("uniform float dn,gS;uniform vec2 sU;","uniform float dn,gS;uniform vec2 sU;uniform vec3 skD;")
    r("c=mix(c,hz,f);\n","if(sky)c*=mix(vec3(1.),skD,smoothstep(.0,.42,v.y));c=mix(c,hz,f);\n")
    r("Object.assign(s.uniforms, { nzT: nzU,","Object.assign(s.uniforms, { dsU: dustU, nzT: nzU,")
    r("float p7s(","uniform float dsU;float p7s(")
    r("float kw=0.,krg=.86,pud=0.;","float kw=0.,krg=.86,pud=0.;vec2 rdN=vec2(0.);")
    r("""b=mix(b,lc*(.8+.5*lh.y),lm*.9);krg=mix(krg,.7,lm);}}}}""","""b=mix(b,lc*(.8+.5*lh.y),lm*.9);krg=mix(krg,.7,lm);}}}}
    ${LITE ? '' : `{float du=dsU*(1.-wet)*(1.-kb),nr=smoothstep(75.,30.,fd);vec2 gl=vec2(k1.y-k0.y+k3.y-k2.y,k2.y-k0.y+k3.y-k1.y)*.25;float gq=length(gl);gl=gq>.2?gl/gq:vec2(1.,0.);vec2 gx=vec2(gl.y,-gl.x);
     float m1=(ns(vec2(k.x*.031,11.))-.5)*1.5,m2=(ns(vec2(k.x*.027,43.))-.5)*1.7;
     #define TRK(Y) max(exp(-pow((abs(Y-k.w)-.78)/.27,2.)),max(.86*exp(-pow((abs(Y+m1-hw*.38)-.76)/.23,2.)),.72*exp(-pow((abs(Y+m2+hw*.40)-.76)/.21,2.))))
     float t0=TRK(k.y),t1=TRK(k.y+.05),st=ns(vec2(k.x*.17,k.y*2.6)),s3=ns(vec2(k.x*.9,k.y*7.));float eg=smoothstep(2.3,.15,hw-ao);
     float dd=clamp((.16+.80*smoothstep(.30,.72,n1*.35+n3*.25+st*.40)+1.1*eg)*(1.-.93*t0*(1.-eg*.6)),0.,1.);dd*=.72+.55*smoothstep(.25,.7,n4*.6+s3*.4);dd=clamp(dd*du,0.,.96);
     vec3 dc=mix(vec3(.335,.270,.200),vec3(.255,.205,.150),n4)*(.86+.28*s3);b=mix(b,dc,dd);b*=1.-.30*t0*du*(.6+.4*s3);krg=mix(krg-.10*t0*(1.-wet),.92,dd);
     float bk=(t1-t0)/.05*.095*(1.-wet*.6)*max(dsU,.5)*nr;rdN-=gl*-bk;
     if(nr>.01){vec2 q=p*3.3,q3=p*11.;float a0=ns(q);vec2 rg2=vec2(ns(q+vec2(.22,0.))-a0,ns(q+vec2(0.,.22))-a0)*(.55+1.3*dd);float a1=ns(q3);rg2+=vec2(ns(q3+vec2(.3,0.))-a1,ns(q3+vec2(0.,.3))-a1)*.55*smoothstep(26.,8.,fd);rdN-=rg2*(1.-pud)*(1.-wet*.55)*nr*.9;}
     float pr=smoothstep(20.,8.,fd);if(pr>0.){vec2 lp=p*7.3,li=floor(lp);vec3 lh=fract(sin(vec3(dot(li,vec2(127.1,311.7)),dot(li,vec2(269.5,183.3)),dot(li,vec2(419.2,371.9))))*43758.5453);if(lh.z<.012+.12*eg){vec2 v=fract(lp)-.5-(lh.xy-.5)*.5;float R=.09+.17*lh.x*lh.y,l=length(v*vec2(1.,1.2+lh.x*.6)),pm=smoothstep(R,R*.75,l)*pr*(1.-t0*.8)*(1.-kb);b=mix(b,vec3(.27,.255,.23)*(.5+lh.y),pm);b*=1.-.45*smoothstep(R*1.7,R,l)*(1.-pm)*pr;rdN+=v/R*.55*pm;krg=mix(krg,.8,pm);}}}`}""")
    r("(vec2(ns(p*.8),ns(p*.8+40.))-.5)*.10;","(vec2(ns(p*.8),ns(p*.8+40.))-.5)*.10;nm.xy+=vec2(rdN.x,-rdN.y)*rd;")
    r("(exp(-dot(q,q)*2.6)*.75+.10)","(exp(-dot(q,q)*3.4)*.66+.035)")
    # 直向鏡頭：靠近一點、低一點，空路面少一點
    r("camMode === 1 ? 8.6 : por ? 7.4 : 6.1)","camMode === 1 ? 8.6 : por ? 6.7 : 5.8)")
    r("camMode === 1 ? 3.1 : por ? 2.75 : 2.05;","camMode === 1 ? 3.1 : por ? 2.25 : 1.85;")
    r("e.y + (por ? 1.5 : 1.15)","e.y + (por ? 1.62 : 1.22)")
    # 乾地也會捲起薄薄的灰
    r("Math.abs(e.o || 0) > TW[e.seg] - 1.9 && Math.random() < dt * v * .8) { const sd = Math.sign(e.o); puff(","Math.random() < dt * v * (Math.abs(e.o || 0) > TW[e.seg] - 1.9 ? 1.5 : .7)) { const ed = Math.abs(e.o || 0) > TW[e.seg] - 1.9, sd = Math.random() < .5 ? 1 : -1; puff(")
    r(".5, .7 + Math.random() * .5, .16)",".42, .6 + Math.random() * .5, ed ? .12 : .035)")
    return s
if __name__=='__main__': open(sys.argv[2],'w').write(patch(open(sys.argv[1]).read()))
