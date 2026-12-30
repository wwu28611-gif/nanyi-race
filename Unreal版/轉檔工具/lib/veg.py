import numpy as np, sys, json
from mesh import *
def tubes(paths,sides):
    V,F,U,N=[],[],[],[];o=0
    for P,R_ in paths:
        P=np.array(P);k=max(3,int(sides*min(1,(R_[0]/.12)**.4)));n=len(P);d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;u=np.cross(d[0],[.3,.1,1.]) if abs(d[0][2])<.95 else np.cross(d[0],[1,0,0]);u/=np.linalg.norm(u);t=np.arange(k+1)/k*2*np.pi;L=0
        for i in range(n):
            u=u-d[i]*(u@d[i]);u/=np.linalg.norm(u);v=np.cross(d[i],u);nn=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v;V.append(P[i]+nn*R_[i]);N.append(nn);L+=0 if i==0 else np.linalg.norm(P[i]-P[i-1]);U.append(np.stack([t/(2*np.pi)*max(1,round(R_[0]*6.28)),np.full(k+1,L)],-1))
        I=o+np.arange(n*(k+1)).reshape(n,k+1);F.append(np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4));o+=n*(k+1)
    return np.vstack(V),np.vstack(F),np.vstack(U),np.vstack(N)
def leaves(pos,dirs,size,asp,r,droop=.2,fold=.25):
    """每片葉子：中脈對折的兩個三角形×2"""
    n=len(pos);s=size*r.uniform(.7,1.25,n)[:,None];d=dirs+r.normal(0,.55,(n,3));d[:,2]-=droop;d/=np.linalg.norm(d,axis=1,keepdims=True);up=np.tile([0,0,1.],(n,1))+r.normal(0,.45,(n,3));w=np.cross(d,up);w/=np.linalg.norm(w,axis=1,keepdims=True)+1e-9;nn=np.cross(w,d);m=pos+d*s*.45
    V=np.stack([pos,m-w*s*asp*.5+nn*s*fold*.3,pos+d*s-np.array([0,0,1])*s*droop*.4,m+w*s*asp*.5+nn*s*fold*.3],1).reshape(-1,3);I=np.arange(n)*4;F=np.concatenate([np.stack([I,I+1,I+2],-1),np.stack([I,I+2,I+3],-1)]);N=np.repeat(nn,4,0);c=np.repeat(r.random(n),4);return V,F,N,c
def tree(name,seed,h,trunk_r,levels,spread,crown,leaf,nleaf,lean=(0,0),flat=0,barkm='Bark',leafm='LeafA',first=.35,wig=.12,kids=(7,6,6)):
    r=np.random.default_rng(seed);paths=[];tips=[]
    def grow(p,d,L,R0,lv):
        n=max(4,int(L/.35)) if lv<2 else 4;P=[p];D=[d];q=p.copy();e=d.copy()
        for i in range(n):
            e=e+r.normal(0,wig*(1+.4*lv),3);e[2]+=(.10-flat*.22*(lv>0))*(1 if lv else .6);e/=np.linalg.norm(e);q=q+e*L/n;P.append(q.copy());D.append(e.copy())
        end=.55 if lv==0 else .25;R_=R0*np.linspace(1,end,n+1)
        if lv==0: R_[0]*=1.5;R_[1]*=1.12
        paths.append((P,R_))
        if lv>=levels:
            for i in range(1,n+1): tips.append((P[i],D[i]))
            return
        k=kids[min(lv,len(kids)-1)];
        for j in range(k):
            t=first+(1-first)*((j+r.random()*.6)/k) if lv==0 else .25+.75*(j+r.random()*.7)/k;t=min(t,.999);x=t*n;i=int(x);b=np.array(P[i])*(1-x+i)+np.array(P[min(i+1,n)])*(x-i);az=j*2.4+r.uniform(-.5,.5);a=spread*r.uniform(.75,1.2)*(1-.25*(t if lv==0 else 0));u=np.cross(D[i],[.2,.4,1.]);u/=np.linalg.norm(u);v=np.cross(D[i],u);nd=np.array(D[i])*np.cos(a)+(np.cos(az)*u+np.sin(az)*v)*np.sin(a)
            if flat and nd[2]<.05: nd[2]=.05+abs(nd[2])*.3
            nd/=np.linalg.norm(nd);grow(b,nd,L*crown*r.uniform(.7,1.1)*(1-.35*t if lv==0 else 1),max(.006,R_[i]*r.uniform(.45,.62)),lv+1)
        if lv: tips.append((P[-1],D[-1]))
    grow(np.zeros(3),np.array([lean[0],lean[1],1.])/np.linalg.norm([lean[0],lean[1],1.]),h,trunk_r,0)
    V,F,U,N=tubes(paths,12);tp=np.array([t[0] for t in tips]);td=np.array([t[1] for t in tips]);ix=r.integers(0,len(tp),nleaf);pos=tp[ix]+r.normal(0,1,(nleaf,3))*(leaf[0]*.9 if flat else .30*min(1,h/5))*r.uniform(.3,1.15,(nleaf,1));cen=tp.mean(0);out=pos-cen;out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-6;lv,lf,ln,lc=leaves(pos,td[ix]*.6+out*.5,leaf[0],leaf[1],r)
    ln=ln*.45+np.repeat(out,4,0)*.55+[0,0,.35];ln/=np.linalg.norm(ln,axis=1,keepdims=True); rad=np.linalg.norm((lv-cen)/(np.ptp(tp,axis=0)/2+.1),axis=1).clip(0,1.2)/1.2
    return fin(name,V,F,U,N,barkm,lv,lf,ln,lc,leafm,rad)
def fin(name,V,F,U,N,barkm,lv,lf,ln,lc,leafm,rad):
    VV=np.vstack([V,lv]);FF=F.tolist()+(lf+len(V)).tolist();vi=np.concatenate([F.ravel(),(lf+len(V)).ravel()]);UV=np.vstack([U,np.zeros((len(lv),2))]);C=np.vstack([np.tile([.5,1,0,1.],(len(V),1)),np.stack([lc,rad,np.zeros(len(lv)),np.ones(len(lv))],-1)]);NN=np.vstack([N,ln]);lo=VV.min(0);hi=VV.max(0);print(name,'size',(hi-lo).round(1),'leaf',len(lv)//4)
    return emit(name,VV,FF,[barkm,leafm],[0]*len(F)+[1]*len(lf),UV[vi],UV[vi],NN[vi].tolist(),C[vi])
def palm(name,seed,h,tr,nf,fl,date):
    r=np.random.default_rng(seed);z=np.linspace(0,h,max(6,int(h*3)));P=np.stack([np.sin(z*.25)*.12*(0 if date else 1),np.cos(z*.2)*.1*(0 if date else 1)-(.1 if not date else 0),z],-1);R_=tr*(1.15-.25*z/h+(.35*np.exp(-z/.35)));R_=R_ if not date else R_*(1+.1*np.sin(z*14));paths=[(P,R_)];top=P[-1];Ls=[];Lf=[];Ln=[];Lc=[];Lr=[];o=0
    if not date: paths.append(([top,top+[0,0,1.3]],[tr*.8,tr*.35]));top=top+[0,0,1.1]
    for i in range(nf):
        az=i*2.39996+r.normal(0,.1);el=np.interp(i/nf,[0,1],[1.35,-.45 if date else -.15])+r.normal(0,.06);L=fl*r.uniform(.85,1.1);n=16;p=top.copy();Q=[p];e=el
        for k in range(n): e-=(.075 if date else .095)*(1+.5*(k/n));p=p+np.array([np.cos(az)*np.cos(e),np.sin(az)*np.cos(e),np.sin(e)])*L/n;Q.append(p)
        Q=np.array(Q);paths.append((Q,np.linspace(.03,.006,n+1)));m=int(L*(26 if date else 40));t=np.sort(r.uniform(.1,1,m));x=t*n;ii=np.minimum(x.astype(int),n-1);b=Q[ii]*(1-x+ii)[:,None]+Q[ii+1]*(x-ii)[:,None];d=Q[ii+1]-Q[ii];d/=np.linalg.norm(d,axis=1,keepdims=True);side=np.array([-np.sin(az),np.cos(az),0]);up=np.cross(d,side)*-1;up=np.where(up[:,2:]<0,-up,up)
        for s in(-1,1):
            ll=(.62 if date else .85)*np.sin(np.pi*(.12+.86*t))**.7*r.uniform(.85,1.1,m)*(fl/4);dd=side*s*.8+d*.62+up*(.35 if date else .12);dd/=np.linalg.norm(dd,axis=1,keepdims=True);w=np.cross(dd,up);w/=np.linalg.norm(w,axis=1,keepdims=True);W=.017 if date else .017;tip=b+dd*ll[:,None]-np.array([0,0,1])*(ll**2*(.18 if date else .45))[:,None];md=b+dd*ll[:,None]*.5
            v=np.stack([b,md-w*W,tip,md+w*W],1).reshape(-1,3);I=o+np.arange(m)*4;Ls.append(v);Lf.append(np.concatenate([np.stack([I,I+1,I+2],-1),np.stack([I,I+2,I+3],-1)]));nn=up*.8+side*s*-.2;Ln.append(np.repeat(nn/np.linalg.norm(nn,axis=1,keepdims=True),4,0));Lc.append(np.full(m*4,i/nf));Lr.append(np.full(m*4,.75));o+=m*4
    V,F,U,N=tubes(paths,14);return fin(name,V,F,U,N,'PalmBark',np.vstack(Ls),np.vstack(Lf),np.vstack(Ln),np.concatenate(Lc),'LeafPalm',np.concatenate(Lr))
def bamboo(name,seed,nc,h):
    r=np.random.default_rng(seed);paths=[];P_=[];D_=[]
    for i in range(nc):
        az=r.uniform(0,6.28);p=np.array([np.cos(az),np.sin(az),0])*1.1*np.sqrt(r.random());L=h*r.uniform(.7,1.05);n=16;d=np.array([np.cos(az)*.10,np.sin(az)*.10,1.]);Q=[p];be=r.uniform(.010,.030)
        for k in range(n):
            t=k/n;d=d+np.array([np.cos(az),np.sin(az),0])*be*(1+7*t**2)-np.array([0,0,1])*be*3.0*t**2.2;d/=np.linalg.norm(d);p=p+d*L/n;Q.append(p)
            if t>.22:
                for j in range(3):
                    e=np.array([r.normal(),r.normal(),r.uniform(-.1,.5)]);e/=np.linalg.norm(e);l=r.uniform(.4,1.15)*(1-.45*t);m=int(26*l/.6)
                    u=r.random((m,1));P_.append(p+e*l*u-np.array([0,0,1])*(u*l)**2*.35);D_.append(np.tile(e-[0,0,.35],(m,1)))
        paths.append((Q,np.linspace(.045,.008,n+1)))
    V,F,U,N=tubes(paths,7);pos=np.vstack(P_);dd=np.vstack(D_);lv,lf,ln,lc=leaves(pos,dd,.17,.16,r,droop=.45);out=pos-[0,0,h*.55];out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-6;ln=ln*.5+np.repeat(out,4,0)*.5+[0,0,.3];ln/=np.linalg.norm(ln,axis=1,keepdims=True);rad=(np.hypot(lv[:,0],lv[:,1])/3.2).clip(.25,1)
    return fin(name,V,F,U,N,'Culm',lv,lf,ln,lc,'LeafBam',rad)
def grass(name,seed,n,hh,rad,m='Grass'):
    r=np.random.default_rng(seed);V=[];F=[];N=[];C=[];o=0
    for i in range(n):
        rr=rad*np.sqrt(r.random());a=r.random()*6.28;p=np.array([rr*np.cos(a),rr*np.sin(a),-.02]);az=r.random()*6.28;d=np.array([np.cos(az),np.sin(az),0]);w=np.array([-d[1],d[0],0]);h=hh*r.uniform(.45,1.15);be=r.uniform(.15,.85);wd=r.uniform(.0022,.0048);c=r.random()
        for k,t in enumerate((0,.4,.75)): q=p+[0,0,h*t*(1-.35*be*t)]+d*h*be*t*t;V+=[q-w*wd*(1-t*.6),q+w*wd*(1-t*.6)];C+=[[c,t,0,1]]*2
        V.append(p+[0,0,h*(1-.35*be)]+d*h*be);C.append([c,1,0,1]);F+=[(o,o+1,o+3),(o,o+3,o+2),(o+2,o+3,o+5),(o+2,o+5,o+4),(o+4,o+5,o+6)];nn=np.array([0,0,1.])-d*.35+r.normal(0,.12,3);nn/=np.linalg.norm(nn);N+=[nn]*7;o+=7
    vi=np.array(F).ravel();return emit(name,np.array(V),F,[m],[0]*len(F),np.zeros((len(vi),2)),np.zeros((len(vi),2)),np.array(N)[vi].tolist(),np.array(C)[vi])
def fallen(name,seed,n,rad,m='LeafDry'):
    r=np.random.default_rng(seed);rr=rad*np.sqrt(r.random(n));a=r.random(n)*6.28;pos=np.stack([rr*np.cos(a),rr*np.sin(a),r.uniform(.004,.014,n)],-1);az=r.random(n)*6.28;d=np.stack([np.cos(az),np.sin(az),r.normal(0,.12,n)],-1);w=np.stack([-np.sin(az),np.cos(az),r.normal(0,.15,n)],-1);s=r.uniform(.035,.085,n)[:,None];up=np.array([0,0,1.]);c=r.random(n)
    V=np.stack([pos,pos+d*s*.5-w*s*.27+up*s*r.uniform(.02,.25,(n,1)),pos+d*s+up*s*r.uniform(0,.2,(n,1)),pos+d*s*.5+w*s*.27+up*s*r.uniform(.02,.25,(n,1))],1).reshape(-1,3);I=np.arange(n)*4;F=np.concatenate([np.stack([I,I+1,I+2],-1),np.stack([I,I+2,I+3],-1)]);vi=F.ravel();N=np.tile(up,(len(vi),1));C=np.stack([np.repeat(c,4),np.ones(4*n),np.zeros(4*n),np.ones(4*n)],-1)[vi];return emit(name,V,F.tolist(),[m],[0]*len(F),np.zeros((len(vi),2)),np.zeros((len(vi),2)),N.tolist(),C)
def T(a): 
    clear();export(a())
if __name__=='__main__':
    J={'old':lambda:tree('SM_Tree_Old',11,4.6,.34,4,1.0,.80,(.075,.42),52000,lean=(.05,-.42),flat=1.0,first=.42,wig=.17,kids=(6,5,5,5),leafm='LeafOld'),
     'broad1':lambda:tree('SM_Tree_Broad1',21,7.5,.24,3,.85,.52,(.145,.5),88000,first=.28,kids=(11,7,6)),
     'broad2':lambda:tree('SM_Tree_Broad2',22,9.5,.28,3,.75,.45,(.155,.46),96000,first=.25,kids=(13,7,6),leafm='LeafB'),
     'broad3':lambda:tree('SM_Tree_Broad3',23,6.0,.2,3,.95,.62,(.135,.52),80000,first=.3,kids=(9,7,6),lean=(.2,.1)),
     'small':lambda:tree('SM_Tree_Small',24,2.6,.05,3,.8,.6,(.085,.5),13000,first=.35,kids=(7,5,5),leafm='LeafB'),
     'bush':lambda:tree('SM_Bush',25,1.1,.04,3,1.0,.85,(.085,.5),22000,first=.05,kids=(9,6,5),leafm='LeafB'),
     'bam':lambda:bamboo('SM_Tree_Bamboo',51,46,11.5),'umb':lambda:tree('SM_Tree_Umbrella',61,4.2,.30,4,1.05,.88,(.10,.42),95000,flat=1.0,first=.62,wig=.13,kids=(7,5,5,5),leafm='LeafB'),'coco':lambda:palm('SM_Palm_Coco',34,7.0,.15,24,4.2,False),
     'date':lambda:palm('SM_Palm_Date',31,3.6,.27,52,3.4,True),'royal':lambda:palm('SM_Palm_Royal',32,9.5,.2,18,4.0,False),
     'fall':lambda:fallen('SM_Fallen',61,60,.9),'weed':lambda:grass('SM_Weed',62,46,.24,.10,'Grass'),'tall':lambda:grass('SM_TallGrass',63,110,.55,.34,'GrassTall'),
     'g1':lambda:grass('SM_Grass_A',41,150,.075,.27),'g2':lambda:grass('SM_Grass_B',42,100,.12,.25),'g3':lambda:grass('SM_Grass_Dry',43,80,.10,.26,'GrassDry')}
    for k in(sys.argv[1:] or J): T(J[k])
