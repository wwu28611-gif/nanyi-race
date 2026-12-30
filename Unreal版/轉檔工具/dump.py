import asyncio,json,base64,http.server,threading,os,sys
from playwright.async_api import async_playwright
SITE='/home/claude/race/bake'; OUT='/home/claude/uer/xw/raw'; os.makedirs(OUT,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=s.serve_forever,daemon=True).start()
JS=r"""async()=>{const R=RB,T=THREE;const mk=new Map();const texs=new Map(),TL=[];
const tx=t=>{if(!t||!t.image)return null;if(texs.has(t))return texs.get(t);const im=t.image;const r={id:TL.length,src:im.src&&!im.src.startsWith('data:')&&!im.src.startsWith('blob:')?im.src.split('/').pop():null,w:im.width,h:im.height,data:!!im.data,rep:[t.repeat.x,t.repeat.y],srgb:t.colorSpace};TL.push(t);texs.set(t,r);return r};
window.TL=TL;const mats=R.mats.map(m=>({name:m.name,type:m.type,col:m.color?m.color.toArray():[1,1,1],r:m.roughness,m:m.metalness,map:tx(m.map),nm:tx(m.normalMap),tr:m.transparent,op:m.opacity,at:m.alphaTest,em:m.emissive?m.emissive.toArray():null,ei:m.emissiveIntensity,bl:m.blending,ne:__b.nightMats.includes(m)}));
const other=[];window.OM=[];__b.scene.updateMatrixWorld(true);__b.scene.traverse(m=>{if(!m.isMesh)return;let p=m,inw=0;while(p){if(R.nw.includes(p))inw=1;p=p.parent}if(inw)return;const g=m.geometry,mt=Array.isArray(m.material)?m.material[0]:m.material;if(!g.attributes.position)return;other.push({i:OM.length,n:g.attributes.position.count,ni:g.index?g.index.count:0,inst:m.isInstancedMesh?m.count:0,t:mt.type,vis:m.visible,uv:!!g.attributes.uv,col:g.attributes.color?g.attributes.color.itemSize:0,c:mt.color?mt.color.toArray().map(v=>+v.toFixed(3)):0,tr:mt.transparent,pn:m.parent&&m.parent.type+m.parent.children.length});OM.push(m)});
return JSON.stringify({N:R.N,mats,other,b:DATA.b.map(b=>({n:b.n,c:b.c,p:b.p,h:b.h})),w:DATA.w.map(w=>({p:w.p,y:w.y,big:w.big})),D:{nx:DATA.nx,nz:DATA.nz,g:DATA.g,x0:DATA.x0,z0:DATA.z0,W:DATA.W,H:DATA.H},bk:Object.keys(__b),rk:Object.keys(R),gm:[__b.gmask.w,__b.gmask.h]})}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-background-networking','--js-flags=--max-old-space-size=6000'])
    pg=await (await b.new_context(viewport={'width':300,'height':300})).new_page(); pg.set_default_timeout(600000); pg.on('pageerror',lambda e:print('ERR',e))
    await pg.route('**/fonts.g*/**',lambda r:r.abort()); await pg.add_init_script('window.__test=1;window.__q="high"')
    await pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); await pg.wait_for_function('!document.getElementById("load")',timeout=300000); print('loaded',flush=True)
    print(await pg.evaluate(open('/home/claude/race/vis.js').read()),flush=True); await pg.evaluate("window.b64=a=>{const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)};0")
    async def bn(expr,name):
        L=await pg.evaluate(f'(window.BB=({expr})).byteLength'); o=b''
        for a in range(0,L,12_000_000): o+=base64.b64decode(await pg.evaluate(f'b64(new Uint8Array(BB.buffer,BB.byteOffset+{a},Math.min(12000000,{L}-{a})))'))
        open(f'{OUT}/{name}','wb').write(o); return L
    M=await pg.evaluate('('+JS+')()'); open(OUT+'/meta.json','w').write(M); M=json.loads(M); print(M['N'],len(M['mats']),M['D'],M['bk'],M['rk'],M['gm'],flush=True)
    for k in('pos','nor','uv','mid','col','dead'): await bn('RB.'+k,k+'.bin')
    n=await pg.evaluate('TL.length')
    for i in range(n):
        u=await pg.evaluate(f"(()=>{{const a=TL[{i}].image;if(a.data)return '';const c=document.createElement('canvas');c.width=a.width;c.height=a.height;c.getContext('2d').drawImage(a,0,0);return c.toDataURL('image/png')}})()")
        if u: open(f'{OUT}/tex{i}.png','wb').write(base64.b64decode(u.split(',')[1]))
    print('tex',n,flush=True)
    for o in M['other']:
        if o['t'].startswith('Mesh') and not o['inst'] and o['n']>3:
            i=o['i']; print(o,flush=True); await bn(f'new Float32Array(OM[{i}].geometry.attributes.position.array)',f'o{i}.p')
            if o['ni']: await bn(f'new Uint32Array(OM[{i}].geometry.index.array)',f'o{i}.i')
            if o['col']: await bn(f'new Float32Array(OM[{i}].geometry.attributes.color.array)',f'o{i}.c')
            o['M']=await pg.evaluate(f'Array.from(OM[{i}].matrixWorld.elements)')
        else: print('skip',o)
    json.dump(M,open(OUT+'/meta.json','w'))
    for e,n_ in(('__b.HF','hf'),('__b.SDF','sdf'),('__b.CLS','cls'),('__b.gmask.d','gmask')):
        try: print(n_,await bn(e,n_+'.bin'),await pg.evaluate(f'({e}).constructor.name'))
        except Exception as x: print(n_,str(x)[:200])
    u=await pg.evaluate("RB.pt.toDataURL('image/png')"); open(OUT+'/paint.png','wb').write(base64.b64decode(u.split(',')[1]))
    print(await pg.evaluate("JSON.stringify([RB.pt.width,RB.pt.height,Object.keys(__g||{}),Object.keys(DATA.o||{})])"),flush=True)
    J="""()=>{const D=DATA,B=__b,g=window.__g||B,hA=B.hAt,sA=g.sdAt||B.sdAt,cA=g.clAt||B.clAt,O=D.o,x0=O.x[0],z0=O.z[0],W=1088,H=1104,sx=(O.x[O.x.length-1]-x0)/W,sz=(O.z[O.z.length-1]-z0)/H,sd=new Float32Array(W*H),cl=new Uint8Array(W*H),h=new Float32Array(W*H);for(let j=0;j<H;j++)for(let i=0;i<W;i++){const x=x0+(i+.5)*sx,z=z0+(j+.5)*sz;sd[j*W+i]=sA(x,z);cl[j*W+i]=cA(x,z);h[j*W+i]=hA(x,z)}window.OO={sd,cl,h};
     const w2=Math.ceil(D.W*2),h2=Math.ceil(D.H*2),s2=new Float32Array(w2*h2),c2=new Uint8Array(w2*h2),hh=new Float32Array(w2*h2);for(let j=0;j<h2;j++)for(let i=0;i<w2;i++){const x=D.x0+(i+.5)/2,z=D.z0+(j+.5)/2;s2[j*w2+i]=sA(x,z);c2[j*w2+i]=cA(x,z);hh[j*w2+i]=hA(x,z)}Object.assign(OO,{s2,c2,hh});return [W,H,x0,z0,sx,sz,w2,h2]}"""
    print('ow',await pg.evaluate(J),flush=True)
    for k in('sd','cl','h','s2','c2','hh'): await bn('OO.'+k,'O_'+k+'.bin')
    await b.close()
asyncio.run(main())
