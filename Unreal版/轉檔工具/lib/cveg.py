"""校園植栽：樹 LOD、遠景樹影、貼圖、草與實例"""
from mesh import *
import mesh, cv2
RAW='/home/claude/camp/raw/'; OUTC='/home/claude/camp/'; mesh.OUT=OUTC+'Mesh/'; TX=OUTC+'Tex/'; os.makedirs(TX,exist_ok=True); os.makedirs(mesh.OUT,exist_ok=True)
J=json.load(open(RAW+'meta.json')); J2=json.load(open(RAW+'meta2.json')); ISZ=J2['isz']; DM=J['dims']
f32=lambda n:np.fromfile(RAW+n,np.float32); enc=lambda c:np.sqrt(np.clip(np.asarray(c,float)/2.5,0,1))
OX,OZ=(1484-1000)*.69,(1420-1030)*.69; loc=lambda x,z:(.8*(x-OX)-.6*(z-OZ),.6*(x-OX)+.8*(z-OZ)); wor=lambda a,b:(OX+.8*a+.6*b,OZ-.6*a+.8*b)
SP=['cam','rain','sml','bau','wil','bam','pal','bus']; SW=lambda p:p[:,[0,2,1]]*[1,-1,1]; REP={}
def part(n,j):
    return [f32(f'T_{n}{j}.p').reshape(-1,3),f32(f'T_{n}{j}.n').reshape(-1,3),f32(f'T_{n}{j}.u').reshape(-1,2),f32(f'T_{n}{j}.c').reshape(-1,3),np.fromfile(RAW+f'T_{n}{j}.i',np.uint32).astype(int).reshape(-1,3)]
def palm(nf,S,seed=12):
    r=np.random.default_rng(seed);H=7.6;P=[];N=[];U=[];C=[];I=[]
    for i in range(nf):
        a=i*2.39996+r.uniform(-.12,.12);t=i/nf;e=1.32-t*1.75+r.uniform(-.08,.08);ln=r.uniform(2.9,3.6);d0=np.array([np.cos(a),0,np.sin(a)]);sd=np.array([-np.sin(a),0,np.cos(a)]);p=np.array([.08,H,.04]);st=ln/S;br=.62+.42*(1-t)
        for k in range(S+1):
            f=k/S;w=.50*(.55+.45*np.sin(np.pi*min(1,.18+f*.82)))
            up=np.array([0,1.,0])
            for s in(-1,0,1):
                q=p+sd*s*w-np.array([0,.55*abs(s)*w*(.6+.5*f),0]);n=up+sd*s*.4+d0*.15;P.append(q);N.append(n/np.linalg.norm(n));U.append([(2.5+s*.48)/4,(.01+f*.97)/2]);C.append([br*(.9+.12*f)]*3)
            if k<S:
                o=len(P)-3
                for s in(0,1): I+=[(o+s,o+s+1,o+s+4),(o+s,o+s+4,o+s+3)]
                p=p+(d0*np.cos(e)+up*np.sin(e))*st;e-=(.30+.12*f)*5/S
    return [np.array(P),np.array(N),np.array(U),np.array(C),np.array(I)]
def write(fn,parts,k):
    V=[];F=[];U=[];N=[];C=[];M=[];names=[];o=0;top=max(q[0][:,1].max() for q,_ in parts);R=max(np.hypot(q[0][:,0],q[0][:,2]).max() for q,_ in parts)
    for (p,n,u,c,I),m in parts:
        g=np.cross(p[I[:,1]]-p[I[:,0]],p[I[:,2]]-p[I[:,0]]);fl=(g*n[I].mean(1)).sum(1)<0;I=np.where(fl[:,None],I[:,[0,2,1]],I)
        h=np.clip(p[:,1]/top,0,1);rad=np.hypot(p[:,0],p[:,2])/R;sw=np.clip(h**1.6*(.45+.55*rad) if m in('CBark','CPalmBark','CBam') else h**1.2*(.6+.4*rad),0,1)
        names.append(m);M+=[len(names)-1]*len(I);V.append(SW(p));F.append(I+o);o+=len(p);v=I.ravel();U.append(u[v]);N.append(SW(n)[v]);C.append(np.column_stack([enc(c),sw])[v])
    ob=emit(fn,np.vstack(V),np.vstack(F).tolist(),names,M,np.vstack(U),np.vstack(U),np.vstack(N).tolist(),np.vstack(C)); export(ob); REP[fn]=len(M); return ob
def imp(k):
    s=ISZ[k];P=[];N=[];U=[];C=[];I=[]
    for ang,v in((0,0),(60,1),(120,3)):
        g=np.radians(ang);rt=np.array([np.cos(g),0,-np.sin(g)]);fw=np.array([np.sin(g),0,np.cos(g)]);o=len(P)
        for x,y in((-.5,0),(.5,0),(.5,1),(-.5,1)):
            P.append(rt*x*s+np.array([0,y*s,0]));n=rt*x*1.3+np.array([0,.55+.5*y,0]);N.append(n/np.linalg.norm(n));U.append([(v+.5+x*.985)/9,(k+.006+y*.988)/8]);C.append([1,1,1])
        I+=[(o,o+1,o+2),(o,o+2,o+3)]
    return [np.array(P,float),np.array(N),np.array(U),np.array(C,float),np.array(I)]
def trees():
    top=[]
    for k,n in enumerate(SP):
        L=3 if k<4 else 2; wm='CPalmBark' if k==6 else 'CBam' if k==5 else 'CBark'
        for l in range(L):
            clear(); lf=palm(30,6) if (k==6 and l==0) else palm(18,3) if k==6 else part(f'{n}{l}',1); w=part(f'{n}{l}',0)
            if l==0: top.append(float(max(lf[0][:,1].max(),w[0][:,1].max())))
            write(f'SM_CT_{k}'+(f'_L{l}' if l else ''),[(w,wm),(lf,'CTree')],k)
        clear(); write(f'SM_CT_{k}_L{L}',[(imp(k),'CImp')],k)
    return top
def fill(a,al,th):
    """透明處用最近的不透明顏色填滿，再柔化"""
    bad=(al<th).astype(np.uint8); _,lb=cv2.distanceTransformWithLabels(bad,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(bad==0); lut=np.zeros((lb.max()+1,3),np.uint8); lut[lb[ys,xs]]=a[ys,xs]; f=lut[lb]; b=cv2.GaussianBlur(f,(0,0),5); m=cv2.GaussianBlur((1-bad)*255,(0,0),1.2).astype(np.float32)[...,None]/255; return np.where(bad[...,None]==0,a,(f*m+b*(1-m))).astype(np.uint8)
def tex():
    from PIL import Image
    T='/home/claude/site3/tex/'; im=np.array(Image.open(T+'leaf.webp').convert('RGBA')); im[...,:3]=fill(im[...,:3].copy(),im[...,3],170); Image.fromarray(im).save(TX+'T_CLeaf_BC.png')
    a=cv2.cvtColor(cv2.imread(RAW+'impA.png',-1),cv2.COLOR_BGRA2RGBA); al=a[...,3]; l=(a[...,:3]/255.)**2; s=np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055); rgb=(s*255+.5).clip(0,255).astype(np.uint8); Image.fromarray(np.dstack([fill(rgb,al,200),al])).save(TX+'T_CImp_BC.png')
    for s,d in(('bark_brown_02_albedo','T_CBark_BC'),('palm_tree_bark_albedo','T_CPalmBark_BC')): Image.open(T+s+'.jpg').convert('RGB').save(TX+d+'.png')
    n=np.array(Image.open(T+'bark_brown_02_normal.jpg').convert('RGB')); n[...,1]=255-n[...,1]; Image.fromarray(n).save(TX+'T_CBark_N.png')
def inst(top):
    O={str(k):[] for k in range(8)}; cut=0
    for t in J['trees']:
        a,b=loc(t[0],t[2])
        if -27<a<24 and -30<b<48: cut+=1; continue
        O[str(t[5])].append([round(t[0]*100,1),round(t[2]*100,1),round(t[1]*100,1),round(-np.degrees(t[3])%360,1),round(t[4],3),round(t[6],3)])
    MP={'SM_Palm_Date':(6,5.6),'SM_Palm_Coco':(6,9.9),'SM_Tree_Bamboo':(5,11),'SM_Tree_Umbrella':(1,7.5),'SM_Tree_Broad1':(0,10.9),'SM_Tree_Broad2':(0,13.2),'SM_Tree_Broad3':(0,9.6),'SM_Tree_Old':(1,7),'SM_Tree_Small':(2,3.9),'SM_Bush':(7,2.2)}; r=np.random.default_rng(4); add={}
    for m,L in json.load(open('/home/claude/ue/RawAssets/layout.json')).items():
        if m not in MP: continue
        k,h=MP[m]
        for x,y,z,w,s in L:
            a,b=x/100,y/100
            if not(-27<a<24 and -30<b<48): continue
            X,Z=wor(a,b); O[str(k)].append([round(X*100,1),round(Z*100,1),round(z+1328,1),round((w-36.87)%360,1),round(s*h/top[k],3),round(r.uniform(.85,1.12),3)]); add[m]=add.get(m,0)+1
    json.dump(O,open(OUTC+'trees.json','w'),separators=(',',':')); print('cut',cut,'add',add,{k:len(v) for k,v in O.items()})
def blade(fn,seed,n,hh,rad,wd,br):
    r=np.random.default_rng(seed);V=[];F=[];N=[];C=[]
    for i in range(n):
        q=rad*np.sqrt((i+.5)/n);a=i*2.4+r.uniform(-.4,.4);p=np.array([q*np.cos(a),q*np.sin(a),-.015]);z=r.uniform(0,6.283);d=np.array([np.cos(z),np.sin(z),0]);w=np.array([-d[1],d[0],0])*wd*r.uniform(.8,1.3);h=hh*r.uniform(.7,1.2);be=h*r.uniform(.25,.8);b=r.uniform(*br);o=len(V)
        for t in(0,.55): c=p+[0,0,h*t]+d*be*t*t; V+=[c-w*(1-.35*t),c+w*(1-.35*t)]; C+=[[enc(b*(.45+.55*t))]*3+[t]]*2
        V.append(p+[0,0,h*.95]+d*be); C.append([enc(b*1.1)]*3+[1.]); nn=np.array([0,0,1.])-d*.25; N+=[nn/np.linalg.norm(nn)]*5; F+=[(o,o+1,o+3),(o,o+3,o+2),(o+2,o+3,o+4)]
    vi=np.array(F).ravel(); u=np.zeros((len(vi),2)); clear(); export(emit(fn,np.array(V),F,['CGrass'],[0]*len(F),u,u,np.array(N)[vi].tolist(),np.array(C)[vi])); REP[fn]=len(F)
def grass():
    blade('SM_CGrass',7,72,.10,.72,.0075,(.8,1.15)); blade('SM_CGrass_L1',9,26,.11,.72,.016,(.8,1.15)); blade('SM_CGrassT',8,40,.27,.55,.0065,(.9,1.35)); blade('SM_CGrassT_L1',10,15,.28,.55,.013,(.9,1.35))
    w,h=DM['sw'],DM['sh'];x0,z0=DM['x0'],DM['z0'];sd=f32('sd.f32').reshape(h,w);cl=np.fromfile(RAW+'cl.u8',np.uint8).reshape(h,w); blk=np.zeros((h,w),np.uint8); near=np.zeros((h,w),np.uint8)
    px=lambda P:np.round((np.asarray(P,float)-[x0,z0])*2*16).astype(np.int32)
    for b in J['b']:
        if b['p']: q=px(b['p']).reshape(-1,1,2); cv2.fillPoly(blk,[q],255,shift=4); cv2.polylines(blk,[q],True,255,2,shift=4); cv2.fillPoly(near,[q],255,shift=4)
    near=cv2.distanceTransform(255-near,cv2.DIST_L2,5)/2
    for e in J['meta']:   # 鋪面、步道、平台等模型往下投影，不長草
        m=J['mats'][e['mat']]
        if not e['cn'].startswith('Mesh') or e['mat'] in(0,1,2,3,4,5,6,7,280,281,282,283,286,287) or (m['map'] or {}).get('src')=='leaf.webp' or e['inst']: continue
        i=e['id'];p=f32(f'{i}.p').reshape(-1,3);q=np.array(e['M']).reshape(4,4).T;p=p@q[:3,:3].T+q[:3,3];I=np.fromfile(RAW+f'{i}.i',np.uint32).astype(int) if e['ni'] else np.arange(len(p));t=p[I][:,[0,2]].reshape(-1,3,2)
        s=(t[:,:,0].max(1)>x0)&(t[:,:,0].min(1)<x0+w/2)&(t[:,:,1].max(1)>z0)&(t[:,:,1].min(1)<z0+h/2);t=t[s]; d1,d2=t[:,1]-t[:,0],t[:,2]-t[:,0]; ar=np.abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]); t=px(t[ar>.01])
        for c in t: cv2.fillConvexPoly(blk,c.reshape(-1,1,2),255,shift=4)
    pt=cv2.imread(RAW+'pt.png',-1);pa=cv2.resize(pt[...,3],(w,h));wt=cv2.imread(RAW+'wt.png',-1);wg=cv2.resize(wt[...,1],(w,h))  # BGR：G 不變
    xs=x0+(np.arange(w)+.5)/2;zs=z0+(np.arange(h)+.5)/2;X,Z=np.meshgrid(xs,zs);a,b=loc(X,Z)
    ok=(cl==0)&(sd>.7)&((sd<12.4)|(near<25))&(cv2.dilate(blk,np.ones((3,3),np.uint8))==0)&(pa<90)&(wg<110)&~((a>-26.5)&(a<13)&(b>-16)&(b<14)); j,i=np.where(ok); r=np.random.default_rng(3)
    W=(np.exp(-np.maximum(sd[j,i],0)/7)+.35*np.exp(-near[j,i]/9)+.10)*(.55+.45*np.sin(X[j,i]*.21+1.7*np.sin(Z[j,i]*.13))**2+.2); n=min(168000,len(j)); W=W.astype(np.float64); s=r.choice(len(j),n,False,W/W.sum()); x=X[j[s],i[s]]+r.uniform(-.24,.24,n);z=Z[j[s],i[s]]+r.uniform(-.24,.24,n)
    hf=f32('hf.f32').reshape(DM['nz'],DM['nx']);u=((x-x0)/DM['gs']).clip(0,DM['nx']-1.001);v=((z-z0)/DM['gs']).clip(0,DM['nz']-1.001);iu,iv=u.astype(int),v.astype(int);u-=iu;v-=iv;A,B,C_,D_=hf[iv,iu],hf[iv,iu+1],hf[iv+1,iu],hf[iv+1,iu+1];y=np.where(u+v<=1,A+(B-A)*u+(C_-A)*v,D_+(C_-D_)*(1-u)+(B-D_)*(1-v))
    tall=r.random(n)<.07+.12*(np.sin(x*.09+z*.05)>.55); yw=r.uniform(0,360,n);sc=r.uniform(.8,1.35,n); G_=np.column_stack([x*100,z*100,y*100-1,yw,sc]); q=lambda M_:[[round(c[0],1),round(c[1],1),round(c[2],1),round(c[3]),round(c[4],2)] for c in M_.tolist()]
    json.dump({'SM_CGrass':q(G_[~tall]),'SM_CGrassT':q(G_[tall])},open(OUTC+'grass.json','w'),separators=(',',':')); print('ok cells',len(j),'grass',(~tall).sum(),tall.sum()); cv2.imwrite('/tmp/gm.png',cv2.resize(ok.astype(np.uint8)*255,None,fx=.35,fy=.35,interpolation=cv2.INTER_AREA))
if __name__=='__main__':
    tex(); top=trees(); inst(top); grass(); print(top); print(REP)
