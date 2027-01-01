/* 先給選單，東西在背景載：下載進度、離線快取、背景執行緒、抓不到就退回舊的 .js */
(() => {
  // 朋友的連結：房號單數是逆向，載入前就先選好路線，不用整個重載
  try { const h = (location.hash.match(/^#(\d{5})$/) || [])[1]; if (h) localStorage.setItem('tnnua-race-dir', JSON.stringify(h % 2 ? 'back' : 'go')) } catch { }
'use strict';
const MAN = '@MAN@', $ = id => document.getElementById(id), touch = matchMedia('(pointer:coarse)').matches;
const st = { get(k, d) { try { return JSON.parse(localStorage.getItem('tnnua-race-' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('tnnua-race-' + k, JSON.stringify(v)) } catch { } } };
const url = f => f + (MAN[f] && MAN[f][1] ? '?v=' + MAN[f][1] : ''), size = f => MAN[f] ? MAN[f][0] : 0;
/* 進度：下載佔六成、組裝佔四成，都照實際完成的量算，只會往前 */
const need = new Set, got = {}; let build = 0, shown = 0, want = false, ready = false, dead = false;
const paint = () => { if (ready || dead) return; let a = 0, b = 0; for (const f of need) { a += Math.min(got[f] || 0, size(f)); b += size(f) } shown = Math.max(shown, Math.min(99, Math.floor((b ? a / b : 0) * 60 + build * 40))); $('goT').textContent = (want ? '好了就出發 ' : '載入中 ') + shown + '%'; $('bar').style.width = shown + '%' };
/* 網址帶著內容代碼的檔案存在瀏覽器裡，下次（還有換路線重開）不用再抓 */
let box = null; const boxP = (async () => { if (window.NYApp) return; try { box = await Promise.race([caches.open('tnnua-race'), new Promise(r => setTimeout(r, 300, null))]) } catch { } })();
const once = {}, get = (f, pri) => once[f] ||= (async () => { need.add(f); await boxP; const u = url(f), keep = box && u !== f; if (keep) try { const h = await box.match(u); if (h) { const b = new Uint8Array(await h.arrayBuffer()); got[f] = size(f); paint(); return b } } catch { }
  let er; for (let n = 0; n < 2; n++) try { got[f] = 0; const r = await fetch(u, pri ? { priority: pri } : {}); if (!r.ok) throw new Error(f + ' ' + r.status); let b; if (r.body) { const rd = r.body.getReader(), L = []; let k = 0; for (; ;) { const { done, value } = await rd.read(); if (done) break; L.push(value); got[f] = k += value.length; paint() } b = new Uint8Array(k); k = 0; for (const c of L) { b.set(c, k); k += c.length } } else b = new Uint8Array(await r.arrayBuffer()); if (size(f) && b.length !== size(f)) throw new Error(f + ' 不完整'); got[f] = size(f); paint(); if (keep) box.put(u, new Response(b)).catch(() => { }); return b } catch (e) { er = e; if (!n) await new Promise(r => setTimeout(r, 300)) }
  need.delete(f); throw er })();
const jsP = {}, js = f => jsP[f] ||= new Promise((r, j) => { const s = document.createElement('script'); s.src = url(f); s.onload = () => { got[f] = size(f); paint(); r() }; s.onerror = () => j(new Error(f)); document.head.append(s) }), hint = f => { need.add(f); const l = document.createElement('link'); l.rel = 'preload'; l.as = 'script'; l.href = url(f); document.head.append(l) };
/* 背景執行緒：開不起來或做不到的事就在主執行緒做 */
const kit = UNPACK(), WK = []; let wn = 0, wi = 0; const wait = {};
const wOK = (async () => { try { const src = URL.createObjectURL(new Blob(['(' + 'globalThis.UNPACK=' + UNPACK + ');const K=UNPACK();postMessage("ok");onmessage=async e=>{const [i,f,z,a]=e.data;try{if(z)a[0]=await K.gunzip(a[0]);const r=await K[f](...a),T=[];(Array.isArray(r)?r.flatMap(o=>Object.values(o)):[r]).forEach(v=>v.buffer&&T.push(v.buffer));postMessage([i,r],[...new Set(T)])}catch(x){postMessage([i,null,String(x)])}}'], { type: 'text/javascript' }));
  await Promise.all([0, 1].slice(0, (navigator.hardwareConcurrency || 2) > 2 ? 2 : 1).map(() => new Promise((r, j) => { const w = new Worker(src); w.onerror = () => j(1); setTimeout(j, 4000); w.onmessage = e => { w.onmessage = e => { const [i, v, er] = e.data, q = wait[i]; delete wait[i]; v ? q[0](v) : q[1](er) }; w.onerror = null; WK.push(w); r() } }))); return true } catch { return WK.length > 0 } })();
const work = async (f, z, ...a) => { if (await wOK) try { return await new Promise((r, j) => { wait[++wn] = [r, j]; WK[f === 'mesh' || f === 'car' ? 0 : ++wi % WK.length].postMessage([wn, f, z, a]) }) } catch { } if (z) a[0] = await kit.gunzip(a[0]); return kit[f](...a) };
const L = window.__L = {
  get, js, url, work, st, size, need,
  expect(add, drop) { drop.forEach(f => need.delete(f)); add.forEach(f => need.add(f)); paint() },
  /* 抓不到就給 null，呼叫的人改用原本的圖檔網址 */
  async blob(f) { try { return new Blob([await get(f)], { type: /png$/.test(f) ? 'image/png' : /jpg$/.test(f) ? 'image/jpeg' : 'image/webp' }) } catch { return null } },
  step(k) { build = Math.max(build, k); paint() },
  get want() { return want }, get ready() { return ready },
  done() { ready = true; $('go').classList.remove('ld'); $('goT').textContent = '出發'; const p = $('poster'); p.classList.add('off'); setTimeout(() => p.remove(), 700); late.splice(0).forEach(f => f()); for (const f in once) delete once[f]; box?.keys().then(K => { const ok = new Set(Object.keys(MAN).map(f => new URL(url(f), location.href).href)); K.forEach(r => ok.has(r.url) || box.delete(r)) }).catch(() => { }); const w = want; want = false; return w },
  fail(e) { dead = true; console.error(e); $('go').classList.remove('ld'); $('loadT').textContent = '載入失敗：' + (e && e.message || e); $('goT').textContent = '重新載入' },
  /* 聲音這類不急的，畫面好了才抓 */
  after(f) { ready ? f() : late.push(f) },
  tap() { if (dead) return location.reload(); want = !want; if (want && dirOff()) return again(); paint() }
}, late = [];
/* 選單先能用；選了什麼先記著，組裝完再套 */
const again = () => { try { sessionStorage.setItem('tnnua-race-go', want ? 1 : '') } catch { } location.reload() }, dirOff = () => window.__rev !== undefined && (st.get('dir', 'go') === 'back') !== window.__rev; L.dirOff = dirOff; L.again = again;
try { want = !!sessionStorage.getItem('tnnua-race-go'); sessionStorage.removeItem('tnnua-race-go') } catch { }
let dT; const seg = (id, O, k, d) => { const h = $(id), dr = () => h.replaceChildren(...Object.entries(O).map(([v, n]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = n; b.setAttribute('aria-pressed', String(id === 'mDrv' ? (st.get(k, d) ? 'ai' : 'me') : st.get(k, d)) === v); b.onclick = () => { st.set(k, id === 'mDrv' ? (v === 'ai' ? 1 : 0) : v); dr(); if (k === 'dir') { clearTimeout(dT); dT = setTimeout(() => { if (dirOff()) again() }, 900) } }; return b })); dr() };
seg('mDir', { go: '去程：五宿出發', back: '回程：湖邊出發' }, 'dir', 'go'); seg('mMode', { race: '跟對手比', solo: '自己跑' }, 'mode', 'race'); seg('mDrv', { me: '我來開', ai: 'AI 代操' }, 'auto', 0); seg('mDiff', { easy: '輕鬆', mid: '普通', hard: '困難' }, 'diff', 'mid'); seg('mTime', { day: '白天', dusk: '傍晚', night: '晚上' }, 't', 'dusk'); seg('mWet', { dry: '乾燥', wet: '下雨' }, 'wet', 'wet'); $('go').onclick = L.tap;
/* 開抓。畫質要等 race.js 看過顯示晶片才確定，這裡先猜，只影響進度的分母 */
/* 上次開到一半被系統關掉就自動降一級；記憶體 2GB 以下的手機直接用陽春、4GB 用省電。網址加 ?lite 一定是陽春 */
if (/[?&]lite\b/.test(location.search)) st.set('q', 'mini');
if (touch) { const l = st.get('live', 0), o = ['ultra', 'high', 'mid', 'low', 'mini'], i = o.indexOf(l); if (i >= 0 && !window.__test) { if (i < 4) { st.set('qa', o[i + 1]); st.set('q', null) } else st.set('xs', 1) } st.set('live', 0) }
const gb = navigator.deviceMemory || 8; L.auto = gb <= 2 ? 'mini' : gb <= 4 ? 'low' : 'mid';
const q0 = window.__q || st.get('q', st.get('qa', touch ? L.auto : 'high')), mini = q0 === 'mini', lo = q0 === 'low' || mini,  A = lo ? ['a512_l.webp', 'a256_l.webp', 'alpha_l.webp'] : ['a512.webp', 'a256.webp', 'alpha.webp', touch && q0 === 'mid' ? 'n512_l.webp' : 'n512.webp', 'car_hi.bin'];
['vendor.js', 'trees.js', 'race.js'].forEach(hint); { const b = $('miniB'); b.textContent = mini ? '現在是陽春版，改回一般畫質' : '手機會卡？改用陽春版'; b.onclick = () => { if (mini) { st.set('q', null); st.set('qa', L.auto === 'mini' ? 'low' : L.auto); st.set('xs', 0) } else st.set('q', 'mini'); location.replace(location.pathname + location.hash) } }
const TX = [...(mini ? [] : ['aov.webp', 'tex/bark_brown_02_normal.jpg', 'tex/grass_n.jpg', 'tex/soil_n.jpg', 'tex/forest_n.jpg', 'tex/asph_n.jpg']), 'aog.webp', 'paint.webp', 'leaf.webp', 'decal.webp', 'tex/leaf.webp', 'tex/umb.webp', 'tex/plants.webp', ...['bark_brown_02_albedo', 'palm_tree_bark_albedo', 'grass', 'grass2', 'soil', 'forest', 'asph', 'crack'].map(n => `tex/${n}.jpg`), `sky/${st.get('t', 'dusk')}.jpg`]; L.expect([...A, ...TX, mini ? 'mesh_s.bin' : 'mesh.bin', 'car_lo.bin', 'data.bin'], []);
const orOld = async (p, ...old) => { try { return await p } catch { old.forEach(f => need.add(f)); for (const f of old) await js(f); return null } }, noDS = typeof DecompressionStream === 'undefined', bin = f => noDS ? Promise.reject(new Error(f)) : get(f);
const dataP = orOld(bin('data.bin').then(async b => { window.DATA = kit.data(await kit.gunzip(b)) }), 'data.js');
L.mesh = orOld(bin(mini ? 'mesh_s.bin' : 'mesh.bin').then(b => work('mesh', 1, b)), 'mesh0.js', 'mesh1.js', 'meshopt.js'); const car = f => orOld(bin(f).then(b => work('car', 1, b)), 'car.js').then(b => b || window.CARB[f === 'car_lo.bin' ? 'lo' : 'hi']); L.carLo = car('car_lo.bin'); L.car = car; TX.forEach(f => get(f).catch(() => { })); for (const p of [L.mesh, L.carLo]) p.catch(() => { });
Promise.all([js('vendor.js'), dataP]).then(() => js('trees.js')).then(() => js('race.js')).catch(L.fail); paint();
})();
