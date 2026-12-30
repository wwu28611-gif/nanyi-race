import json,numpy as np,cv2,base64,math
R='raw/'; M=json.load(open(R+'mats.json')); n=M['n']; f=lambda k,t:np.fromfile(R+k+'.bin',t)
P=f('P',np.float32).reshape(n,3,3); N=f('Nn',np.int8).reshape(n,3,3); U=f('U',np.float32).reshape(n,3,2); I=f('M',np.uint16); C=f('C',np.uint8).reshape(n,3); S=f('S',np.uint32)
ms={m['i']:m for m in M['ms']}; mp={}
def img(i,alpha=False):
    a=cv2.imread(f'{R}maps/{i}.png',cv2.IMREAD_UNCHANGED); return a
seen={}
for t in range(0): pass
cnt=np.bincount(I,weights=S,minlength=2000)
use={}
for m in M['ms']:
    if m['map']>=0: use.setdefault(m['map'],[0,m]); use[m['map']][0]+=cnt[m['i']]
leafmaps=[k for k,(c,m) in use.items() if m['al']]; decal=[k for k,(c,m) in use.items() if m['tr'] and not m['al']]
norm=sorted([(c,k) for k,(c,m) in use.items() if k not in leafmaps and k not in decal],reverse=True)
big=[k for c,k in norm[:40]]; small=[k for c,k in norm[40:40+96] if c>150]; flat={}
srgb=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
for c,k in norm:
    if k not in big and k not in small: a=img(k)[...,:3].astype(np.float32)/255; flat[k]=srgb(a.reshape(-1,3)[:,::-1]).mean(0)
print('big',len(big),'small',len(small),'flat',len(flat),'leaf',leafmaps,'decal',len(decal))
def atlas(L,sz,cols,name,q):
    rows=math.ceil(len(L)/cols); A=np.zeros((rows*sz,cols*sz,3),np.uint8)
    for j,k in enumerate(L): a=img(k); a=cv2.resize(a[...,:3],(sz,sz),interpolation=cv2.INTER_AREA); A[j//cols*sz:j//cols*sz+sz,j%cols*sz:j%cols*sz+sz]=a
    cv2.imwrite('site/'+name,A,[cv2.IMWRITE_WEBP_QUALITY,q]); return A.shape
print(atlas(big,512,8,'a512.webp',82),atlas(small,256,12,'a256.webp',84))
nms=sorted({m['nm'] for m in M['ms'] if m['nm']>=0 and m['map'] not in leafmaps}); print('normal maps',len(nms)); print(atlas(nms,512,5,'n512.webp',88))
# 字牌、貼花
DW=1024; y=0; dr={}; rows=[]
for k in decal:
    a=img(k)
    if a is None: continue
    if a.shape[2]==3: a=np.dstack([a,np.full(a.shape[:2],255,np.uint8)])
    h=max(32,int(a.shape[0]*DW/a.shape[1])) if a.shape[1]>a.shape[0]*1.5 else 256; w=DW if a.shape[1]>a.shape[0]*1.5 else 256; h=min(h,256); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA); z=np.zeros((h+4,DW,4),np.uint8); z[2:2+h,:w]=a; dr[k]=(y+2,w,h); y+=h+4; rows.append(z)
DA=np.vstack(rows) if rows else np.zeros((4,DW,4),np.uint8); DH=2**math.ceil(math.log2(DA.shape[0])); DA=np.vstack([DA,np.zeros((DH-DA.shape[0],DW,4),np.uint8)]); cv2.imwrite('site/decal.webp',DA,[cv2.IMWRITE_WEBP_QUALITY,90]); print('decal',DA.shape)
cv2.imwrite('site/leaf.webp',img(leafmaps[0]),[cv2.IMWRITE_WEBP_QUALITY,90]); al=[cv2.resize(img(k),(256,256),interpolation=cv2.INTER_AREA) for k in leafmaps[1:]]; al+=[al[0]*0]*(-len(al)%5); cv2.imwrite('site/alpha.webp',np.vstack([np.hstack(al[i:i+5]) for i in range(0,len(al),5)]),[cv2.IMWRITE_WEBP_QUALITY,88])
# 每個三角形的屬性
bucket=np.zeros(n,np.uint8); col=np.ones((n,3),np.float32); ro=np.zeros(n); me=np.zeros(n); lay=np.full(n,255); nl=np.full(n,255); em=np.zeros(n); fl=np.zeros(n,np.uint8)
uu=U.copy()
for i,m in ms.items():
    s=I==i
    if not s.any(): continue
    c=np.array(m['c'][:3]); k=m['map']
    if k in flat: c=c*flat[k]
    elif k in big: lay[s]=big.index(k)
    elif k in small: lay[s]=64+small.index(k)
    elif k in dr: bucket[s]=2; y0,w,h=dr[k]; q=np.clip(U[s],0,1); uu[s]=np.stack([q[...,0]*w/DW,1-(y0+(1-q[...,1])*h)/DH],-1)
    if m['al']:
        j=leafmaps.index(k); bucket[s]=3 if j==0 else 4
        if j: lay[s]=j-1
    if m['nm'] in nms: nl[s]=nms.index(m['nm'])
    col[s]=c; ro[s]=min(1,m['r'] if m['r'] is not None else .9); me[s]=m['m'] or 0
    if m['ne']: em[s]=min(1,m['ne']/5)
    if k<0 and (m['r'] or 1)<=.2 and max(m['c'][:3])<.45: fl[s]|=1   # 玻璃
    if m['tr'] and k<0: fl[s]|=1
print('buckets',np.bincount(bucket),'glass',(fl&1).sum())
col=np.clip(col*C/200.,0,1)
# 合併頂點、切塊
CS=96.; out=[]; blob=bytearray(); ctr=P.mean(1); ck=np.floor(ctr[:,[0,2]]/CS).astype(int)
def pack(sel,b,off):
    p=P[sel].reshape(-1,3); q=np.round((p-off)/ .004).astype(np.int64); lim=32767
    big=np.abs(q).max()>lim; sc=.004
    if big: sc=float(np.abs(p-off).max()/32700); q=np.round((p-off)/sc).astype(np.int64)
    k3=lambda a:np.repeat(a,3,0); nn=N[sel].reshape(-1,3); u=uu[sel].reshape(-1,3,2).copy()
    u-=np.floor(u.min(1,keepdims=True)); u=u.reshape(-1,2)  # 貼圖可重複，先扣整數
    if b in(2,3): u=uu[sel].reshape(-1,2)
    um=max(1e-3,float(np.abs(u).max())); uq=np.round(u/um*32767).astype(np.int64)
    cc=k3(np.round(np.sqrt(col[sel])*255).astype(np.uint8)); a=np.c_[k3(np.round(ro[sel]*255).astype(np.uint8)),k3(lay[sel].astype(np.uint8)),k3(nl[sel].astype(np.uint8)),k3((np.round(em[sel]*15).astype(np.uint8)<<4)|(np.round(me[sel]*7).astype(np.uint8)<<1)|fl[sel])]
    V=np.zeros(len(q),dtype=[('p','<i2',4),('n','i1',4),('u','<i2',2),('c','u1',4),('a','u1',4)]); V['p'][:,:3]=q; V['n'][:,:3]=nn; V['u']=uq; V['c'][:,:3]=cc; V['c'][:,3]=a[:,0]; V['a'][:,0]=a[:,1]; V['a'][:,1]=a[:,2]; V['a'][:,2]=a[:,3]
    W,ix=np.unique(V.view(np.dtype((np.void,V.dtype.itemsize))),return_inverse=True); ix=ix.reshape(-1).astype(np.uint32); T=ix.reshape(-1,3); T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
    return W.view(V.dtype),T,sc,um
tot=0; tv=0
for b in (0,2,3,4):
    for c in np.unique(ck[bucket==b],axis=0) if (bucket==b).any() else []:
        s=np.where((bucket==b)&(ck[:,0]==c[0])&(ck[:,1]==c[1]))[0]; off=np.array([(c[0]+.5)*CS,10,(c[1]+.5)*CS]); W,T,sc,um=pack(s,b,off)
        wide=len(W)>65535; o=len(blob); blob+=W.tobytes(); 
        while len(blob)%4: blob+=b'\0'
        oi=len(blob); blob+=T.astype(np.uint32 if wide else np.uint16).tobytes()
        while len(blob)%4: blob+=b'\0'
        lo=P[s].reshape(-1,3).min(0); hi=P[s].reshape(-1,3).max(0); out.append([int(b),o,len(W),oi,T.size,int(wide),[float(v) for v in off],sc,um,[round(float(v),1) for v in [*lo,*hi]]]); tot+=T.size//3; tv+=len(W)
print('chunks',len(out),'tris',tot,'verts',tv,'bytes',len(blob))
# 天光
A=json.load(open(R+'ao.json')); v=f('aov',np.uint8).reshape(A['vy'],A['vz'],A['vx']); r=[np.hstack([v[j*5+i] for i in range(5)]) for j in range(A['vy']//5)]; cv2.imwrite('site/aov.webp',np.vstack(r),[cv2.IMWRITE_WEBP_QUALITY,88]); g=f('aog',np.uint8).reshape(A['gz'],A['gx']); cv2.imwrite('site/aog.webp',cv2.GaussianBlur(g,(0,0),.7),[cv2.IMWRITE_WEBP_QUALITY,86])
# 資料
T=json.load(open(R+'track.json')); s=open('/home/claude/r7/base/data.js').read(); D=json.loads(s[s.index('{'):s.rindex('}')+1])
hf=f('hf',np.float32); h0=float(hf.min()); D['h0']=h0; D['h']=base64.b64encode(np.round((hf-h0)*100).astype('<u2').tobytes()).decode()
def png(a,h,w): return base64.b64encode(cv2.imencode('.png',a.reshape(h,w))[1].tobytes()).decode()
D['sdf']=png(f('sdf',np.uint8),D['sh'],D['sw']); D['cls']=png(f('cls',np.uint8),D['ch'],D['cw']); D['gm']=[*T['gm'],png(f('gmask',np.uint8),T['gm'][1],T['gm'][0])]
D.pop('b'); D['roads']=[{'p':r['p'],'h':r['h']} for r in D['roads']]; D['o'].pop('b',None); D.pop('tracks',None)
for k in ('TR','H','bank','w','lamps','trees'): D['t_'+k]=T[k]
D['t_CL']=json.load(open('clear.json')); D['w']=T['w2']; D['chunks']=out; D['ao']=A; D['nbig']=len(big); D['nsmall']=len(small); D['nn']=len(nms); D['nal']=len(al); D['outRoads']=len(D['o'].get('roads',[]))
open('site/data.js','w').write('window.DATA='+json.dumps(D,separators=(',',':'),ensure_ascii=False)+';'); open('raw/blob.bin','wb').write(bytes(blob)); json.dump(out,open('raw/chunks.json','w'))
open('site/car.js','w').write('window.CARB={hi:"'+base64.b64encode(open('car_hi.glb','rb').read()).decode()+'",lo:"'+base64.b64encode(open('car_lo.glb','rb').read()).decode()+'"};')
