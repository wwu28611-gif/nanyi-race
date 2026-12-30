import numpy as np, json
from mesh import hgt, road_s, D, CG
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import map_coordinates
t=np.load('/tmp/terr.npz');Zf=RegularGridInterpolator((t['ga'],t['gb']),t['Z'],bounds_error=False,fill_value=0)
r=np.random.default_rng(9);I={}
def put(m,a,b,s=1,yaw=None,dz=0,rs=(.9,1.12)):
    z=float(Zf([[a,b]])[0]);I.setdefault(m,[]).append([round(a*100,1),round(b*100,1),round((z+dz)*100,1),round(r.uniform(0,360) if yaw is None else yaw,1),round(s*r.uniform(*rs),3)])
def court(a,b,m=0): return (a>-26.6-m)&(a<8.2+m)&(b>-9.9-m)&(b<12.9+m)
def path2(a,b):  # 右側支路（通往停車場的小路，路寬3.6）
    best=np.full(np.shape(a),1e9)
    for q in D['R']:
        if q['h']>=4: continue
        P=np.array(q['p'])
        for p,k in zip(P[:-1],P[1:]):
            d=k-p;u=np.clip(((a-p[0])*d[0]+(b-p[1])*d[1])/(d@d+1e-9),0,1);best=np.minimum(best,np.hypot(a-p[0]-u*d[0],b-p[1]-u*d[1])-q['h'])
    return best
lake=lambda a,b:map_coordinates((CG==4).astype(float),[(np.asarray(a)+120)/2,(np.asarray(b)+125)/2],order=1)
put('SM_Tree_Old',-16.5,-17.5,1.05,yaw=20,rs=(1,1)); put('SM_Tree_Old',-13,-31,.9); put('SM_Tree_Small',-12,-15,.9); put('SM_Tree_Small',-3.5,-21,1.1)
for a,b in[(-19,24),(-17,29),(-20,33),(-15,35),(-19.5,39.5),(-13,41),(-18,46),(-12,48)]: put('SM_Palm_Date',a+r.normal(0,.5),b+r.normal(0,.5),1)
for a,b in[(-13,26),(-8,33),(-3,24.5)]: put('SM_Palm_Royal',a,b,.95)
# 後方山坡的樹林：越靠近越密
pts=[]
for k in range(60000):
    a,b=r.uniform(-14,118),r.uniform(-118,82)
    if a<14 and -22<b<60 or court(a,b,3): continue
    if a<20 and b>20: continue
    if (0<a<66) and (80<b): continue
    if 24<a<42 and 36<b<54: continue
    if road_s(np.array([a]),np.array([b]))[0]<9 or path2(np.array([a]),np.array([b]))[0]<2.5: continue
    edge=(a-14) if b>-22 else max(a-14,-b-24); gap=4.0 if edge<25 else 5.6
    if any((a-x)**2+(b-y)**2<gap*gap for x,y in pts): continue
    pts.append((a,b))
    if len(pts)>620: break
for a,b in pts: put(['SM_Tree_Broad1','SM_Tree_Broad2','SM_Tree_Broad3'][r.integers(3)],a,b,1.0,rs=(.72,1.18))
for a,b in pts[:260]: 
    for j in range(2): x,y=a+r.normal(0,2.4),b+r.normal(0,2.4); (not court(x,y,1.5)) and x>9 and put('SM_Bush',x,y,1.0,rs=(.6,1.3))
# 路對面靠湖的樹
for b in np.arange(-70,80,9.5): 
    a=-43-r.uniform(0,3); y=b+r.normal(0,2)
    if abs(y-2)>13 and lake([a],[y])[0]<.2: put(['SM_Tree_Broad1','SM_Tree_Broad3'][r.integers(2)],a,y,.85)
# 落葉：老樹下、牆角、路緣；雜草：矮牆外側和鋪面邊
def flat(m,a,b,z,s=(.7,1.3)): I.setdefault(m,[]).append([round(a*100,1),round(b*100,1),round(z*100,1),round(r.uniform(0,360),1),round(r.uniform(*s),2)])
for k in range(300):
    a,b=-15+r.normal(0,5.5),-17.5+r.normal(0,5.5)
    if not court(a,b,.4) and road_s(np.array([a]),np.array([b]))[0]>5.8: put('SM_Fallen',a,b,1,dz=.03)
for k in range(150):
    a=-21+abs(r.normal(0,5));b=-9.2+abs(r.normal(0,1.1))
    if a<-7.6: flat('SM_Fallen',a,b,.0,(.35,.8))
for k in range(60): flat('SM_Fallen',r.uniform(-21,-7),r.uniform(-9,3),.0,(.2,.5))
for k in range(70): flat('SM_Fallen',r.uniform(-8.5,-6.8),11.2+r.normal(0,.4),.0,(.3,.6))
for a in np.arange(-23,-7,.34): put('SM_Weed',a+r.normal(0,.1),-9.78-abs(r.normal(0,.08)),1,rs=(.6,1.5)); put('SM_Weed',a+r.normal(0,.1),12.55+abs(r.normal(0,.08)),1,rs=(.6,1.5))
for b in np.arange(-15.5,-9.6,.4): put('SM_Weed',-7.65-abs(r.normal(0,.06)),b,1,rs=(.6,1.4))
for k in range(26): flat('SM_Weed',r.choice([-17.4,-13.8,-10.2])+r.normal(0,.01),r.uniform(-9,3),-.03,(.25,.5))
TG=0
for k in range(9000):
    a,b=r.uniform(8,40),r.uniform(-60,60)
    if court(a,b,1) or (a<13 and -9<b<12) or path2(np.array([a]),np.array([b]))[0]<.6 or (24<a<42 and 38<b<52): continue
    if a<16 and b>14 and r.random()<.7: continue
    put('SM_TallGrass',a,b,1,rs=(.6,1.35)); TG+=1
n0=sum(map(len,I.values()))
N=130000;a=np.concatenate([r.uniform(-45,22,N),r.uniform(-28,8,N)]);b=np.concatenate([r.uniform(-48,50,N),r.uniform(-30,32,N)])
ok=~court(a,b,.12)&(road_s(a,b)>5.75)&(path2(a,b)>.3)&(lake(a,b)<.3); a,b=a[ok],b[ok]; patch=np.sin(a*.31+1.3*np.sin(b*.17))+np.sin(b*.27+a*.11); z=Zf(np.stack([a,b],-1)); keep=r.random(len(a))<np.clip(.72+.25*patch,.15,1);a,b,z,patch=a[keep],b[keep],z[keep],patch[keep]
kind=np.where(r.random(len(a))<.10+.16*(patch<-.5),2,np.where(r.random(len(a))<.35,1,0))
for k,m in enumerate(['SM_Grass_A','SM_Grass_B','SM_Grass_Dry']):
    q=kind==k; I[m]=[[round(x*100,1),round(y*100,1),round(w*100,1),round(h,1),round(s,2)] for x,y,w,h,s in zip(a[q],b[q],z[q],r.uniform(0,360,q.sum()),r.uniform(.75,1.4,q.sum()))]
json.dump(I,open('../RawAssets/layout.json','w'),separators=(',',':'));print({k:len(v) for k,v in I.items()})
