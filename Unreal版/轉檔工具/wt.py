import asyncio,base64,http.server,threading
from playwright.async_api import async_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory='/home/claude/race/bake',**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=await (await b.new_context(viewport={'width':200,'height':200})).new_page(); await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script('window.__test=1;window.__q="low"')
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('!document.getElementById("load")',timeout=300000)
    r=await pg.evaluate("""()=>{const o=[];const seen=new Set;__b.scene.traverse(m=>{const t=m.material;if(!t||!t.onBeforeCompile||seen.has(t))return;seen.add(t);const f=t.onBeforeCompile.toString();if(f.length<4000||!f.includes('wtx'))return;const s={uniforms:{},vertexShader:'',fragmentShader:''};t.onBeforeCompile(s);const u=s.uniforms;if(!u.wtx.value.image.toDataURL||!u.ptx.value.image.toDataURL)return;o.push([u.wtx.value.image.toDataURL('image/png'),u.ptx.value.image.toDataURL('image/png'),u.sz.value.toArray()])});return o}""")
    for i,(a,c,z) in enumerate(r): open(f'/home/claude/uer/xw/raw/wt{i}.png','wb').write(base64.b64decode(a.split(',')[1])); open(f'/home/claude/uer/xw/raw/pt{i}.png','wb').write(base64.b64decode(c.split(',')[1])); print(i,z)
    await b.close()
asyncio.run(main())
