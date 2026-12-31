L=open('/home/claude/r7/base/main.js').read().split('\n'); g=lambda a,b:'\n'.join(L[a-1:b])
E=g(4,43)
def r(s,a,b,n=1):
    assert s.count(a)==n,(a[:80],s.count(a)); return s.replace(a,b)
E=r(E,"tnnua-drive-","tnnua-race-",2)
E=r(E,"const hl = CAMPUS.F.hole; if (hl && hl.in(x, z)) return hl.y; ","")
E=r(E,"let curT = store.get('t', 'day')","let curT = store.get('t', 'dusk')")
E=r(E,"dir: [-.86, .26, .34], sun: 4.6, sc: '#ff9c52', env: .75, amb: .1,","dir: [-.80, .40, .44], sun: 6.2, sc: '#ffb070', env: 1.0, amb: .22,"); E=r(E,"fd: .0006, exp: .74","fd: .00075, exp: 1.0"); E=r(E,"exp: .78","exp: .88")
E=r(E,"near: 34, imp: 80, grass: 8000","near: 30, imp: 70, grass: 7000")
E=r(E,"trees: [40, 200], near: 52, imp: 120, grass: 22000, gr: 42","trees: [40, 220], near: 50, imp: 120, grass: 20000, gr: 44")
i=E.index("const c = V(170, 20, -5)"); E=E.replace("const c = V(170, 20, -5)","const c = V(BX, 18, BZ)")
E=r(E,"for (const x of [-290, 600]) for (const z of [-625, 620]) for (const y of [-12, 60])","for (const x of [D.ao.x0, D.ao.x0 + D.ao.LX]) for (const z of [D.ao.z0, D.ao.z0 + D.ao.LZ]) for (const y of [-6, 60])")
E=r(E,"const c = V(BX, 18, BZ)","const c = V(D.ao.x0 + D.ao.LX / 2, 18, D.ao.z0 + D.ao.LZ / 2)"); E=r(E,"loaded / 52","loaded / 26"); E=r(E,"comp.addPass(new PP.EffectPass(cam, ...fx, new GradeEffect));","if (q.bloom) { comp.addPass(new PP.EffectPass(cam, new AtmoEffect)); blurFx = new RadialEffect; comp.addPass(new PP.EffectPass(cam, blurFx)) } comp.addPass(new PP.EffectPass(cam, ...fx, new GradeEffect));")
E=r(E,"bakeN = 1 }","bakeN = 1; sunDir.copy(dir) }")
E=r(E,"c=mix(vec3(l),c,sat);","c=mix(vec3(l),c,sat);{float mx=max(c.r,max(c.g,c.b)),mn=min(c.r,min(c.g,c.b));c=mix(vec3(l),c,1.+.30*(1.-(mx-mn)));vec3 s=c*c*(3.-2.*c);c=mix(c,s,.12);c+=vec3(-.012,.002,.018)*(1.-smoothstep(0.,.35,l))+vec3(.022,.010,-.018)*smoothstep(.45,1.,l);}")
E=r(E,"comp.addPass(new PP.EffectPass(cam, new PP.SMAAEffect)) }","comp.addPass(new PP.EffectPass(cam, new PP.SMAAEffect)); if (q.bloom) comp.addPass(new PP.EffectPass(cam, new SharpEffect(q.ao ? .22 : .16))) }")
E=r(E,"luminanceThreshold: 1.6, luminanceSmoothing: .4","luminanceThreshold: 1.35, luminanceSmoothing: .5")
E=r(E,"leafShadow: 1 } }","leafShadow: 1, cube: 128 }, ultra: { n: '極致', pr: 2, sm: 6144, nm: 3072, trees: [90, 320], near: 85, imp: 170, grass: 42000, gr: 60, ao: 1, bloom: 1, msaa: 4, refl: 1, leafShadow: 1, cube: 256 } }")
E=r(E,"sun: 5.2, sc: '#ffefd6', env: .95, amb: .2,","sun: 6.4, sc: '#ffe9c8', env: 1.5, amb: .55,")
E=r(E,"dir: [-.5, .7, .5]","dir: [-.62, .56, .5]")
E=r(E,"env: 1.0, amb: .22,","env: 1.35, amb: .40,")
E=r(E,"touch ? 'mid' : 'high'","window.__pc ? 'ultra' : touch ? 'mid' : 'high'")
# 地面
a=next(i for i,l in enumerate(L) if l.startswith('const RDS')); b=next(i for i,l in enumerate(L) if '小地圖' in l and i>a)
G='\n'.join(L[a:b])+'\n}'
import re
i=G.index("  const pt = cvs(W, Hh"); j=G.index("  const st = new T.DataTexture(SDF"); G=G[:i]+"  const pt = await tex('paint.webp', true, false); pt.flipY = false; const k4 = trackTex(), ag = await tex('aog.webp', false, false); ag.flipY = false; ag.generateMipmaps = false; ag.minFilter = T.LinearFilter;\n"+G[j:]
G=r(G,"value: Array.from({ length: 18 }, (_, i) => { const P = CAMPUS.F.hole?.P || [[0, 0]]; return new T.Vector2(...P[Math.min(i, P.length - 1)]) })","value: Array.from({ length: 18 }, () => new T.Vector2)")
G=r(G,"new T.Vector4(...(CAMPUS.F.hole?.bb || [0, 0, 0, 0]))","new T.Vector4(0, 0, 0, 0)")
G=r(G,"k4t: { value: k4.t }","agT: { value: ag }, agB: { value: new T.Vector4(D.ao.x0, D.ao.z0, D.ao.LX, D.ao.LZ) }, wet: wetU, k4t: { value: k4.t }")
G=r(G,"uniform vec4 k4b;","uniform vec4 k4b;uniform sampler2D agT;uniform vec4 agB;uniform float wet;float gA=1.;")
i=G.index("  vec2 kq=(p-k4b.xy)*.5;"); j=G.index("  float rd=smoothstep(aa,-aa,ds);")
G=G[:i]+open('road.glsl').read().replace('FIN_',str(len(__import__('json').load(open('track.json')))-62)+'.')+G[j:]
G=r(G,"rg=mix(rg,.86-.1*n2+.08*kw,rd);","rg=mix(rg,mix(.86-.1*n2,krg,kw),rd);nm=mix(nm,vec3(0.,0.,1.),rd*pud);{vec2 au=(p-agB.xy)/agB.zw;float e=min(min(au.x,1.-au.x),min(au.y,1.-au.y));gA=mix(.8,texture2D(agT,au).r,smoothstep(0.,.03,e));}")
G=r(G,"normal=normalize((viewMatrix*vec4(wn,0.)).xyz);')","normal=normalize((viewMatrix*vec4(wn,0.)).xyz);').replace('#include <aomap_fragment>', 'float gB=pow(gA,1.25);reflectedLight.indirectDiffuse*=gB*1.12;reflectedLight.indirectSpecular*=smoothstep(.05,.75,gA);')")
G=G.replace("const mat = mkG(","const mat = mkG(",1)
G=r(G,"scene.add(m) }\n  // 外圍地形","m.userData.g = 1; scene.add(m) }\n  // 外圍地形")
G=r(G,"wet: wetU, k4t","wet: wetU, rTex: rdU.tR, rMat: rdU.tm, k4t")
G=r(G,"uniform float wet;float gA=1.;","uniform float wet;uniform sampler2D rTex;uniform mat4 rMat;float gA=1.;")
G=r(G,"reflectedLight.indirectSpecular*=smoothstep(.05,.75,gA);')","reflectedLight.indirectSpecular*=smoothstep(.05,.75,gA);').replace('#include <opaque_fragment>', q.refl ? `if(kw>.01&&wet>.01){vec4 rp=rMat*vec4(vWp,1.);vec2 rv=rp.xy/rp.w+vec2((n4-.5)*.012+(n3-.5)*.006,(n4-.5)*.02)*(1.-pud*.75);float cv=clamp(dot(normal,normalize(vViewPosition)),0.,1.),fr=.03+.97*pow(1.-cv,5.);float ld=mix(4.2,.6,pud);vec3 rc=textureLod(rTex,rv,ld).rgb*.6+textureLod(rTex,rv+vec2(0.,.03*(1.-pud)),ld+1.).rgb*.4;float amt=kw*wet;vec3 kill=reflectedLight.indirectSpecular*amt;outgoingLight+=-kill+min(rc,vec3(6.))*mix(fr*.62,min(1.,fr*1.25+.05),pud)*amt;}\\n#include <opaque_fragment>` : '#include <opaque_fragment>')")
# 水
a=next(i for i,l in enumerate(L) if l.startswith('let reflU, reflRT')); b=next(i for i,l in enumerate(L) if l.startswith('const GG = .9'))
Wt='\n'.join(L[a:b]); Wt=r(Wt,"if (Math.hypot(c.x - 270, c.z - 300) > 330) return;","")
Wt=r(Wt,"const y = reflMesh.userData.y, c = cam.position;","const c = cam.position, y = Math.min(reflY, c.y - .35); if (wetU.value < .01) return;")
i=Wt.index("reflMesh.geometry.boundingSphere ||"); j=Wt.index("reflCam.copy(cam);"); Wt=Wt[:i]+Wt[j:]
Wt=r(Wt,"{ type: T.HalfFloatType }); reflU","{ type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); reflU")
Wt=r(Wt,"water(!!q.refl, 9,","water(false, 9,")
Wt=r(Wt,"[reflMesh, grass, castAll]","[reflMesh, grass, castAll, pMesh]")
Wt+="\nlet reflY = 0;"
# 草
a=next(i for i,l in enumerate(L) if l.startswith('let gC = 4')); b=next(i for i,l in enumerate(L) if l.startswith('/* ---------- 車 ----------'))
Gr="const GG = .9; let trees, grass, gmask;\n"+'\n'.join(L[a:b])
import json as _j,os as _o
CUES=_j.dumps({k:_j.load(open(f)) for k,f in(('go','music/cue_go.json'),('yao','music/cue.json')) if _o.path.exists(f)})
head=open('head.js').read()+'\n'+open('fx.js').read()+'\n'+open('plants.js').read(); OBS=open('obs.js').read(); game=open('game.js').read().replace('/* ---------- 介面 ---------- */',open('cine.js').read()+'/* ---------- 介面 ---------- */').replace("'@CUES@'",CUES).replace('LAMPS',open('lamps.txt').read()).replace('near_','near_'); PX=open('prox.json').read()
E=E.replace('near = new T.DirectionalLight','near_ = new T.DirectionalLight'); import re as _r
E=_r.sub(r'(?<![\w.])near(?=\.(shadow|userData|target|position))','near_',E).replace('[near, q.nm]','[near_, q.nm]')
import perf
import fast,man
open('site/race.js','w').write(fast.patch(perf.patch("/* 南藝大環校賽 — 地圖 OpenStreetMap；坡度 Terrain Tiles；材質 ambientCG、Poly Haven (CC0)；汽車模型 Car Concept，Eric Chadwick／DGG (CC BY 4.0) */\n(() => {\n'use strict';\n"+E+'\nconst PROX='+PX+';\n'+head+'\n'+G+'\n'+Wt+'\n'+Gr+'\n'+game.replace('/* ---------- 操控 ---------- */',OBS+'\n/* ---------- 操控 ---------- */')+'\n})();\n')))

import shutil,os,base64
for k in('go','yao'):
    if os.path.exists(f'music/{k}.m4a'): open(f'site/music_{k}.js','w').write('window.MUSIC="%s";'%base64.b64encode(open(f'music/{k}.m4a','rb').read()).decode())
open('site/music_oiia.js','w').write('window.OUTROB="%s";'%base64.b64encode(open('music/oiia.m4a','rb').read()).decode())
man.build('site')
