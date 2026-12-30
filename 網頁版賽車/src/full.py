import asyncio,http.server,threading
from playwright.async_api import async_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory='/home/claude/race/site',**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking'])
    pg=await (await b.new_context(viewport={'width':400,'height':860},has_touch=True,is_mobile=True)).new_page()
    pg.on('console',lambda m:print('C',m.text[:300]) if m.type=='error' and 'ERR_' not in m.text else None); pg.on('pageerror',lambda e:print('ERR',e))
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script('window.__q="low"'); await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('!document.getElementById("load")',timeout=200000)
    await pg.wait_for_timeout(1500); await pg.screenshot(path='/home/claude/race/f0.jpg',type='jpeg'); await pg.click('#mDir button:last-child'); await pg.wait_for_timeout(3000); await pg.wait_for_function('!document.getElementById("load")',timeout=200000); print('dir',await pg.evaluate('__r.TR[0]')); await pg.click('#go'); await pg.wait_for_function('__r.phase=="race"',timeout=90000); await pg.wait_for_timeout(2500)
    async def dn(sel,t=300):
        x=await pg.evaluate(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}})()"); await pg.mouse.move(*x); await pg.mouse.down(); await pg.wait_for_timeout(t); v=await pg.evaluate('JSON.stringify([__r.key,__r.ents[0].v|0])'); await pg.mouse.up(); return v
    print(await dn('#steer i:first-child'),await dn('#steer i:last-child'),await dn('[data-k=dr]'),await dn('[data-k=dn]')); await pg.evaluate('__r.ents[0].n=1.2'); await dn('#bN'); print('nt',await pg.evaluate('[__r.ents[0].nt,__r.ents[0].n]')); await pg.screenshot(path='/home/claude/race/f1.jpg',type='jpeg')
    await pg.click('#bPause'); print(await pg.evaluate('document.body.dataset.s')); await pg.screenshot(path='/home/claude/race/f2.jpg',type='jpeg'); await pg.click('#resume')
    await pg.evaluate("(()=>{const e=__r.ents[0];for(let i=0;i<60*700&&__r.phase=='race';i++){const v=e.v,N=__r.TR.length,p=__r.at(e.s+7+v*.38,__r.dodge(e,0,7+v*.38));let a=Math.atan2(p[0]-e.x,p[1]-e.z)-(v>3?Math.atan2(e.vx,e.vz):e.h);a=Math.atan2(Math.sin(a),Math.cos(a));__r.key.l=a>.035?1:0;__r.key.r=a<-.035?1:0;__r.key.dn=v>__r.VT[Math.round(e.s+v*.25)%N]*1.1?1:0;__r.step(1/60)}__r.key.l=__r.key.r=__r.key.dn=0})()")
    print(await pg.evaluate('[__r.phase,__r.raceT]')); await pg.wait_for_function("document.body.dataset.s=='result'",timeout=90000); await pg.wait_for_timeout(500); await pg.screenshot(path='/home/claude/race/f3.jpg',type='jpeg'); await pg.click('#rAgain'); await pg.wait_for_timeout(1500); print(await pg.evaluate('[__r.phase,__r.raceT,document.body.dataset.s]')); await b.close()
asyncio.run(main())
