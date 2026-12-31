# 把載入程式和檔案清單（大小、內容代碼）塞進 index.html
import os,json,hashlib,re
SKIP=('index.html','.nojekyll'); BP=('data.js','mesh0.js','mesh1.js','car.js','a512.webp','a256.webp','alpha.webp')
md=lambda p,n=10:hashlib.md5(open(p,'rb').read()).hexdigest()[:n]
def files(d,hashed):
    o={}
    for r,_,fs in os.walk(d):
        for f in sorted(fs):
            p=os.path.join(r,f); k=os.path.relpath(p,d)
            if k in SKIP or k.startswith(('music','.')): continue
            o[k]=[os.path.getsize(p)]+([md(p,8)] if hashed else [])
    return o
def put(d,hashed):
    p=d+'/index.html'; s=open(p).read(); m=json.dumps(files(d,hashed),separators=(',',':'),sort_keys=True); s,n=re.subn(r"const MAN = (?:'@MAN@'|\{.*?\}), \$ =",lambda _:'const MAN = '+m+', $ =',s,count=1); assert n==1; open(p,'w').write(s)
def build(site):
    want=json.load(open('binpack.json')); bad=[f for f in BP if md(site+'/'+f)!=want.get(f)]; assert not bad,f'{bad} 換過了，先跑 node binpack.mjs'
    s=open('index.html').read(); assert s.count('<!--LOAD-->')==1; open(site+'/index.html','w').write(s.replace('<!--LOAD-->','<script>\n'+open('unpack.js').read()+open('load.js').read()+'</script>')); put(site,False)
