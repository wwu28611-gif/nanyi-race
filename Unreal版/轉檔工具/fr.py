from mesh import *
import mesh
OUTR='/home/claude/uer/Raw/'; mesh.OUT=OUTR+'Mesh/'
_s=json.load(open('/home/claude/uer/work/strip.json')); _d=json.load(open('/home/claude/uer/work/dump_go.json')); TR=np.array(_s['TR'],float); SH=np.array(_s['H'],float); TN=len(TR); W=np.array(_d['TW'],float); RL=np.array(_d['RL'],float); TK=np.array(_d['TK'],float); LM=_d['LM']; CL=np.array(json.load(open('/home/claude/race/clear.json')),float); START,FIN=56,TN-62
_t=np.zeros_like(TR); _t[1:-1]=TR[2:]-TR[:-2]; _t[0]=TR[1]-TR[0]; _t[-1]=TR[-1]-TR[-2]; TH=np.arctan2(_t[:,0],_t[:,1]); THu=np.unwrap(TH); print('TH check',np.abs(np.angle(np.exp(1j*(TH-np.array(_d['TH']))))).max())
_g=np.fromfile('/home/claude/uer/xw/raw/hf.bin',np.float32).reshape(356,347).astype(float)
def hAt(x,z):
    x=np.asarray(x,float);z=np.asarray(z,float);u=np.clip((x+690)/4,0,346-.001);v=np.clip((z+710.7)/4,0,355-.001);i=u.astype(int);j=v.astype(int);u=u-i;v=v-j;a,b,c,e=_g[j,i],_g[j,i+1],_g[j+1,i],_g[j+1,i+1];return np.where(u+v<=1,a+(b-a)*u+(c-a)*v,e+(c-e)*(1-u)+(b-e)*(1-v))
lin=lambda A,s:np.interp(s,np.arange(TN),A)
def at(s,o):
    h=lin(THu,s); return lin(TR[:,0],s)-np.cos(h)*o,lin(TR[:,1],s)+np.sin(h)*o,h
def strip(s,o):
    s=np.clip(s,0,TN-1);i=np.minimum(s.astype(int),TN-2);f=s-i;q=np.clip(o+10,0,20);j=np.minimum(q.astype(int),19);g=q-j;return (SH[i,j]*(1-g)+SH[i,j+1]*g)*(1-f)+(SH[i+1,j]*(1-g)+SH[i+1,j+1]*g)*f
def proj(x,z,i):
    s=i.astype(float)
    for _ in range(4):
        X,Z,h=at(s,0*s); s=np.clip(s+((x-X)*np.sin(h)+(z-Z)*np.cos(h))/1.0,0,TN-1)
    X,Z,h=at(s,0*s); return s,-(x-X)*np.cos(h)+(z-Z)*np.sin(h),np.round(s).astype(int)
enc=lambda c:np.sqrt(np.clip(np.asarray(c,float)/2.5,0,1))
def hexc(h): c=np.array([(h>>16)&255,(h>>8)&255,h&255])/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
B3=lambda P:np.asarray(P,float)[...,[0,2,1]]*[1,-1,1]
def gout(name,P,N,F,slot,col=None):
    clear(); V=B3(P); NN=B3(N/np.linalg.norm(N,axis=1,keepdims=True)); F=np.asarray(F); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); F=np.where((n[:,2]<0)[:,None],F[:,[0,2,1]],F); vi=F.ravel(); uv=V[vi][:,:2]/100
    export(emit(name,V,F.tolist(),[slot],[0]*len(F),uv,uv,NN[vi].tolist(),None if col is None else col[vi]))
class Bag:
    """收集三角形：add(點, 面, 槽, uv, 色(線性編碼後4), smooth)"""
    def __init__(s): s.L=[]
    def add(s,P,F,slot,uv=None,col=(1,1,1,.5),smooth=False,N=None):
        P=np.asarray(P,float);F=np.asarray(F,int); g=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
        if N is not None: n=np.asarray(N,float)[F]
        elif smooth:
            k=np.round(P,4);_,inv=np.unique(k,axis=0,return_inverse=True);inv=inv.reshape(-1);A=np.zeros((inv.max()+1,3));[np.add.at(A,inv[F[:,i]],g) for i in range(3)];n=A[inv[F]]
        else: n=np.repeat(g[:,None],3,1)
        n=n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-12); uv=np.zeros((len(P),2)) if uv is None else np.asarray(uv,float); col=np.asarray(col,float); col=np.broadcast_to(col,(len(P),4)); ok=np.linalg.norm(g,axis=1)>1e-10
        s.L.append((slot,P[F][ok],n[ok],uv[F][ok],col[F][ok]))
    def out(s,name):
        if not s.L: return 0
        clear(); names=sorted({l[0] for l in s.L}); mi=np.concatenate([[names.index(l[0])]*len(l[1]) for l in s.L]); P,N,U,C=[np.concatenate([l[k] for l in s.L]) for k in(1,2,3,4)]
        Vq,inv=np.unique(np.round(B3(P.reshape(-1,3)),5),axis=0,return_inverse=True); F=inv.reshape(-1,3); good=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); cr=np.repeat(good,3)
        export(emit(name,Vq,F[good].tolist(),names,mi[good].tolist(),U.reshape(-1,2)[cr],U.reshape(-1,2)[cr],B3(N.reshape(-1,3))[cr].tolist(),C.reshape(-1,4)[cr])); return int(good.sum())
