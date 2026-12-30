import json,re,numpy as np
s=open('/home/claude/r7/base/data.js').read(); D=json.loads(s[s.index('{'):s.rindex('}')+1]); R=[np.array(r['p']) for r in D['roads']]
W2=lambda L:(np.array(L,float)-[1000,1030])*.69
i7=R[7][::-1]; px7=i7/.69+[1000,1030]; cut=int(np.argmin(np.hypot(*(px7-[601,214]).T)))
r0=R[0]; p0=r0/.69+[1000,1030]; c0=int(np.argmin(np.hypot(*(p0-[694,196]).T)))
seq=[R[3],R[4],R[13][::-1],R[11][::-1],R[8][::-1],i7[:cut+1],W2([[597,190],[596,172],[606,156],[624,148],[650,145],[676,148],[688,158],[692,176]]),r0[c0:],R[16],R[2]]
P=[]
for r in seq:
    for q in r:
        if not P or np.hypot(*(q-P[-1]))>.5: P.append(q)
if np.hypot(*(P[0]-P[-1]))<.5: P.pop()
P=np.array(P)
def res(P,d):
    Q=np.vstack([P,P[:1]]); L=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; n=int(round(L[-1]/d)); t=np.arange(n)*L[-1]/n; return np.c_[np.interp(t,L,Q[:,0]),np.interp(t,L,Q[:,1])],L[-1]
A,L=res(P,1.0); n=len(A)
def g(A,s):
    k=np.fft.fftfreq(len(A)); return np.real(np.fft.ifft(np.fft.fft(A[:,0]+1j*A[:,1])*np.exp(-2*(np.pi*k*s)**2))) , 0
def gs(A,s):
    k=np.fft.fftfreq(len(A)); f=np.exp(-2*(np.pi*k*s)**2); return np.c_[[np.real(np.fft.ifft(np.fft.fft(A[:,i])*f)) for i in range(A.shape[1])]].T
B=gs(A,7); W=np.zeros(len(A)); 
cs=[(1579,1611,18),(1100,1758,12),(601,158,11),(690,156,10),(905,690,7),(1095,764,9)]
for x,y,sg in cs:
    p=(np.array([x,y])-[1000,1030])*.69; i=np.argmin(np.hypot(*(A-p).T)); j=np.abs((np.arange(len(A))-i+len(A)//2)%len(A)-len(A)//2); w=np.clip(((58 if sg>9 else 34)-j)/22,0,1); w=w*w*(3-2*w); B=B*(1-w[:,None])+gs(A,sg)*w[:,None]
B=gs(B,3); B,L2=res(B,1.0)
d=np.array([np.min(np.hypot(*(A-b).T)) for b in B]); 
t=np.roll(B,-1,0)-np.roll(B,1,0); h=np.unwrap(np.arctan2(t[:,0],t[:,1])); k=np.gradient(gs(h[:,None]-np.linspace(h[0],h[-1],len(h))[:,None],2)[:,0])+ (h[-1]-h[0])/len(h)
print(L,L2,'maxdev',d.max(),'minR',1/np.abs(k).max())
c=[]
for i in np.argsort(-np.abs(k)):
    if all(abs(i-j)>40 for j in globals().setdefault('c',[])): c.append(i); print(i,(B[i]/.69+[1000,1030]).round(),'R',round(1/k[i],1),'dev',round(d[i],1))
    if len(c)>12: break
import cv2
def im(i,n):
    c=(B[i]/.69+[1000,1030]); I=cv2.imread('/home/claude/w/sat.png'); x0,y0=(c-60).astype(int); K=I[y0:y0+120,x0:x0+120]; K=cv2.resize(K,None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC)
    for q in [0]:
        N=np.c_[-t[:,1],t[:,0]]/np.hypot(*t.T)[:,None]
        for o,cl in [(-6.2,(0,255,255)),(6.2,(0,255,255)),(0,(0,0,255))]:
            Z=((B+N*o)/.69+[1000,1030]-[x0,y0])*6; cv2.polylines(K,[Z.astype(np.int32)],True,cl,2)
    return K
cv2.imwrite('corn.jpg',np.hstack([im(c[i],i) for i in range(8)] if len(c)>3 else []))
json.dump([[round(float(a),2),round(float(b),2)] for a,b in B],open('track.json','w'))
