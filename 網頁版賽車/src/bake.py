import asyncio,json,base64,http.server,threading,os,sys,time,numpy as np
from playwright.async_api import async_playwright
SITE='/home/claude/race/bake'; OUT='/home/claude/race/raw'; os.makedirs(OUT+'/maps',exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
STEP=int(sys.argv[1]) if len(sys.argv)>1 else 3; ND=int(sys.argv[2]) if len(sys.argv)>2 else 72
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking','--js-flags=--max-old-space-size=6000'])
    pg=await (await b.new_context(viewport={'width':300,'height':300})).new_page(); pg.set_default_timeout(600000)
    pg.on('pageerror',lambda e:print('ERR',e))
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script('window.__test=1;window.__q="high"')
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('!document.getElementById("load")',timeout=300000); print('loaded',flush=True)
    print(await pg.evaluate(open('/home/claude/race/vis.js').read()),flush=True); await pg.evaluate(open('/home/claude/race/exp.js').read())
    n=await pg.evaluate('RB.TR.length'); t=time.time(); I=list(range(0,n,STEP))
    for a in range(0,len(I),20): await pg.evaluate('L=>{L.forEach((i,k)=>RB.vis(i,k%3==0))}',I[a:a+20])
    print('vis',time.time()-t,flush=True); t=time.time()
    async def bin(expr,name):
        L=await pg.evaluate(f'({expr}).byteLength'); o=b''
        for a in range(0,L,12_000_000): o+=base64.b64decode(await pg.evaluate(f'(()=>{{const a={expr};return b64(new Uint8Array(a.buffer,a.byteOffset+{a},Math.min(12000000,a.byteLength-{a})))}})()'))
        open(f'{OUT}/{name}','wb').write(o); return L
    M=json.loads(await pg.evaluate('RB.pack(9)')); print('tris',M['n'],'mats',len(M['ms']),'maps',len(M['maps']),flush=True)
    for k in 'P U Nn M C S'.split(): await bin('RB.out.'+k,k+'.bin')
    for i,_ in enumerate(M['maps']):
        u=await pg.evaluate(f'RB.mapURL({i},512)')
        if u: open(f'{OUT}/maps/{i}.png','wb').write(base64.b64decode(u.split(',')[1]))
    json.dump(M,open(OUT+'/mats.json','w'))
    A=json.loads(await pg.evaluate(f'RB.ao({ND},3072)')); print('ao',A,time.time()-t,flush=True); await bin('RB.o1','aov.bin'); await bin('RB.o2','aog.bin'); json.dump(A,open(OUT+'/ao.json','w')); await pg.evaluate('a=>{RB.aoP=a}',A); t2=await pg.evaluate(open('/home/claude/race/dsm.js').read()); open(OUT+'/dsm.bin','wb').write(base64.b64decode(t2))
    await bin('__b.HF','hf.bin')
    for k in ('SDF','CLS'): await bin('__b.'+k,k.lower()+'.bin')
    await bin('__b.gmask.d','gmask.bin')
    pt=await pg.evaluate("RB.pt.toDataURL('image/webp',.86)"); open(OUT+'/paint.webp','wb').write(base64.b64decode(pt.split(',')[1]))
    T=await pg.evaluate('JSON.stringify({H:[...RB.H].map(v=>+v.toFixed(3)),bank:[...RB.bank].map(v=>+v.toFixed(4)),w:[...RB.w].map(v=>+v.toFixed(2)),TR:RB.TR,lamps:RB.lamps,trees:RB.trees.filter((t,i)=>RB.tseen[i]||(RB.near(t[0],t[2])?.d<45)).filter(t=>!(RB.near(t[0],t[2])?.d<(RB.w[RB.near(t[0],t[2])?.i]??0)+1.6)).map(t=>[+t[0].toFixed(2),+t[1].toFixed(2),+t[2].toFixed(2),+t[3].toFixed(2),+t[4].toFixed(2),t[5],+t[6].toFixed(2)]),gm:[__b.gmask.w,__b.gmask.h],w2:DATA.w.map(w=>({y:w.y,p:w.p,big:w.big}))})'); open(OUT+'/track.json','w').write(T); print('trees',len(json.loads(T)['trees']))
    await b.close()
asyncio.run(main())
