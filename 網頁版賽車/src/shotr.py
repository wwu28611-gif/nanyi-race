# python3 shot.py SITEDIR SHOTS.json OUTDIR [w h q]   SHOTS: [[name, js],...]  name '-x' = run only
import asyncio,sys,json,http.server,threading,os
from playwright.async_api import async_playwright
SITE,JS,OUT=[os.path.abspath(a) for a in sys.argv[1:4]]; vw,vh=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (1200,900); Q=sys.argv[6] if len(sys.argv)>6 else 'high'
os.makedirs(OUT,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking'])
    pg=await (await b.new_context(viewport={'width':vw,'height':vh},has_touch=vw<vh,is_mobile=vw<vh)).new_page()
    pg.on('console',lambda m:print('C',m.text[:2000]) if m.type=='error' and 'ERR_' not in m.text else None); pg.on('pageerror',lambda e:print('ERR',e,(e.stack or '')[:600]))
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script("localStorage.setItem('tnnua-race-dir','\"back\"')"); await pg.add_init_script(f'window.__test=1;window.__q="{Q}"')
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html')
    try: await pg.wait_for_function('!document.getElementById("load")',timeout=300000)
    except Exception as e: print('LOAD',await pg.evaluate('document.getElementById("loadT").textContent')); return
    await pg.evaluate("document.querySelectorAll('[data-screen]').forEach(e=>e.style.display='none')")
    for n,j in json.load(open(JS)):
      r=await pg.evaluate(j)
      if r is not None: print(n,(r if isinstance(r,str) else json.dumps(r))[:3000])
      if not n.startswith('-'): await pg.screenshot(path=f'{OUT}/{n}.jpg',type='jpeg',quality=85,timeout=180000)
    await b.close()
asyncio.run(main())
