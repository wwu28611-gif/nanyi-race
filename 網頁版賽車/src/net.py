# 聯機：接在 look.patch 後面；html() 把房間畫面加進 index.html
import os
H=os.path.dirname(os.path.abspath(__file__))
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    r("window.__r = { sty,",open(H+'/net.js').read()+"window.__r = { NET, sty,")
    r("cd -= dt; const c1","cd = NET.live ? NET.cd() : cd - dt; const c1")
    r("raceT += dt; for (const e of ents) { if (!e.on) continue;","raceT = NET.live ? NET.t() : raceT + dt; for (const e of ents) { if (!e.on) continue; if (e.net) { if (NET.live) NET.move(e, dt); continue }")
    r("if (mode === 'race') bump();","if (mode === 'race' && !ents[1].net && !NET.live) bump();")
    r("obsT += dt; for (const m of MOV)","obsT = NET.live ? raceT : obsT + dt; for (const m of MOV)")
    r("store.set(BK, e.done); sfx.boost(.6) }","store.set(BK, e.done); sfx.boost(.6); if (NET.live) NET.fin(e.done) }")
    r("function result() { const L","function result() { resList(); ui('result'); document.body.classList.remove('auto'); develop() }\nfunction resList() { const L")
    r("fmt(store.get(BK, me.done)); ui('result'); document.body.classList.remove('auto'); develop() }","fmt(store.get(BK, me.done)); if (NET.gone.length && ents.some(e => e.net)) for (const n of NET.gone) { const d = document.createElement('li'); d.innerHTML = `<b>－</b><i></i><span>${n}</span><em>斷線</em>`; $('rL').append(d) } $('rAgain').textContent = NET.on ? '回房間' : '再跑一場' }")
    r(": NM[e.i]}</span>",": e.net ? e.net.n : NM[e.i]}</span>")
    r("$('rAgain').onclick = () => startRace();","$('rAgain').onclick = () => NET.on ? NET.back() : (NET.leave(), startRace());")
    r("$('again').onclick = () => startRace();","$('again').onclick = () => (NET.leave(), startRace());")
    r("const home = () => { if (afterPhoto(home)) return;","const home = () => { if (afterPhoto(home)) return; NET.leave();")
    r("if (e.code === 'KeyT') setAuto(!auto);","if (e.code === 'KeyT' && !NET.live) setAuto(!auto);")
    r("camera(paused ? 0 : dt, clock); render(dt) }","camera(paused ? 0 : dt, clock); render(dt); NET.tags() }")
    r("$('load').remove(); ui('menu');","$('load').remove(); ui('menu'); NET.init();")
    r("if (L_.done()) { startRace(); envA.init() }","if (L_.done() && document.body.dataset.s === 'menu') { startRace(); envA.init() }")
    return s
def html(h):
    def r(a,b):
        nonlocal h
        assert h.count(a)==1,(a[:80],h.count(a)); h=h.replace(a,b)
    r('<p id="loadT" role="status"></p>','<button id="online" type="button" disabled>跟朋友連線</button><p id="loadT" role="status"></p>')
    r('<section class="dlg" data-screen="result" hidden>','''<section class="dlg" id="net" data-screen="net" hidden><div><h1>跟朋友連線</h1><div id="nIn"><label for="nName">你的名字</label><input id="nName" maxlength="8" autocomplete="off" placeholder="最多 8 個字"><button class="go" id="nMake" type="button">開房間</button><label for="nNum">有房號就輸入</label><div class="row"><input id="nNum" inputmode="numeric" maxlength="5" autocomplete="off" placeholder="5 個數字"><button class="plain" id="nJoin" type="button">加入</button></div><p style="font-size:13px">兩台連不到時會走公共中繼，只傳名字和車子位置，名字別用真名。</p></div><div id="nRoom" hidden><p>房號</p><b id="nCode"></b><button class="plain" id="nShare" type="button">傳連結給朋友</button><p style="font-size:13px">傳完連結就切回遊戲，朋友才找得到房間。</p><ol id="nL"></ol><button class="go" id="nGo" type="button">開始比賽</button></div><p id="nMsg" role="status"></p><button class="plain" id="nOut" type="button">離開</button></div></section>
<section class="dlg" data-screen="result" hidden>''')
    r('</style>','''#online{min-height:46px;border:1px solid #fff;border-radius:6px;font-weight:700;touch-action:manipulation}#online:disabled{opacity:.45}@media(min-aspect-ratio:1/1) and (max-height:560px){#online{grid-column:1/-1}}
#net h1{margin:0;font-size:24px}#net p{margin:0;font-size:15px}#nMsg:empty{display:none}#nIn,#nRoom{display:grid;gap:10px}#net input{width:100%;min-height:46px;padding:0 12px;border:1px solid #a9a698;border-radius:6px;background:#fff;color:var(--ink);font:500 18px "Noto Sans TC",sans-serif;user-select:text;-webkit-user-select:text}#net label{font-size:14px;margin-bottom:-6px}#net .row{display:grid;grid-template-columns:1fr 96px;gap:8px}#nCode{font:700 56px/1 var(--num);letter-spacing:.08em;font-variant-numeric:tabular-nums;margin-top:-8px}#nL{margin:0;padding-left:22px;font-size:17px;line-height:1.9}#nGo:disabled{background:#8d8a80}#net [hidden]{display:none}
body.net #again,body.net #bAuto{display:none}.ntag{position:fixed;left:0;top:0;padding:2px 9px;border-radius:5px;background:rgba(16,18,20,.62);color:#fff;font:700 15px/1.5 "Noto Sans TC",sans-serif;white-space:nowrap;pointer-events:none;will-change:transform}</style>''')
    return h
