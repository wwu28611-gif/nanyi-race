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
    t=await pg.evaluate("""(()=>{const T=THREE,R=RB,B=__b;let x0=-10.52,z0=-71.03,LX=463.21,LZ=705.91;const W=926,H=1412;const g=new T.BufferGeometry,L=[];for(let i=0;i<R.N;i++)if(!R.dead[i]&&!R.mats[R.mid[i]].alphaTest&&!R.mats[R.mid[i]].transparent)L.push(i);const p=new Float32Array(L.length*9);L.forEach((t,i)=>p.set(R.pos.subarray(t*9,t*9+9),i*9));g.setAttribute('position',new T.BufferAttribute(p,3));const m=new T.Mesh(g,new T.ShaderMaterial({side:T.DoubleSide,vertexShader:'varying float y;void main(){y=position.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying float y;void main(){float v=(y+10.)*100.;gl_FragColor=vec4(floor(v/256.)/255.,mod(floor(v),256.)/255.,1.,1.);}'}));m.frustumCulled=false;const s=new T.Scene;s.add(m);const c=new T.OrthographicCamera(-LX/2,LX/2,LZ/2,-LZ/2,1,900);c.position.set(x0+LX/2,500,z0+LZ/2);c.up.set(0,0,-1);c.lookAt(x0+LX/2,0,z0+LZ/2);const rt=new T.WebGLRenderTarget(W,H);const r=B.renderer;r.setRenderTarget(rt);r.setClearColor(0,1);r.clear();r.render(s,c);const b=new Uint8Array(W*H*4);r.readRenderTargetPixels(rt,0,0,W,H,b);const o=new Int16Array(W*H);for(let j=0;j<H;j++)for(let i=0;i<W;i++){const k=((H-1-j)*W+i)*4;const y=b[k+2]?(b[k]*256+b[k+1])/100-10:-99;const G=B.hAt(x0+(i+.5)/W*LX,z0+(j+.5)/H*LZ);o[j*W+i]=y>G?Math.round((y-G)*100):0}return b64(o)})()"""); open(OUT+'/dsm.bin','wb').write(base64.b64decode(t))
    await b.close()
asyncio.run(main())
