import asyncio,http.server,threading,sys,time,json,os,base64,random
from playwright.async_api import async_playwright
SITE='/home/claude/w/occsite'; A,B,ST=map(int,sys.argv[1:4]); OUT=sys.argv[4]; SEED=int(sys.argv[5]) if len(sys.argv)>5 else 1
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking'])
    pg=await (await b.new_context(viewport={'width':320,'height':200})).new_page(); pg.set_default_timeout(900000); pg.on('pageerror',lambda e:print('ERR',e)); pg.on('console',lambda c:print('C',c.text[:300]) if c.type=='error' else 0)
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script("window.__q='mid';window.__test=1")
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('window.__r&&!document.getElementById("load")',timeout=400000)
    print(await pg.evaluate(open('occ.js').read()),flush=True); rn=random.Random(SEED); t=time.time(); n=0
    async def save():
        r=await pg.evaluate('(()=>{const b=u=>{let s="";for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)};const O=__occ;const pv=new Uint32Array(O.pvs.length*O.pvs[0].length);O.pvs.forEach((p,i)=>pv.set(p,i*p.length));return [O.N,O.nk,O.ng,O.kind,b(new Uint8Array(O.seen.buffer)),b(new Uint8Array(pv.buffer)),b(new Uint8Array(O.mxv.buffer))]})()')
        json.dump(r,open(OUT,'w'))
    for i in range(A,B,ST):
        o=[-.95,-.5,0,.5,.95][(n*3+SEED)%5]+rn.uniform(-.1,.1); h=[.55,1.2,2,3.1,5][(n*2+SEED)%5]
        await pg.evaluate(f'__occ.run({min(i,2549)},{o},{h})'); n+=1
        if n%25==0: print(n,i,round(time.time()-t),await pg.evaluate('__occ.seen.reduce((a,b)=>a+(b>0),0)'),flush=True)
        if n%100==0: await save()
    await save(); await b.close()
asyncio.run(m())
