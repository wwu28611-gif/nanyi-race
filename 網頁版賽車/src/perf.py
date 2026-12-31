# 手機平板優化：接在 net.patch 後面
import os,re
H=os.path.dirname(os.path.abspath(__file__))
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    # 上次開到一半被系統關掉（分頁當掉）→ 這次自動降一級
    r("let qk = store.get('q',","""const lower = k => { const o = ['ultra', 'high', 'mid', 'low'], i = o.indexOf(k); if (i < 3) { store.set('qa', o[i + 1]); store.set('q', null) } else store.set('xs', 1) }; if (touch) { const l = store.get('live', 0); if (l && !window.__test) lower(l); store.set('live', 0) }
let qk = store.get('q',""")
    r("const q = QS[qk], LITE = !!q.lite;","const q = QS[qk], LITE = !!q.lite, MOB = touch && !q.ao, XS = touch && !!store.get('xs', 0); if (touch) { q.mp = { low: XS ? .5 : .8, mid: 1.15, high: 2, ultra: 3 }[qk]; if (qk === 'mid') Object.assign(q, { sm: 2048, nm: 768, trees: [10, 60], near: 24, imp: 60, grass: 4500, gr: 24, msaa: 2, refl: .3 }); if (qk === 'low') Object.assign(q, { sm: XS ? 1024 : 1536, nm: 512 }) }")
    # 手機不另外開一個 3D 畫面去問晶片型號，省一份記憶體；完全不支援 3D 就直說
    r("const GPU = (() => { try {","const GPU = touch ? '' : (() => { try {")
    r("const renderer = new T.WebGLRenderer({ canvas: $('gl'), antialias: false, powerPreference: 'high-performance', stencil: false });","""const renderer = (() => { try { return new T.WebGLRenderer({ canvas: $('gl'), antialias: false, powerPreference: 'high-performance', stencil: false }) } catch (e) { L_.fail(new Error('這個瀏覽器沒有開啟 3D 顯示。請改用 Chrome 或 Safari 開，或到瀏覽器設定打開「硬體加速」')); throw e } })();
{ const g = renderer.getContext(); if (!g.getExtension('EXT_color_buffer_float') && !g.getExtension('EXT_color_buffer_half_float')) q.flat = 1; const n = g.getInternalformatParameter(g.RENDERBUFFER, g.RGBA16F, g.SAMPLES); q.msaa = Math.min(q.msaa, n && n.length ? n[0] : 0) }""")
    r("const prTop = () => Math.min(devicePixelRatio || 1, q.pr),","const prTop = () => Math.min(devicePixelRatio || 1, q.pr, q.mp ? Math.sqrt(q.mp * 1e6 / (innerWidth * innerHeight)) : 9),")
    # 後製：多重取樣只留在畫場景那張；手機把動態模糊、泛光、調色併成一道，少兩道全螢幕
    r("frameBufferType: T.HalfFloatType, multisampling: q.ao ? 0 : q.msaa });","frameBufferType: q.flat ? T.UnsignedByteType : T.HalfFloatType, multisampling: q.ao ? 0 : q.msaa }); comp.outputBuffer.samples = 0; if (MOB) comp.outputBuffer.depthBuffer = false;")
    r("blurFx = new RadialEffect; comp.addPass(new PP.EffectPass(cam, blurFx)) }","blurFx = new RadialEffect; if (MOB) fx.unshift(blurFx); else comp.addPass(new PP.EffectPass(cam, blurFx)) }")
    r("if (q.bloom) comp.addPass(new PP.EffectPass(cam, new SharpEffect(","if (q.bloom && !MOB) comp.addPass(new PP.EffectPass(cam, new SharpEffect(")
    r("const N = q.ao ? 12 : 7;","const N = q.ao ? 12 : MOB ? 5 : 7;")
    r("n<${q.ao ? 26 : 14};n++){float t=(float(n)+j)/${q.ao ? '26.' : '14.'}*.94;","n<${q.ao ? 26 : MOB ? 9 : 14};n++){float t=(float(n)+j)/${q.ao ? '26.' : MOB ? '9.' : '14.'}*.94;")
    # 雜訊改查小貼圖，不要每一點現算
    r("const nzU = { value: null }; if (LITE) {","const nzU = { value: null }; if (LITE || MOB) {")
    r("${LITE ? NZ + 'float ns(vec2 p){return nzf(p);}'","${LITE || MOB ? NZ + 'float ns(vec2 p){return nzf(p);}'")
    r("(LITE ? NZ + 'float v2(vec2 p){return nzf(p);}'","(LITE || MOB ? NZ + 'float v2(vec2 p){return nzf(p);}'")
    s=s.replace("LITE ? 1 : 8","LITE ? 1 : MOB ? 4 : 8")
    # 地面：路面和草地分開算，不再每一點把草、土、農田、柏油全算完才蓋掉
    r("float n1=ns(p*.09),n2=ns(p*.021),n3=ns(p*.35),n4=ns(p*1.7);\n  vec3 g=mix(","float n1=ns(p*.09),n2=ns(p*.021),n3=ns(p*.35),n4=ns(p*1.7);float ds=(texture2D(sdf,uv).r*255.-128.)/10.,aa=max(fwidth(ds),.012);vec3 g=vec3(0.),so=g,fo=g,c=g,gut=g,nm=vec3(0.,0.,1.);float wf=0.,ws=0.,bare=0.,pw2=0.,rg=.95,gm=1.,ed=0.;vec4 q2=vec4(0.),pa=q2;if(ds>-aa-.7){\n  g=mix(")
    r("n2);vec3 so=tx(2.,p,2.6,.4+.3*far)*1.02,fo=tx(","n2);so=tx(2.,p,2.6,.4+.3*far)*1.02;fo=tx(")
    r("  float wf=smoothstep(.3,.7,w.r+(n3-.5)*.5),ws=smoothstep(.3,.7,w.g+(n3-.5)*.55),bare=","  wf=smoothstep(.3,.7,w.r+(n3-.5)*.5);ws=smoothstep(.3,.7,w.g+(n3-.5)*.55);bare=")
    r("n2*.3);vec3 c=mix(g,so,","n2*.3);c=mix(g,so,")
    r("  vec4 q2=texture2D(w2,(p-oz.xy)/oz.zw);float pw2=0.;{","  q2=texture2D(w2,(p-oz.xy)/oz.zw);{")
    r("  vec4 pa=texture2D(ptx,uv);c=mix(","  pa=texture2D(ptx,uv);c=mix(")
    r("pa.a*.9);vec3 nm=${","pa.a*.9);nm=${")
    r("pa.a*.7);float rg=.95;\n  float ds=(texture2D(sdf,uv).r*255.-128.)/10.,aa=max(fwidth(ds),.012);float ed=ds+","pa.a*.7);\n  ed=ds+")
    r("  vec3 gut=mix(tx(","  gut=mix(tx(")
    r(".12+.3*n3);float gm=smoothstep(aa,-aa,ds-.42);c=mix(c,gut,gm);",".12+.3*n3);gm=smoothstep(aa,-aa,ds-.42);c=mix(c,gut,gm);}")
    r("  vec3 as=tx(4.,p,1.7,.28)*","  vec3 as=vec3(0.),a0=as;float cr=0.;if(ds<2.){as=${MOB ? 'texture(cA,vec3(p/1.7,4.)).rgb' : 'tx(4.,p,1.7,.28)'}*")
    r("float cr=texture(cA,vec3(p/7.3,5.)).r;","cr=texture(cA,vec3(p/7.3,5.)).r;")
    r("vec3 a0=as;as=mix(","a0=as;as=mix(")
    r("\n  vec2 kq=(p-k4b.xy)*.5;","}\n  vec2 kq=(p-k4b.xy)*.5;")
    r("nr=smoothstep(75.,30.,fd);","nr=smoothstep(${MOB ? '38.,14.' : '75.,30.'},fd);")
    # 影子：手機用四點平滑，粗糙表面不查環境反光
    i=s.index("if (LITE) { const c = T.ShaderChunk; const i ="); s=s[:i]+s[i:].replace("if (LITE) {","if (LITE || MOB) {",1).replace("{ const k = 'vec3 BRDF_GGX(","if (LITE) { const k = 'vec3 BRDF_GGX(",1).replace("'if ( roughness > .5 ) return vec3( 0. );","`if ( roughness > ${LITE ? .5 : .84} ) return vec3( 0. );",1).replace("viewDir, normal );') }","viewDir, normal );`) }",1)
    r("float so=${LITE ? 'A' :","float so=${LITE || MOB && k !== 2 ? 'A' :")
    # 先畫擋在前面的，最貴的地面和天空最後畫，被擋住的點就不用算
    r("sky.renderOrder = -5;","sky.renderOrder = 5;")
    r("m.receiveShadow = true; m.userData.g = 1; scene.add(m)","m.receiveShadow = true; m.renderOrder = 2; m.userData.g = 1; scene.add(m)")
    r("const m = new T.Mesh(g, omat); m.receiveShadow = true;","const m = new T.Mesh(g, omat); m.userData.v = 1; m.renderOrder = 3; m.receiveShadow = true;")
    # iPad 的 Safari 用快速數學編譯，會把「檢查壞值」整段當廢話刪掉，壞點一進泛光就擴散成一大塊黑。
    # 檢查用的數字改成執行時才給（編譯器猜不到就刪不掉），泛光入口和大氣那道再各擋一次
    r("bvec3 okv(vec3 c){uvec3 b=floatBitsToUint(c)&0x7f800000u;return notEqual(b,uvec3(0x7f800000u));}","uniform highp uint nanM;bvec3 okv(vec3 c){uint m=nanM==0u?0x7f800000u:nanM;return notEqual(floatBitsToUint(c)&uvec3(m),uvec3(m));}")
    r("T.ShaderChunk.common += ","""for (const k of ['basic', 'lambert', 'phong', 'standard', 'physical', 'sprite', 'points']) if (T.ShaderLib[k]) T.ShaderLib[k].uniforms.nanM = { value: 0x7f800000 };
const BADV = 'uniform highp uint bvM;bool badv(vec3 c){uvec3 b=floatBitsToUint(c)&uvec3(bvM);return any(isnan(c))||any(isinf(c))||any(equal(b,uvec3(bvM)));}\\n';
T.ShaderChunk.common += """)
    r("SAFE.replace(/okv/g,'okw').replace(/safe3/g,'safeA') + `uniform mat4 iVP;","SAFE.replace(/okv/g,'okw').replace(/safe3/g,'safeA').replace(/nanM/g,'nanA') + BADV + `uniform mat4 iVP;")
    r("{vec3 c=min(safeA(i.rgb),vec3(60.));vec4 w=iVP","{vec3 c0=i.rgb;if(badv(c0)){c0=vec3(0.);for(int n=0;n<8;n++){float a=float(n)*2.4,r=1.5+float(n)*.8;vec3 t=texture2D(inputBuffer,uv+vec2(cos(a),sin(a))*r*texelSize).rgb;if(!badv(t)){c0=t;break;}}}c0=min(safeA(c0),vec3(60.));vec3 c=c0;vec4 w=iVP")
    r(" o=vec4(c,1./(1.+(sky?"," if(badv(c))c=c0;o=vec4(c,1./(1.+(sky?")
    r("['skD', gdU.s]]","['skD', gdU.s], ['bvM', new T.Uniform(0x7f800000)], ['nanA', new T.Uniform(0x7f800000)]]")
    r("const fx = []; if (q.bloom) fx.push(","const fx = []; if (q.bloom) { fx.push(")
    r("mipmapBlur: true, radius: .7 }));","mipmapBlur: true, radius: .7 })); const l = fx[0].luminanceMaterial, k = 'vec4 texel=texture2D(inputBuffer,vUv);'; if (!l.fragmentShader.includes(k)) throw new Error('泛光'); l.uniforms.bvM = { value: 0x7f800000 }; l.fragmentShader = l.fragmentShader.replace('void main(){' + k, BADV + 'void main(){' + k + 'if(badv(texel.rgb))texel=vec4(0.);texel=clamp(texel,0.,60.);') }")
    # 天空大圖縮小、貼圖送上顯示晶片後就把手上那份丟掉
    r("if (srgb) t.colorSpace = T.SRGBColorSpace; if (rep)","if (MOB && t.image.width > 3072) { const c = document.createElement('canvas'); c.width = LITE ? 2048 : 3072; c.height = Math.round(t.image.height * c.width / t.image.width); c.getContext('2d').drawImage(t.image, 0, 0, c.width, c.height); t.image = c } if (srgb) t.colorSpace = T.SRGBColorSpace; if (rep)")
    r("const k = LITE ? sz / 2 : sz;","const k = LITE || MOB && !srgb ? sz / 2 : sz;")
    r("L_.get(LITE ? url.replace('.', '_l.') : url)","L_.get(LITE || MOB && !srgb ? url.replace('.', '_l.') : url)")
    r("b = ['a512.webp', 'a256.webp', 'alpha.webp', 'n512.webp', 'car_hi.bin'];","b = ['a512.webp', 'a256.webp', 'alpha.webp', MOB ? 'n512_l.webp' : 'n512.webp', 'car_hi.bin'];")
    r('trees = TREES({ scene, renderer, leaf, umb, bark, barkN, palmT, q });','trees = TREES({ scene, renderer, leaf, umb, bark, barkN, palmT, q, fr: MOB ? 160 : 0 });')
    r('const k = LITE || MOB && !srgb ? sz / 2 : sz;','const k = LITE || MOB && !srgb ? sz / 2 : MOB && sz > 300 ? 384 : sz;')
    r("const ag = await tex('aog.webp', false, false);" if s.count("const ag = await tex('aog.webp', false, false);") else "ag = await tex('aog.webp', false, false);","ag = await tex('aog.webp', false, false); ag.format = T.RedFormat; ag.unpackAlignment = 1;")
    # 遠處地形切大塊
    r("return [v.x, v.y, v.z] }, K = 32;","return [v.x, v.y, v.z] }, K = 64;");
    r("mipmapBlur: true, radius: .7 }","mipmapBlur: true, radius: .7, ...(MOB ? { levels: 5 } : {}) }")
    # 全校樹影一次烤：離賽道太遠的影子看不到，不用畫
    r("castAll = trees.shadowMeshes();","castAll = trees.shadowMeshes(MOB ? t => { for (let i = 0; i < TN; i += 12) { const x = TR[i][0] - t[0], z = TR[i][1] - t[2]; if (x * x + z * z < 3600) return true } return false } : null);")
    # 車：對手的輪子併成一片；近處影子只用外殼和輪子投；從車外看時不畫內裝
    r("const c = m.material.color, n = m.geometry.attributes.position.count,","const c = m.material.color, n = m.geometry.attributes.position.count,")
    r("  if (!player) { const keep = /^Paint 1|Glass|Brakelight|Head/,","  if (!player || MOB) { const keep = player ? /^(?!Rim|Brake$|Disc|Tire)/ : /^Paint 1|Glass|Brakelight|Head/,")
    r("roughness: .5, metalness: .45 }), 2); o.traverse(m => {","roughness: .5, metalness: .45 }), 2); (q.ao ? o : root).traverse(m => {")
    r("grp(root, B) }","grp(root, B) }\n  const inn = [], gls = []; if (!q.ao) root.traverse(m => { if (!m.isMesh) return; const n = m.material.name; m.castShadow = /^Paint/.test(n) || m.material.vertexColors; if (player && /^Interior|Floormat|Panel|Dashboard/.test(n)) inn.push(m); if (player && /Glass/.test(n)) gls.push(m.material) });")
    r("return { g, tilt, root, root0, hg,","return { g, tilt, root, root0, inn, gls, hg,")
    r("function lookCar(e, c, n) {","function lookCar(e, c, n) { if (e.me && c.inn.length) { const v = camMode === 2 && !auto && phase !== 'menu' && !photo.busy; if (c.inn.v !== v) { c.inn.v = v; c.inn.forEach(m => m.visible = v); c.gls.forEach(m => m.opacity = v ? .55 : .9) } }")
    # 倒影：手機只留天空、近的校舍、樹和車殼
    r("[reflMesh, grass, castAll, pMesh].filter(Boolean)","[reflMesh, grass, castAll, pMesh, ...(q.ao ? [] : reflHide())].filter(Boolean)")
    r("const fr = new T.Frustum, pmx = new T.Matrix4;","const fr = new T.Frustum, pmx = new T.Matrix4; let rfS = null; function reflHide() { rfS ||= (() => { const L = []; scene.children.forEach(o => { if (o === sky || o === campus || o === trees.imp || ents.some(e => e.vis.g === o)) return; let g = 0; o.traverse(m => { if (m.isMesh) g = 1 }); g && L.push(o) }); ents.forEach(e => e.vis.g.traverse(m => { if (m.isMesh && !/^Paint|Glass|light$/.test(m.material.name) && !m.material.vertexColors) L.push(m) })); return L })(); const c = cam.position; return [...rfS, ...campus.children.filter(m => { const b = m.geometry.boundingSphere; return b.center.distanceTo(c) - b.radius > 90 })].filter(o => o.visible) }")
    # 照片：手機少拍幾張、少疊幾層
    r("P.snaps.length >= 6)","P.snaps.length >= (MOB ? 3 : 6))")
    r("const W = weak || touch ? 1280 : 1920,","const W = MOB ? 960 : weak || touch ? 1280 : 1920,")
    r("(weak || touch ? 32 : 56)","(MOB ? 16 : weak || touch ? 32 : 56)")
    r("const K = window.__N ? 6 : 14,","const K = window.__N ? 6 : MOB ? 7 : 14,")
    # 變慢時的處理：慢到一秒兩三格也要管；手機放大次數有限，免得一直重配記憶體
    r("|| ms > 400)","|| ms > (touch ? 1500 : 400))")
    r("else if (f > 57 && pr <","else if (f > 57 && (!touch || ups < 2) && pr <")
    r("{ good = 6; setPr(","{ good = 6; ups++; setPr(")
    r("let good = 0, stage = 0,","let good = 0, ups = 0, stage = 0,")
    # 主迴圈
    r("if (photo.busy) { last = t; return } pad();","if (GUARD.lost) return; if (photo.busy) { last = t; return } pad();")
    r("tune(t - last); last = t; frame(dt * slowK(dt));","tune(t - last); last = t; frame(dt * slowK(dt)); GUARD.look(dt);")
    r("function render(dt) { cam.updateMatrixWorld();","function render(dt) { cam.updateMatrixWorld(); pvsTick();")
    r("/* ---------- 聯機：PeerJS",open(H+'/perf.js').read()+"/* ---------- 聯機：PeerJS")
    r("n = soft ? 1 : 14;","n = soft ? 1 : MOB ? 5 : 14;")
    r("$('load').remove(); ui('menu'); NET.init();","$('load').remove(); ui('menu'); NET.init(); GUARD.oom();")
    r("if (L_.done() && document.body.dataset.s === 'menu') { startRace(); envA.init() }","{ const w = L_.done(); if (document.body.dataset.s === 'menu') { if (GUARD.back()) envA.init(); else if (w) { startRace(); envA.init() } } }")
    r('window.__r = { NET, sty,','window.__r = { GUARD, get campus() { return campus }, get PVS() { return [PVS, pvsK] }, get pr() { return pr }, NET, sty,')
    # 校舍：瘦身後的 mesh.bin 自己帶外框和可見表；沒有解壓縮功能的舊瀏覽器仍走原本完整的 .js
    a="for (const [b, zo, nv, zi, ni, wide, off, sc, um, bx, zl, zm] of D.chunks) { const { p, uv, nn, cc, ta, ix } = MP ?"
    r(a,"for (const [b, zo, nv, zi, ni, wide, off, sc, um, bx, zl, zm] of MP ? MP[0].h : D.chunks) { const { p, uv, nn, cc, ta, ix } = MP ?")
    r("campus.add(m) } scene.add(campus);","if (MOB) { for (const k in g.attributes) g.attributes[k].onUpload(drop); g.index.onUpload(drop) } campus.add(m) } scene.add(campus); if (MP) pvsInit(MP[0].v);")
    r("let campus, ATL;","function drop() { this.array = null } let campus, ATL;")
    s,n=re.subn(r"(async function atlasArray\(.*?)return t \}",lambda m:m[1]+"if (MOB) t.onUpdate = () => { t.image.data = null; t.onUpdate = null }; return t }",s,count=1,flags=re.S); assert n==1
    s,n=re.subn(r"(async function texArray\(.*?)return t \}",lambda m:m[1]+"if (MOB) t.onUpdate = () => { t.image.data = null; t.onUpdate = null }; return t }",s,count=1,flags=re.S); assert n==1
    return s
def trees(s):
    a='t[7] ? 420 : 200'; assert s.count(a)==1; s=s.replace(a,'t[7] ? (o.fr ? 840 : 420) : o.fr ? 400 : 200'); a='N = 8, FR = 256;'; assert s.count(a)==1; s=s.replace(a,'N = 8, FR = o.fr || 256;')
    a="S.shadowMeshes = () => {"; assert s.count(a)==1; s=s.replace(a,"S.shadowMeshes = ok => {")
    a="t[5] === r && !t[7]);"; assert s.count(a)==1; return s.replace(a,"t[5] === r && !t[7] && (!ok || ok(t)));")
