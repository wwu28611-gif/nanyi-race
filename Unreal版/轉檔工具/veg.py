import sys; sys.path[:0]=['/home/claude/ue/Tools','/home/claude/uer/xw']
from fr import *
import cv2,glob
from scipy.spatial import cKDTree
kt=cKDTree(TR); R='/home/claude/uer/xw/raw/'
T=json.load(open('/home/claude/race/raw/track.json'))['trees']; A=np.array([[t[0],t[2]] for t in T]); d,i=kt.query(A); s,o,k=proj(A[:,0],A[:,1],i); dd=np.where(d<40,np.abs(o)*(d<40)+0*d,d); 
bad=(d<60)&(np.abs(o)<W[k]+1.2)&(np.hypot(*(np.stack(at(s,0*s)[:2],1)-A).T)<W[k]+1.5); print('tree in lane',bad.sum())
json.dump([[round(t[0]*100,1),round(t[2]*100,1),round(t[1]*100,1),round(-np.degrees(t[3])%360,1),t[4],t[5],t[6],round(float(q),1)] for t,q in zip(T,d)],open(OUTR+'trees.json','w'),separators=(',',':')); print('trees',len(T),np.bincount([t[5] for t in T]))
w,h=2774,2843;x0,z0=-690.,-710.7;sd=np.fromfile(R+'O_s2.bin',np.float32).reshape(h,w);cl=np.fromfile(R+'O_c2.bin',np.uint8).reshape(h,w);blk=np.zeros((h,w),np.uint8)
q=np.load('/home/claude/uer/xw/bld.npz');P=q['P'];TT=q['T'];nm=json.load(open('/home/claude/uer/xw/slots_c.json')); P=P[TT!=nm.index('Leaf')]; c=P.mean(1); g=hAt(c[:,0],c[:,2]); lo=P[...,1].min(1); m=lo<g+.6; t=P[m][...,[0,2]]; e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]; ar=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]); L=np.abs(t-t.mean(1,keepdims=True)).max((1,2)); t=t[(ar>.01)|(L>.4)]
for z in np.round((t-[x0,z0])*2*16).astype(np.int32): cv2.fillConvexPoly(blk,z.reshape(-1,1,2),255,shift=4)
pa=cv2.resize(cv2.imread(R+'paint.png',-1)[...,3],(w,h)); wg=cv2.resize(cv2.imread(R+'wt0.png',-1)[...,1],(w,h)); X,Z=np.meshgrid(x0+(np.arange(w)+.5)/2,z0+(np.arange(h)+.5)/2)
ok=(cl==0)&(sd>.7)&(cv2.dilate(blk,np.ones((3,3),np.uint8))==0)&(pa<90)&(wg<110); j,i=np.where(ok); dt,ii=kt.query(np.c_[X[j,i],Z[j,i]]); far=dt-W[ii]; keep=(dt<120)&(far>1.15); j,i,far=j[keep],i[keep],far[keep]
r=np.random.default_rng(3); p=(np.exp(-np.maximum(far-4,0)/14)+.05)*(.55+.45*np.sin(X[j,i]*.21+1.7*np.sin(Z[j,i]*.13))**2+.2); n=170000; near=far<34
def pick(mask,n): a=np.where(mask)[0]; return a[r.choice(len(a),n,n>len(a),p[a]/p[a].sum())]
S=np.r_[pick(near,150000),pick(~near,45000)]; n=len(S); x=X[j[S],i[S]]+r.uniform(-.25,.25,n); z=Z[j[S],i[S]]+r.uniform(-.25,.25,n); y=hAt(x,z); tall=r.random(n)<.07+.14*(np.sin(x*.09+z*.05)>.55); yw=r.uniform(0,360,n);sc=r.uniform(.8,1.35,n); G=np.c_[x*100,z*100,y*100-1,yw,sc]; f=lambda M_:[[round(c[0],1),round(c[1],1),round(c[2],1),round(c[3]),round(c[4],2)] for c in M_.tolist()]
json.dump({'SM_CGrass':f(G[~tall]),'SM_CGrassT':f(G[tall])},open(OUTR+'grass.json','w'),separators=(',',':')); print('grass cand',len(j),near.sum(),'n',(~tall).sum(),tall.sum())
cam={}
for s_,o_,k_ in((22,0,'00_start'),(238,0,'01_music'),(700,0,'02_lawn'),(860,0,'03_guoyue'),(945,-1,'04_shed'),(975,0,'05_wall'),(1060,1,'06_hairpin'),(1271,0,'07_studio'),(1500,0,'08_avenue'),(1780,0,'09_han'),(1850,0,'10_lake'),(1985,0,'11_lib'),(2290,0,'12_gate'),(2450,0,'13_finish')):
    a,b=at(float(s_),o_),at(float(min(s_+35,TN-1)),0.); cam[k_]=[[round(a[0]*100),round(a[1]*100),round(float(strip(np.array([float(s_)]),np.array([float(o_)]))[0])*100+190)],[round(b[0]*100),round(b[1]*100),round(float(SH[min(s_+35,TN-1),10])*100+140)]]
h=TH[30]; json.dump({'cams':cam,'start':[round(TR[30,0]*100),round(TR[30,1]*100),round(SH[30,10]*100+100),round(float(np.degrees(np.arctan2(np.cos(h),np.sin(h)))),1)]},open(OUTR+'cams.json','w'))
