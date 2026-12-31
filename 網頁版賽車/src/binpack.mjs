/* 把 site/ 裡的 data.js、mesh0.js、mesh1.js、car.js 重新包成比較小的 .bin（無損，只是換排法再 gzip）。
   用法：node binpack.mjs    來源檔有換過就要重跑一次；.js 原檔留著當備援 */
import fs from 'fs'; import crypto from 'crypto'; import { execFileSync } from 'child_process'; import sharp from 'sharp'; import { MeshoptDecoder as MD } from 'meshoptimizer';
import { fileURLToPath } from 'url'; import path from 'path'; process.chdir(path.dirname(fileURLToPath(import.meta.url))); await MD.ready;
const S = f => fs.readFileSync('site/' + f, 'utf8'), win = {}; for (const f of ['data.js', 'mesh0.js', 'mesh1.js', 'car.js']) new Function('window', S(f))(win);
await import('./unpack.js'); const kit = globalThis.UNPACK();
const zz = d => ((d << 1) ^ (d >> 31)) & 0xffff, LAG = 16;
/* 一欄 16 位元數字：跟前 16 筆裡一樣的就記「往回第幾筆」，不然記差值 */
function col(get, n, o) { for (let i = 0; i < n; i++) { const x = get(i); let k = 1; while (k <= LAG && k <= i && get(i - k) !== x) k++; if (k <= LAG && k <= i) o[0].push(k - 1); else { o[0].push(255); const d = zz((x - (i ? get(i - 1) : 0)) << 16 >> 16); o[1].push(d & 255); o[2].push(d >> 8) } } }
class Bytes { constructor() { this.a = new Uint8Array(1 << 16); this.n = 0 } push(v) { if (this.n === this.a.length) { const b = new Uint8Array(this.n * 2); b.set(this.a); this.a = b } this.a[this.n++] = v } get buf() { return Buffer.from(this.a.buffer, 0, this.n) } }
const trio = () => [new Bytes, new Bytes, new Bytes];
function out(name, head, streams) { const j = Buffer.from(JSON.stringify({ ...head, len: streams.map(s => s.length) })), h = Buffer.alloc(4); h.writeUInt32LE(j.length); const raw = Buffer.concat([h, j, ...streams]); fs.writeFileSync('/tmp/_bp.raw', raw); execFileSync('python3', ['-c', `
import gzip
d=open('/tmp/_bp.raw','rb').read()
try:
    import zopfli.gzip as z; o=z.compress(d,numiterations=5)
except ImportError: o=gzip.compress(d,9,mtime=0)
assert gzip.decompress(o)==d; open('site/${name}','wb').write(o)`]); console.log(name, raw.length, '->', fs.statSync('site/' + name).size); return raw }
const same = (a, b, m) => { if (a.length !== b.length || Buffer.compare(Buffer.from(a.buffer, a.byteOffset, a.byteLength), Buffer.from(b.buffer, b.byteOffset, b.byteLength))) throw new Error('還原後不一樣：' + m) };

/* 校舍 */
{ const z = Buffer.from(win.MESHB.join(''), 'base64'), C = win.DATA.chunks, P = [0, 1, 2, 3, 4].map(trio), N = [new Bytes, new Bytes], Q = Array.from({ length: 7 }, () => new Bytes), I = [new Bytes, new Bytes], ref = [];
  for (const [b, zo, nv, zi, ni, wide, off, sc, um, bx, zl, zm] of C) { const v = new Uint8Array(nv * 24), ib = new Uint8Array(ni * (wide ? 4 : 2)); MD.decodeVertexBuffer(v, nv, 24, z.subarray(zo, zo + zl)); MD.decodeIndexBuffer(ib, ni, wide ? 4 : 2, z.subarray(zi, zi + zm)); const d = new DataView(v.buffer), ix = wide ? new Uint32Array(ib.buffer) : new Uint16Array(ib.buffer); ref.push([d, v, ix]);
    for (let i = 0; i < nv; i++) if (v[i * 24 + 6] | v[i * 24 + 7] | v[i * 24 + 11] | v[i * 24 + 23]) throw new Error('有沒存到的欄位');
    [0, 2, 4, 12, 14].forEach((o, c) => col(i => d.getInt16(i * 24 + o, true), nv, P[c])); const g = i => v[i * 24 + 8] | v[i * 24 + 9] << 8 | v[i * 24 + 10] << 16; for (let i = 0; i < nv; i++) { const x = g(i); let k = 1; while (k <= LAG && k <= i && g(i - k) !== x) k++; if (k <= LAG && k <= i) N[0].push(k - 1); else { N[0].push(255); N[1].push(x & 255); N[1].push(x >> 8 & 255); N[1].push(x >> 16) } }
    [16, 17, 18, 19, 20, 21, 22].forEach((o, c) => { for (let i = 0; i < nv; i++) Q[c].push(v[i * 24 + o]) }); let m = 0; for (const x of ix) { const e = m - x; if (e < 0 || e > 65535) throw new Error('索引順序'); if (!e) m++; I[0].push(e & 255); I[1].push(e >> 8) } }
  const raw = out('mesh.bin', { c: C.map(c => [c[2], c[4], c[5], c[6], c[7], c[8]]) }, [...P.flat(), ...N, ...Q, ...I].map(b => b.buf));
  let t = Date.now(); const R = kit.mesh(new Uint8Array(raw)); console.log('  還原', Date.now() - t, 'ms'); C.forEach(([b, zo, nv, zi, ni, wide, off, sc, um], k) => { const [d, v, ix] = ref[k], p = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), nn = new Int8Array(nv * 4), cc = new Uint8Array(nv * 4), ta = new Uint8Array(nv * 4); for (let i = 0; i < nv; i++) { for (let j = 0; j < 3; j++) p[i * 3 + j] = d.getInt16(i * 24 + j * 2, true) * sc + off[j]; for (let j = 0; j < 2; j++) uv[i * 2 + j] = d.getInt16(i * 24 + 12 + j * 2, true) / 32767 * um; for (let j = 0; j < 4; j++) { nn[i * 4 + j] = d.getInt8(i * 24 + 8 + j); cc[i * 4 + j] = v[i * 24 + 16 + j]; ta[i * 4 + j] = v[i * 24 + 20 + j] } } const r = R[k]; same(r.p, p, 'p'); same(r.uv, uv, 'uv'); same(r.nn, nn, 'n'); same(r.cc, cc, 'c'); same(r.ta, ta, 'a'); same(r.ix, ix, 'i') }) }

/* 車：GLB 裡的數字欄位拆開排，其餘照原樣，還原後一個位元組都不差 */
for (const n of ['hi', 'lo']) { const g = Buffer.from(win.CARB[n], 'base64'), jl = g.readUInt32LE(12), j = JSON.parse(g.subarray(20, 20 + jl)), base = 28 + jl, P = trio(), I = [new Bytes, new Bytes], cols = [], seen = new Uint8Array(g.length);
  for (const a of j.accessors) { const bv = j.bufferViews[a.bufferView], nc = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], cs = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[a.componentType], st = bv.byteStride || nc * cs, o = base + (bv.byteOffset || 0) + (a.byteOffset || 0); if (cs === 1) continue; const H = nc * cs / 2;
    for (let c = 0; c < H; c++) { let f = 1; for (let i = 0; i < a.count; i++) if (seen[o + c * 2 + i * st]) f = 0; if (!f) continue; const get = i => g.readUInt16LE(o + c * 2 + i * st), idx = a.type === 'SCALAR' && cs === 2 ? 1 : 0; cols.push([idx, o + c * 2, st, a.count]); if (idx) { let m = 0; for (let i = 0; i < a.count; i++) { const x = get(i), d = zz((m - x) << 16 >> 16); if (x >= m) m = x + 1; I[0].push(d & 255); I[1].push(d >> 8) } } else col(get, a.count, P); for (let i = 0; i < a.count; i++) seen[o + c * 2 + i * st] = seen[o + c * 2 + i * st + 1] = 1 } }
  const rest = new Bytes; for (let i = 0; i < g.length; i++) if (!seen[i]) rest.push(g[i]); const raw = out(`car_${n}.bin`, { size: g.length, cols }, [...P, ...I, rest].map(b => b.buf)); same(kit.car(new Uint8Array(raw)), new Uint8Array(g), 'car ' + n) }

/* 地形資料：高度改存跟鄰格的差，遮罩圖改用無損 webp */
{ const D = win.DATA, O = D.o, B = []; const put = b => (B.push(b), { $: B.length - 1 }); const hgt = (s, w) => { const b = Buffer.from(s, 'base64'), n = b.length / 2, lo = Buffer.alloc(n), hi = Buffer.alloc(n), v = i => b.readUInt16LE(i * 2); for (let i = 0; i < n; i++) { const x = i % w, y = i / w | 0, a = x ? v(i - 1) : y ? v(i - w) : 0, u = y ? v(i - w) : a, c = x && y ? v(i - w - 1) : u, d = zz((v(i) - a - u + c) << 16 >> 16); lo[i] = d & 255; hi[i] = d >> 8 } return { ...put(Buffer.concat([lo, hi])), w } };
  const pic = async (s, w, h) => { const { data, info } = await sharp(Buffer.from(s, 'base64')).toColourspace('srgb').raw().toBuffer({ resolveWithObject: true }); if (info.width !== w || info.height !== h) throw new Error('遮罩尺寸'); const g = Buffer.alloc(w * h * 3); for (let i = 0; i < w * h; i++) g[i * 3] = g[i * 3 + 1] = g[i * 3 + 2] = data[i * info.channels]; const e = await sharp(g, { raw: { width: w, height: h, channels: 3 } }).webp({ lossless: true, effort: 6 }).toBuffer(), r = await sharp(e).raw().toBuffer({ resolveWithObject: true }); for (let i = 0; i < w * h; i++) if (r.data[i * r.info.channels] !== g[i * 3]) throw new Error('遮罩有損'); return put(e) };
  const J = { ...D, h: hgt(D.h, D.nx), sdf: await pic(D.sdf, D.sw, D.sh), cls: await pic(D.cls, D.cw, D.ch), gm: [D.gm[0], D.gm[1], await pic(D.gm[2], D.gm[0], D.gm[1])], o: { ...O, h: hgt(O.h, O.x.length), sdf: await pic(O.sdf, O.sw, O.sh), cls: await pic(O.cls, O.cw, O.ch) } };
  const raw = out('data.bin', { d: J }, B), R = kit.data(new Uint8Array(raw)); for (const [a, b] of [[R.h, D.h], [R.o.h, O.h]]) same(a, new Uint16Array(new Uint8Array(Buffer.from(b, 'base64')).buffer), 'h'); if (JSON.stringify(R.t_trees) !== JSON.stringify(D.t_trees)) throw new Error('json') }

/* 省電畫質本來就把校舍貼圖縮一半用，直接備好縮好的版本，不用抓大張 */
for (const [f, cols, sz] of [['a512', 8, 512], ['a256', 12, 256], ['alpha', 5, 256]]) { const m = await sharp(`site/${f}.webp`).metadata(); await sharp(`site/${f}.webp`).resize(m.width / 2, m.height / 2, { kernel: 'cubic' }).webp({ quality: 90, alphaQuality: 95, effort: 6 }).toFile(`site/${f}_l.webp`); console.log(f + '_l.webp', m.width / 2, m.height / 2, fs.statSync(`site/${f}.webp`).size, '->', fs.statSync(`site/${f}_l.webp`).size) }
const md = f => crypto.createHash('md5').update(fs.readFileSync('site/' + f)).digest('hex').slice(0, 10); fs.writeFileSync('binpack.json', JSON.stringify(Object.fromEntries(['data.js', 'mesh0.js', 'mesh1.js', 'car.js', 'a512.webp', 'a256.webp', 'alpha.webp'].map(f => [f, md(f)]))) + '\n');
