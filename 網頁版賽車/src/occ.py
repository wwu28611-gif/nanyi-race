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
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script('window.__test=1;window.__ng=1;window.__q="high"')
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('!document.getElementById("load")',timeout=300000); print('loaded',flush=True)
    print(await pg.evaluate(open('/home/claude/race/occ.js').read())); await pg.evaluate(open('/home/claude/race/exp.js').read())
    for k in ('G','low'):
        o=b''; L=2600*4400
        for x in range(0,L,6_000_000): o+=base64.b64decode(await pg.evaluate(f'(()=>b64(RB.{k}.subarray({x},{x+6000000})))()'))
        open(OUT+f'/occ_{k}.bin','wb').write(o)
    await b.close()
asyncio.run(main())
