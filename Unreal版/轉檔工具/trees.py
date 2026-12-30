import sys; sys.path.insert(0,'/home/claude/ue/Tools')
from mesh import *
import mesh
R='/home/claude/uer/'; mesh.OUT=R+'Raw/Mesh/'
nrm=lambda v:v/(np.linalg.norm(v)+1e-9)
class Tree:
    def __init__(s,seed): s.r=np.random.default_rng(seed); s.V=[];s.F=[];s.N=[];s.U=[];s.C=[];s.n=0; s.tw=[]
    def tube(s,P,rad,seg,tint=(1,1,1),flare=0):
        P=np.array(P,float); m=len(P); L=0; a=None; ph=s.r.uniform(0,6.28); T=np.gradient(P,axis=0); peri=max(1,round(2*np.pi*rad[0]/.9))
        for k in range(m):
            t=nrm(T[k]); a=nrm(np.cross(t,[0,0,1] if abs(t[2])<.9 else [1,0,0])) if a is None else nrm(a-t*(a@t)); b=np.cross(t,a)
            if k: L+=np.linalg.norm(P[k]-P[k-1])
            for j in range(seg+1):
                q=j/seg*2*np.pi; w=rad[k]*(1+.06*np.sin(3*q+ph+L*.7)+(.35*flare*np.exp(-max(P[k][2],0)/.35)*(.5+.5*np.sin(5*q+ph)))); d=a*np.cos(q)+b*np.sin(q)
                s.V.append(P[k]+d*w);s.N.append(d);s.U.append((j/seg*peri,L/1.1));s.C.append(tint)
            if k:
                o=s.n+(k-1)*(seg+1)
                for j in range(seg): s.F+=[(o+j,o+j+1,o+seg+1+j),(o+j+1,o+seg+2+j,o+seg+1+j)]
        s.n+=m*(seg+1)
    def curve(s,a,d,L,n,up=0.,wob=.12):
        p=np.array(a,float);d=nrm(np.array(d,float));o=[p.copy()]
        for i in range(n): d=nrm(d+np.array([0,0,up])/n+s.r.normal(0,wob/np.sqrt(n),3)); p=p+d*L/n; o.append(p.copy())
        return np.array(o)
    def twig(s,p,d,sc,k=None,sq=1.): s.tw.append([*p,*nrm(d),s.r.uniform(0,360),sc*s.r.uniform(.82,1.2),int(s.r.integers(0,5)) if k is None else k,sq])
def broad(seed,H,th,r,RX,flat,limbs,sub,tws,up=.35,droop=0.,tint=(1,1,1),lead=True,dens=1.,sq=1.):
    t=Tree(seed); R_=t.r; cz=th+(H-th)*(.52 if not flat else .72); RZ=(H-th)*(.52 if not flat else .32)
    top=th+(H-th)*(.62 if lead else .05); tr=t.curve((0,0,-.35),(R_.normal(0,.05),R_.normal(0,.05),1),top+.35,9,0,.10); f=np.linspace(0,1,len(tr)); t.tube(tr,r*(1.15-.75*f if lead else 1.1-.22*f-.30*np.clip((f-.86)/.14,0,1)),14,tint,1)
    def crown(a,el): return np.array([np.cos(a)*np.cos(el)*RX,np.sin(a)*np.cos(el)*RX,cz+np.sin(el)*RZ])
    for i in range(limbs):
        g=(i+.5)/limbs; a=i*2.39996+R_.uniform(-.25,.25); z=th+(top-th)*(g if lead else 1)*.96-(0 if lead else .30+.10*i); j=np.interp(z,tr[:,2],np.arange(len(tr))); b=tr[int(j)]+(tr[min(int(j)+1,len(tr)-1)]-tr[int(j)])*(j%1)
        el=(-.25+1.45*g) if not flat else R_.uniform(.02,.42)+(.5 if i%4==3 else 0); e=crown(a,el)*np.array([1,1,1]); d=e-b; L=np.linalg.norm(d)*.86; r1=r*(.42-.16*g)*(1 if lead else 1.75)
        d0=nrm(nrm(d)*np.array([1,1,.55 if not flat else 1.5])+np.array([0,0,.25])); q=[b]; dd=d0; n=7
        for k in range(n): dd=nrm(dd*(1-k/n)+nrm(e-q[-1])*(k/n+.25)+R_.normal(0,.10,3)); q.append(q[-1]+dd*L/n)
        q=np.array(q); t.tube(q,r1*(1-.80*np.linspace(0,1,n+1)),8,tint)
        for m in range(sub):
            h=.28+.72*(m+.6)/sub; k=h*n; k0=min(int(k),n-1); p=q[k0]+(q[k0+1]-q[k0])*(k-k0); ax=nrm(q[k0+1]-q[k0]); sd=nrm(np.cross(ax,[0,0,1]))*(1 if m%2 else -1); d2=nrm(ax*.75+sd*R_.uniform(.6,1.0)+np.array([0,0,(.05 if flat else R_.uniform(-.15,.5))])); L2=L*R_.uniform(.30,.46)*(1.15-.55*h)+.35
            c=t.curve(p,d2,L2,5,up*.6,.35); t.tube(c,r1*(.40-.18*h)*(1-.82*np.linspace(0,1,6)),6,tint)
            nt=max(3,int(round((4+L2*2.6)*dens)))
            for u in range(nt):
                w=.25+.75*(u+.5)/nt; k=w*5; k0=min(int(k),4); p3=c[k0]+(c[k0+1]-c[k0])*(k-k0); ax3=nrm(c[k0+1]-c[k0]); d3=nrm(ax3*.6+nrm(np.cross(ax3,[0,0,1]))*(1 if u%2 else -1)*R_.uniform(.5,1.1)+np.array([0,0,R_.uniform(-.25,.55)-droop])); L3=R_.uniform(.28,.6)*(1 if H>7 else .6)
                e3=p3+d3*L3; t.tube([p3,p3+d3*L3*.5+[0,0,.02],e3],[r1*.10+.004,r1*.06+.003,.003],4,tint); t.twig(e3-d3*.12,d3+np.array([0,0,.12-droop]),tws,sq=sq); t.twig(p3+d3*L3*.45,d3+R_.normal(0,.7,3)+np.array([0,0,.2-droop]),tws*.9,sq=sq)
            t.twig(c[-1]-nrm(c[-1]-c[-2])*.1,c[-1]-c[-2],tws*1.05,sq=sq)
        t.twig(q[-1],q[-1]-q[-2],tws*1.1,sq=sq)
    return t
def bamboo(seed):
    t=Tree(seed);R_=t.r
    for i in range(22):
        a=R_.uniform(0,6.28);rr=np.sqrt(R_.uniform(0,1))*1.05; H=R_.uniform(8.5,12.5); c=t.curve((np.cos(a)*rr,np.sin(a)*rr,-.2),(np.cos(a)*.10,np.sin(a)*.10,1),H,12,0,.06); f=np.linspace(0,1,13); c[:,0]+=np.cos(a)*f**3*2.3; c[:,1]+=np.sin(a)*f**3*2.3; c[:,2]-=f**4*1.4; t.tube(c,.052*(1-.8*f)+.006,8,(.62,.78,.30))
        for k in range(34): h=R_.uniform(.26,1)*12;k0=min(int(h),11);p=c[k0]+(c[k0+1]-c[k0])*(h-k0);b=R_.uniform(0,6.28);d=np.array([np.cos(b),np.sin(b),R_.uniform(-.1,.5)]); e=p+nrm(d)*R_.uniform(.3,.9); t.tube([p,e],[.008,.003],4,(.62,.78,.30)); t.twig(e-nrm(d)*.1,d-np.array([0,0,.35]),1.15,sq=.45)
    return t
def bush(seed):
    t=Tree(seed);R_=t.r
    for i in range(16):
        a=i*2.4;d=np.array([np.cos(a)*.7,np.sin(a)*.7,R_.uniform(.6,1.3)]);c=t.curve((np.cos(a)*.08,np.sin(a)*.08,-.05),d,R_.uniform(.6,1.0),4,.2,.3);t.tube(c,.018*(1-.7*np.linspace(0,1,5)),5)
        for k in(1,2,3,4): t.twig(c[k],(c[k]-c[k-1])+R_.normal(0,.12,3),.62); t.twig(c[k],R_.normal(0,1,3)+[0,0,.5],.55)
    return t
def palm(seed):
    t=Tree(seed);R_=t.r; c=t.curve((0,0,-.3),(.04,.02,1),8.4,12,0,.05); f=np.linspace(0,1,13); t.tube(c,.24-.09*f+.12*np.exp(-f*14),14); top=c[-1]
    for i in range(26):
        a=i*2.39996; g=i/26; e=1.35-g*1.9; L=R_.uniform(2.7,3.4); p=top.copy(); hd=np.array([np.cos(a),np.sin(a),0]); sd=np.array([-np.sin(a),np.cos(a),0]); P=[p]; E=[e]
        for k in range(12): p=p+(hd*np.cos(e)+np.array([0,0,1.])*np.sin(e))*L/12; e-=.085+.012*k; P.append(p);E.append(e)
        t.tube(P,.028*(1-.85*np.linspace(0,1,13))+.002,5,(.55,.72,.28)); P=np.array(P)
        for k in range(46):
            w=.10+.9*k/45; j=w*12;j0=min(int(j),11);q=P[j0]+(P[j0+1]-P[j0])*(j-j0); ax=nrm(P[j0+1]-P[j0]); ll=.62*np.sin(np.pi*min(1,.18+w*.80))+.10; wd=.026
            for s_ in(-1,1):
                d=nrm(sd*s_+ax*.75+np.array([0,0,-.10])); nn=nrm(np.cross(d,ax)*s_); nn=nn if nn[2]>0 else -nn; m=q+d*ll*.55+np.array([0,0,-.02]); e_=q+d*ll+np.array([0,0,-.16*ll-.05]); wv=nrm(np.cross(nn,d))*wd; o=t.n; k_=.75+.35*R_.random()
                t.V+=[q-wv*.5,q+wv*.5,m-wv,m+wv,e_]; t.N+=[nn]*5; t.U+=[(5+0,0),(6,0),(5,.5),(6,.5),(5.5,1)]; t.C+=[(k_*.30,k_*.52,k_*.12)]*5; t.F+=[(o,o+1,o+3,'L'),(o,o+3,o+2,'L'),(o+2,o+3,o+4,'L')]; t.n+=5
    return t
SPEC={ # 種類: 兩個變化
 '0':[broad(s,9.6,2.6,.27,4.6,0,9,5,1.0) for s in(21,22)], '1':[broad(s,9.8,3.2,.33,6.2,1,9,6,1.05,up=.2) for s in(46,47)], '2':[broad(s,5.8,1.7,.12,2.3,0,7,4,.72) for s in(63,64)], '3':[broad(s,5.6,1.6,.12,2.6,0,7,4,.75) for s in(87,)],
 '4':[broad(33,7.2,2.6,.25,3.2,0,8,5,1.0,droop=1.0,sq=.5)], '5':[bamboo(s) for s in(77,78)], '6':[palm(12)], '7':[bush(s) for s in(9,10)],
 '8':[broad(141,8.6,2.7,.30,6.4,1,6,7,.95,up=.1,lead=False,tint=(.8,.76,.74),dens=.9)], '9':[broad(173,9.8,3.3,.28,5.8,1,5,7,.95,up=.1,lead=False,tint=(.8,.76,.74),dens=.9)], '10':[broad(219,7.6,2.5,.29,5.8,1,6,6,.85,up=.1,lead=False,tint=(.8,.76,.74),dens=.65)], '11':[broad(407,8.4,3.9,.26,2.6,0,6,4,.9,dens=.6,tint=(1.5,1.5,2.0))]}
tw={}
for k,L in SPEC.items():
    for i,t in enumerate(L):
        clear(); n='SM_T_%s_%d'%(k,i); F=[f[:3] for f in t.F]; leaf=np.array([len(f)>3 for f in t.F]); V=np.array(t.V)*[1,1,1]; Nn=np.array(t.N); g=np.cross(V[[f[1] for f in F]]-V[[f[0] for f in F]],V[[f[2] for f in F]]-V[[f[0] for f in F]]); F=np.array(F); fl=(g*Nn[F].mean(1)).sum(1)<0; F[fl]=F[fl][:,[0,2,1]]; vi=F.ravel()
        slots=['TPalm' if k=='6' else 'TBark' if k!='5' else 'TBam']+(['TPalmLeaf'] if leaf.any() else []); C=np.column_stack([np.sqrt(np.clip(np.array(t.C)/2.5,0,1)),np.clip(V[:,2]/10,0,1)])
        export(emit(n,V,F.tolist(),slots,leaf.astype(int).tolist(),np.array(t.U)[vi],None,Nn[vi].tolist(),C[vi])); tw[n]=[[round(float(v),4) for v in q] for q in t.tw]; print('  twigs',len(t.tw),'H',V[:,2].max().round(1),'R',np.abs(V[:,:2]).max().round(1))
json.dump(tw,open(R+'Raw/twigs.json','w'),separators=(',',':'))
