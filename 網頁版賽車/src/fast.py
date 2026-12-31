# 載入加速：抓 .bin、背景執行緒拆檔、選單先出來。全部用取代的，cine.js/game.js 不用動
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    r("const T = THREE, D = window.DATA,","const L_ = window.__L, CIB = window.createImageBitmap?.bind(window), u16 = b => { if (typeof b !== 'string') return b; const s = atob(b), a = new Uint16Array(s.length / 2); for (let i = 0; i < a.length; i++) a[i] = s.charCodeAt(2 * i) | s.charCodeAt(2 * i + 1) << 8; return a };\nconst T = THREE, D = window.DATA,")
    # 只抓這個畫質用得到的
    r("LITE = !!q.lite;","LITE = !!q.lite; { const a = ['a512_l.webp', 'a256_l.webp', 'alpha_l.webp'], b = ['a512.webp', 'a256.webp', 'alpha.webp', 'n512.webp', 'car_hi.bin']; L_.expect(LITE ? a : b, LITE ? b : a); (LITE ? a : b.slice(0, 4)).forEach(f => L_.get(f).catch(() => { })) } const carHi = LITE ? null : L_.car('car_hi.bin'); carHi?.catch(() => { });")
    # 地形資料
    r("const b = atob(D.h), n = b.length / 2, a = new Float32Array(n); for (let i = 0; i < n; i++)a[i] = (b.charCodeAt(2 * i) | b.charCodeAt(2 * i + 1) << 8) / 100 + D.h0;","const b = u16(D.h), n = b.length, a = new Float32Array(n); for (let i = 0; i < n; i++)a[i] = b[i] / 100 + D.h0;")
    r("const b = atob(O.h), n = b.length / 2, a = new Float32Array(n); for (let i = 0; i < n; i++)a[i] = (b.charCodeAt(2 * i) | b.charCodeAt(2 * i + 1) << 8) / 100 + O.h0;","const b = u16(O.h), n = b.length, a = new Float32Array(n); for (let i = 0; i < n; i++)a[i] = b[i] / 100 + O.h0;")
    # 圖片
    r("const img = src => new Promise(","const img = async src => { if (CIB && !/^data:/.test(src)) try { const b = await L_.blob(src); if (b) return await CIB(b) } catch { } return img0(src) }, img0 = src => new Promise(")
    r("async function gray(b64, w, h) { ","async function gray(b64, w, h) { if (typeof b64 !== 'string') return L_.work('gray', 0, b64, w, h); ")
    r("new Promise((r, j) => tl.load(u, t => {","L_.blob(u).then(B => new Promise((r, j) => tl.load(B ? URL.createObjectURL(B) : L_.url(u), t => { if (B) URL.revokeObjectURL(t.image.src);")
    r("loaded++; if ($('bar')) $('bar').style.width = Math.min(100, loaded / 26 * 100) + '%'; r(t) }, undefined, () => j(new Error(u))));","loaded++; r(t) }, undefined, () => j(new Error(u)))));")
    r("for (let i = 0; i < urls.length; i++) { const im = await img(urls[i]);","const ims = await Promise.all(urls.map(img)); for (let i = 0; i < urls.length; i++) { const im = ims[i];")
    r("async function loadAO() { const im = await img('aov.webp'), { vx, vy, vz } = D.ao, c =","async function loadAO() { const { vx, vy, vz } = D.ao; let o; try { o = await L_.work('ao', 0, await L_.get('aov.webp'), vx, vy, vz) } catch { const im = await img0(L_.url('aov.webp')), c =")
    r("d = x.getImageData(0, 0, c.width, c.height).data, o = new Uint8Array(vx * vy * vz);","d = x.getImageData(0, 0, c.width, c.height).data; o = new Uint8Array(vx * vy * vz);")
    r("o[(l * vz + j) * vx + i] = d[((Y + j) * c.width + X + i) * 4] } const t = new T.Data3DTexture","o[(l * vz + j) * vx + i] = d[((Y + j) * c.width + X + i) * 4] } } const t = new T.Data3DTexture")
    r("const im = await img(url), c = document.createElement('canvas'), k = qk === 'low' ? sz / 2 : sz;","const k = LITE ? sz / 2 : sz; let o = null; try { o = await L_.work('atlas', 0, await L_.get(LITE ? url.replace('.', '_l.') : url), n, k, cols) } catch { } if (!o) { const im = await img0(L_.url(url)), c = document.createElement('canvas');")
    r("const o = new Uint8Array(k * k * 4 * n);","o = new Uint8Array(k * k * 4 * n);")
    r("c.width = c.height = 0; loaded++;","c.width = c.height = 0 } loaded++;")
    # 校舍貼圖一開場就在背景拆；省電畫質不看法線圖
    r("let campus; async function buildCampus() { const [A5, A2, NN, AL, leaf, dec] = await Promise.all([","let campus, ATL; const atlases = () => Promise.all([")
    r("atlasArray('n512.webp', D.nn, 512, 5, false)","LITE ? (t => (t.needsUpdate = true, t))(new T.DataArrayTexture(new Uint8Array([128, 128, 255, 255]), 1, 1, 1)) : atlasArray('n512.webp', D.nn, 512, 5, false)")
    r("tex('leaf.webp', true, true), tex('decal.webp', true, false)]);","tex('leaf.webp', true, true), tex('decal.webp', true, false)]); async function buildCampus() { const [A5, A2, NN, AL, leaf, dec] = await ATL; ATL = null;")
    r("const bs = atob(window.MESHB.join('')),","const MP = await L_.mesh; L_.mesh = null; const bs = MP ? '' : atob(window.MESHB.join('')),")
    a=s.index("const u8 = new Uint8Array(nv * 24), ab = u8.buffer"); b=s.index("g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(nn, 4, true));",a)
    s=s[:a]+"const { p, uv, nn, cc, ta, ix } = MP ? MP[campus.children.length] : (() => { "+s[a:b]+"return { p, uv, nn, cc, ta, ix } })(), g = new T.BufferGeometry; "+s[b:]
    # 車
    r("const gltf = async b => { const bs = atob(b), ab = new Uint8Array(bs.length); for (let i = 0; i < ab.length; i++) ab[i] = bs.charCodeAt(i);","const gltf = async b => { let ab = b; if (typeof b === 'string') { const bs = atob(b); ab = new Uint8Array(bs.length); for (let i = 0; i < ab.length; i++) ab[i] = bs.charCodeAt(i) }")
    r("const lo = await gltf(CARB.lo), hi = qk === 'low' ? lo : await gltf(CARB.hi);","const lo = await gltf(await L_.carLo), hi = LITE ? lo : await gltf(await carHi);")
    # 水波法線：同一格不要算四次
    r("const H = (i, j) => W.reduce((s, [a, b, p, m]) => s + Math.sin((i * a + j * b) / w * TAU + p) * m, 0);","const HH = new Float64Array((w + 2) * (h + 2)); for (let j = -1; j <= h; j++) for (let i = -1; i <= w; i++) { let s = 0; for (const [a, b, p, m] of W) s += Math.sin((i * a + j * b) / w * TAU + p) * m; HH[(j + 1) * (w + 2) + i + 1] = s } const H = (i, j) => HH[(j + 1) * (w + 2) + i + 1];")
    r("const scene = new T.Scene, cam =","renderer.debug.checkShaderErrors = !!window.__q; const scene = new T.Scene, cam =")
    r("const REV = store.get('dir', 'go') === 'back',","const REV = window.__rev = store.get('dir', 'go') === 'back',")
    # 不急的聲音等畫面好了再抓
    r("setTimeout(() => document.head.append(s), 800)","L_.after(() => document.head.append(s))")
    # 組裝順序：等校舍下載的時候先種樹
    r("const say = m => { $('loadT').textContent = m; return new Promise(r => setTimeout(r, 15)) }; SDF = await gray(D.sdf, D.sw, D.sh); CLS = await gray(D.cls, D.cw, D.ch); OSD = await gray(O.sdf, O.sw, O.sh); OCL = await gray(O.cls, O.cw, O.ch); gmask = { w: D.gm[0], h: D.gm[1], d: await gray(D.gm[2], D.gm[0], D.gm[1]) }; await loadAO();",
      "const say = m => { L_.step({ '鋪賽道': .1, '種樹': .25, '搬校舍': .35, '發車': .55, '準備畫面': .75 }[m] || 0); return new Promise(r => setTimeout(r)) }; ATL = atlases(); ATL.catch(() => { }); { const M = await Promise.all([gray(D.sdf, D.sw, D.sh), gray(D.cls, D.cw, D.ch), gray(O.sdf, O.sw, O.sh), gray(O.cls, O.cw, O.ch), gray(D.gm[2], D.gm[0], D.gm[1]), loadAO()]); [SDF, CLS, OSD, OCL] = M; gmask = { w: D.gm[0], h: D.gm[1], d: M[4] } }")
    TR="trees = TREES({ scene, renderer, leaf, umb, bark, barkN, palmT, q }); trees.R = q.imp; trees.build(D.t_trees);"
    r("await say('種樹'); "+TR,""); r("await say('搬校舍'); await buildCampus();","await say('種樹'); "+TR+" await say('搬校舍'); await buildCampus();")
    # 選單先開著，載入中改過的選項在這裡套上
    r("setWet(wetK); await setT(curT); initCube();","do { mode = store.get('mode', mode); diff = store.get('diff', diff); auto = store.get('auto', auto) ? 1 : 0; curT = store.get('t', curT); wetK = store.get('wet', wetK); setWet(wetK); await setT(curT) } while (store.get('t', curT) !== curT || store.get('wet', wetK) !== wetK); mode = store.get('mode', mode); diff = store.get('diff', diff); auto = store.get('auto', auto) ? 1 : 0; initCube();")
    r("$('go').onclick = () => startRace();","$('go').onclick = () => L_.ready ? startRace() : L_.tap();")
    r("await say('準備畫面'); if (!window.__test) {","await say('準備畫面'); let sig, wn = 0; do { sig = curT + wetK; if (!window.__test) {")
    r("a + 30, 0, 1.2); await new Promise(r => setTimeout(r)) }","a + 30, 0, 1.2); L_.step(.85 + .15 * i / n); await new Promise(r => setTimeout(r)) }")
    r("renderer.setPixelRatio(p0); sizeN() } gpuTip(); $('load').remove(); ui('menu'); if (!window.__test) requestAnimationFrame(loop) }","renderer.setPixelRatio(p0); sizeN() } } while (sig !== curT + wetK && ++wn < 2); gpuTip(); if (L_.dirOff()) return L_.again(); $('load').remove(); ui('menu'); if (!window.__test) requestAnimationFrame(loop); L_.after(() => L_.js('sfx.js').then(() => { if (AC) sfx.load() }, () => { })); if (L_.done()) { startRace(); envA.init() } }")
    r("boot().catch(e => { $('loadT').textContent = '載入失敗：' + e.message; console.error(e) });","boot().catch(L_.fail);")
    return s
