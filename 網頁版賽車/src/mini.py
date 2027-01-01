# 陽春畫質：接在 perf.patch 後面
import os
H=os.path.dirname(os.path.abspath(__file__)); rd=lambda f:open(H+'/'+f).read()
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    r("const QS = { low: {","const QS = { mini: { n: '陽春', pr: 1, sm: 512, nm: 256, trees: [1, 9], near: 0, imp: 20, grass: 0, gr: 8, ao: 0, bloom: 0, msaa: 0, refl: 0, lite: 1, mini: 1 }, low: {")
    r("const o = ['ultra', 'high', 'mid', 'low'], i = o.indexOf(k); if (i < 3)","const o = ['ultra', 'high', 'mid', 'low', 'mini'], i = o.indexOf(k); if (i < 4)")
    r("const o = ['ultra', 'high', 'mid', 'low'], i = o.indexOf(qk); if (i < 3)","const o = ['ultra', 'high', 'mid', 'low', 'mini'], i = o.indexOf(qk); if (i < (touch ? 4 : 3))")
    # 上次當掉的判斷搬到 load.js（要在決定抓哪些檔案之前）
    r(" if (touch) { const l = store.get('live', 0); if (l && !window.__test) lower(l); store.set('live', 0) }","")
    r("touch ? 'mid' : 'high')); if (window.__q)","touch ? L_.auto : 'high')); if (window.__q)")
    r("LITE = !!q.lite, MOB","LITE = !!q.lite, MINI = !!q.mini, MOB")
    r("q.mp = { low: XS ? .5 : .8,","q.mp = { mini: XS ? .2 : .36, low: .8,")
    r("if (qk === 'low') Object.assign(q, { sm: XS ? 1024 : 1536, nm: 512 }) }","if (qk === 'low') Object.assign(q, { sm: 1536, nm: 512 }) }\n"+rd('mini.js'))
    r("prFit(weak ? .8 : { low: 1.6,","prFit(weak ? .8 : { mini: .5, low: 1.6,")
    r("renderer.shadowMap.enabled = true;","renderer.shadowMap.enabled = !MINI;")
    r("renderer.toneMapping = T.NoToneMapping;","renderer.toneMapping = MINI ? T.ACESFilmicToneMapping : T.NoToneMapping;")
    r("sun.shadow.autoUpdate = false;","if (MINI) near_.visible = false; sun.shadow.autoUpdate = false;")
    r("new T.PerspectiveCamera(58, 1, .25, 3200)","new T.PerspectiveCamera(58, 1, .25, MINI ? 620 : 3200)")
    r("let comp, ao, passP; function composer() {","let comp, ao, passP; function composer() { if (MINI) { comp = { inputBuffer: null, setSize() { }, render() { renderer.toneMappingExposure = gradeU.get('ex').value; renderer.setRenderTarget(null); renderer.clear(); renderer.render(scene, cam) } }; return }")
    # 天光：沒有環境反射圖，用上下兩色的天光補
    r("envRT?.dispose(); envRT = pm.fromScene(s, 0, .1, 100);","if (!MINI) { envRT?.dispose(); envRT = pm.fromScene(s, 0, .1, 100) }")
    r("scene.environment = envRT.texture;","if (MINI) { const w = rainy(); amb.intensity = { day: 3.1, dusk: 2.3, night: 1.5 }[k]; amb.color.set({ day: '#cfe0f5', dusk: '#c9c3d2', night: '#7f97d8' }[k]); amb.groundColor.set({ day: '#8d8a72', dusk: '#6f6a66', night: '#2c3448' }[k]); if (w) amb.intensity *= 1.15; if (k === 'dusk') sun.color.lerp(new T.Color(1, 1, 1), .38); scene.fog.density = Math.max(c.fd, k === 'night' ? .0034 : .0027) } else scene.environment = envRT.texture;")
    r("l.visible = on; l.intensity = on ? 1000 *","l.visible = on && !(MINI && l !== headS[0]); l.intensity = on ? (MINI ? 1700 : 1000) *")
    # 貼圖都用小張，立體光影資料不載
    r("if (MOB && t.image.width > 3072) {","if (MINI && t.image.width > (/^sky/.test(u) ? 2048 : 1024) || MOB && t.image.width > 3072) {")
    r("c.width = LITE ? 2048 : 3072;","c.width = MINI ? /^sky/.test(u) ? 2048 : 1024 : LITE ? 2048 : 3072;")
    r("c.width = w; c.height = h; f(c.getContext('2d'), w, h);","const z = MINI && w >= 512 ? .5 : 1; c.width = w * z; c.height = h * z; { const x = c.getContext('2d'); if (z < 1) x.scale(z, z); f(x, w, h) }")
    r("async function texArray(urls, srgb) { const n = 512,","async function texArray(urls, srgb) { if (MINI && !srgb) return null; const n = MINI ? 256 : 512,")
    r("async function loadAO() {","async function loadAO() { if (MINI) return;")
    r("tex('tex/bark_brown_02_normal.jpg', false)","MINI ? null : tex('tex/bark_brown_02_normal.jpg', false)")
    r("fr: MOB ? 160 : 0 }","fr: MINI ? 112 : MOB ? 160 : 0 }")
    r("function lit(m, k = 0) { if (m.userData.lit) return m;","function lit(m, k = 0) { if (MINI) { if (!m.userData.lit) { m.userData.lit = 1; const f = m.onBeforeCompile, own = Object.prototype.hasOwnProperty.call(m, 'onBeforeCompile'), key = own ? m.customProgramCacheKey() : ''; if (own) { m.onBeforeCompile = (s, r) => { f.call(m, s, r); s.uniforms.nightA = nightU; s.fragmentShader = 'uniform float nightA;\\n' + s.fragmentShader }; m.customProgramCacheKey = () => 'mini' + key } } return m } if (m.userData.lit) return m;")
    r("const mkG = (st, wt, pt, sz) => {","const mkG = (st, wt, pt, sz) => { "+rd('mini_g.js'))
    # 校舍：一張貼圖乘顏色就好
    r("solid.onBeforeCompile = s => { Object.assign(s.uniforms, U); VS(s);","solid.onBeforeCompile = s => { Object.assign(s.uniforms, U); VS(s); if (MINI) { s.fragmentShader = 'uniform highp sampler2DArray A5,A2;varying vec4 vC;varying vec2 vU;flat varying vec3 vA;varying vec3 vP,vM;\\n' + s.fragmentShader.replace('#include <map_fragment>', 'int L=int(vA.x+.5),bits=int(vA.z+.5);vec2 dx=dFdx(vU),dy=dFdy(vU);vec3 al=vec3(1.);if(L<64)al=textureGrad(A5,vec3(vU,float(L)),dx,dy).rgb;else if(L<250)al=textureGrad(A2,vec3(vU,float(L-64)),dx,dy).rgb;diffuseColor.rgb=vC.rgb*al;float gl=float(bits&1);if(gl>.5)diffuseColor.rgb=vec3(.05,.07,.08);').replace('#include <emissivemap_fragment>', 'if(nightA>.01){float hz=dot(vP.xz,normalize(vec2(-vM.z,vM.x)+1e-4));totalEmissiveRadiance+=gl>.5?vec3(1.,.72,.38)*step(.55,fract(sin(dot(floor(vec2(hz/3.4,vP.y/3.1)),vec2(12.9898,78.233)))*43758.5453))*nightA*.9:diffuseColor.rgb*float(bits>>4)*1.3*nightA;}'); return }")
    r("castAll = trees.shadowMeshes(","castAll = MINI ? null : trees.shadowMeshes(")
    r("castAll.visible = false; scene.add(castAll);","if (castAll) { castAll.visible = false; scene.add(castAll) }")
    # 車：整台併成一片，底下墊一塊假影子
    r("const keep = player ? /^(?!Rim|Brake$|Disc|Tire)/ :","const keep = MINI ? /^Paint 1|Glass|Brakelight|Head/ : player ? /^(?!Rim|Brake$|Disc|Tire)/ :")
    r("  const inn = [], gls = [];","  if (MINI) { const s = new T.Mesh(blobG, blobM); s.position.y = .05; s.renderOrder = 4; g.add(s) }\n  const inn = [], gls = [];")
    r("function makeCar(src, color, player) {","const blobG = new T.PlaneGeometry(2.9, 5.6).rotateX(-Math.PI / 2), blobM = !MINI ? null : new T.MeshBasicMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, map: cvs(64, 128, x => { x.filter = 'blur(7px)'; x.fillStyle = 'rgba(0,0,0,.75)'; x.fillRect(12, 12, 40, 104) }) });\nfunction makeCar(src, color, player) {")
    r("P.snaps.length >= (MOB ? 3 : 6))","P.snaps.length >= (MINI ? 0 : MOB ? 3 : 6))")
    r("const n = qk === 'low' ? 0 :","const n = LITE ? 0 :"); r("const n = { low: 1500,","const n = { mini: 450, low: 1500,"); r("{ low: [26, .4],","{ mini: [16, .22], low: [26, .4],")
    r("const PN = LITE ? 340","const PN = MINI ? 90 : LITE ? 340")
    r("const lo = Math.min(prTop(), prFit(weak ? .45 : touch ? .45 : .8));","const lo = Math.min(prTop(), prFit(MINI ? .16 : weak ? .45 : touch ? .45 : .8));")
    r("n = soft ? 1 : MOB ? 5 : 14;","n = soft ? 1 : MINI ? 3 : MOB ? 5 : 14;")
    # 遠處的路障不送出去
    r("const { m, L } = obM[t]; L.forEach((o, i) => { oS","const { m, L } = obM[t]; let n = 0; L.forEach((o, i) => { if (MINI) { if ((o.x - cam.position.x) ** 2 + (o.z - cam.position.z) ** 2 > 19600) return; i = n++ } oS")
    r("oQ.setFromEuler(oE), oS)) }); m.instanceMatrix.needsUpdate = true }","oQ.setFromEuler(oE), oS)) }); if (MINI) m.count = n; m.instanceMatrix.needsUpdate = true }")
    # 車燈光圈邊緣的黑點
    r("+ T.ShaderChunk.opaque_fragment;\n","+ T.ShaderChunk.opaque_fragment;\n"+rd('lamp.js'))
    r("new T.SpotLight(0xfff0d8, 0, 95, .17, .6, 1.3)","new T.SpotLight(0xfff0d8, 0, 95, .25, 1, 1.3)")
    # 手機 App 版（window.NYApp 由外殼提供）：分享公開網址、照片存進相簿、返回鍵
    r("const u = location.origin + location.pathname + '#' + N.room; try { if (touch","const app = window.NYApp, u = (app ? 'https://wwu28611-gif.github.io/nanyi-race/' : location.origin + location.pathname) + '#' + N.room; try { if (app) app.share('南藝賽車大賽，房號 ' + N.room + '，點連結一起跑 ' + u); else if (touch")
    r("type: 'image/jpeg' }); if (touch &&","type: 'image/jpeg' }); if (window.NYApp) { const d = new FileReader; d.onload = () => toast(NYApp.save(d.result.split(',')[1], n) ? '存到相簿了' : '存不了，改用手機截圖'); d.readAsDataURL(f); return } if (touch &&")
    r("window.__r = { GUARD,","window.__back = () => { if (!$('pv').hidden) { $('pv').hidden = true; return 1 } const u = document.body.dataset.s; if (phase === 'race' || phase === 'count') { if (NET.live && !paused) return 1; pause(); return 1 } if (u === 'net') { NET.leave(); ui('menu'); return 1 } if (u === 'result') { $('pHome').click(); return 1 } return 0 };\nwindow.__r = { GUARD,")
    return s
def html(h):
    a='<p id="loadT" role="status"></p>'; assert h.count(a)==1; h=h.replace(a,'<button id="miniB" type="button"></button>'+a)
    a='</style>'; assert h.count(a)==1; return h.replace(a,'#miniB{min-height:44px;padding:0;border:0;background:none;color:#fff;font:500 15px "Noto Sans TC",sans-serif;text-decoration:underline;text-underline-offset:4px;text-align:left;touch-action:manipulation}@media(min-aspect-ratio:1/1) and (max-height:560px){#miniB{grid-column:1/-1}}@media(pointer:fine){#miniB{display:none}}</style>')
