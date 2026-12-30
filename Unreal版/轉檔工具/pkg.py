import zipfile,os,sys,shutil,glob
R='/home/claude/uer/'; tag=sys.argv[1]; only=sys.argv[2:]   # 只打包新的或指定的
O='/mnt/user-data/outputs/NanyiRace/'+tag+'/'; shutil.rmtree(O,ignore_errors=True); os.makedirs(O)
import json,hashlib; M=R+'work/sent.json'; S=json.load(open(M)) if os.path.exists(M) else {}
L=[]
for r,_,fs in os.walk(R+'NanyiRace'):
    for f in fs: p=os.path.join(r,f); L.append((p,os.path.relpath(p,R+'NanyiRace')))
for r,_,fs in os.walk(R+'Raw'):
    for f in fs: p=os.path.join(r,f); L.append((p,'RawAssets/'+os.path.relpath(p,R+'Raw')))
z='/tmp/pk.zip'; n=0
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as Z:
    for p,a in sorted(L,key=lambda x:x[1]):
        if a in('build.bat','play.bat','play_go.bat') or '__pycache__' in a: continue
        h=hashlib.md5(open(p,'rb').read()).hexdigest()
        if S.get(a)==h: continue
        Z.write(p,a); S[a]=h; n+=1
json.dump(S,open(M,'w'))
b=open(z,'rb').read(); k=0
for i in range(0,len(b),23_000_000): open(O+'part%02d'%k,'wb').write(b[i:i+23_000_000]); k+=1
open(O+'ok.txt','w').write('ok')
for f in('build.bat','play.bat'): shutil.copy(R+'NanyiRace/'+f,O)
print(n,'files',round(len(b)/1e6,1),'MB parts',k)
