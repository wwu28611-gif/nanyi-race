import json,re,hashlib,sys,os,shutil
S='/home/claude/nanyi-race/網頁版賽車/src'; sys.dont_write_bytecode=True; sys.path.insert(0,S); os.chdir(S); import look,man,net,perf,mini
sha=lambda b:hashlib.sha256(b).hexdigest(); B='/home/claude/w/base'
s=open(B+'/race.js').read(); c=json.dumps({k:json.load(open(f)) for k,f in(('go','music/cue_go.json'),('yao','music/cue.json'))})
a=s.replace('const CUE = {}, Q','const CUE = '+c+', Q',1); a=re.sub(r"'amb\.js\?v=\w+'","'amb.js'",a); assert sha(a.encode())=='f1e03d4bd2fd728f595328daa2289497e670e0b10877017d9920b8ac6b799630'
MUSIC=False   # 配樂先拿掉；要放回來改成 True
if not MUSIC: a=re.sub(r"'amb\.js\?v=\w+'","'amb.js'",s)
for d,t,h in(('art',a,False),('pub',s,True)):
    d='/home/claude/w/'+d; open(d+'/race.js','w').write(mini.patch(perf.patch(net.patch(look.patch(t))))); shutil.copy(S+'/../site/peer.js',d+'/peer.js')
    shutil.copy('/home/claude/w/occ/mesh.bin',d+'/mesh.bin'); shutil.copy('/home/claude/w/occ/n512_l.webp',d+'/n512_l.webp'); shutil.copy('/home/claude/w/occ/mesh_s.bin',d+'/mesh_s.bin'); open(d+'/trees.js','w').write(perf.trees(open(B+'/trees.js').read()))
    J='<script>\n'+open(S+'/unpack.js').read()+open(S+'/load.js').read()+'</script>'
    if h: x=mini.html(net.html(open(B+'/index.html').read())); i=x.index('<script>'); k=x.index('</script>',i)+9; open(d+'/index.html','w').write(x[:i]+J+x[k:])
    else: open(d+'/index.html','w').write(mini.html(open(S+'/index.html').read()).replace('<!--LOAD-->','<script>\n'+open(S+'/unpack.js').read()+open(S+'/load.js').read()+'</script>'))
    if not h and not MUSIC:
        q=open(d+'/index.html').read(); w='配樂：去程韋瓦第《夏》第三樂章，回程《瑤族舞曲》；'; assert q.count(w)==1; open(d+'/index.html','w').write(q.replace(w,''))
    man.put(d,h); print(d,os.path.getsize(d+'/race.js'),sha(open(d+'/race.js','rb').read())[:12])
for f in('race.js','index.html','peer.js','mesh.bin','mesh_s.bin','n512_l.webp','trees.js'): shutil.copy('/home/claude/w/pub/'+f,'/home/claude/nanyi-race/網頁版賽車/site/'+f)
