import json,numpy as np,cv2
s=open('/home/claude/r7/base/data.js').read(); D=json.loads(s[s.index('{'):s.rindex('}')+1]); PX=lambda p:np.array(p)/.69+[1000,1030]
R=[PX(r['p']) for r in D['roads']]
def cut(P,a=None,b=None):
    i=0 if a is None else int(np.argmin(np.hypot(*(P-a).T))); j=len(P)-1 if b is None else int(np.argmin(np.hypot(*(P-b).T))); return P[min(i,j):max(i,j)+1][::1 if j>=i else -1]
seq=[[(940,449),(922,437),(908,427),(897,411),(882,393),(868,376),(850,364)],cut(R[17],[835,358],[742,372]),[(726,372),(714,365),(705,352)],cut(R[0],[699,335],[692,196]),[(694,172),(697,156),(692,142),(678,135),(664,140),(657,153),(660,172)],cut(R[18],[664,190],[683,350]),[(688,364),(695,380),(706,400)],cut(R[0],[716,420],[880,668]),
 [(894,681),(908,688),(925,688),(955,688),(985,680),(1006,668),(1017,653),(1025,636),(1032,620),(1042,605),(1054,592),(1066,581),(1079,570),(1090,558),(1101,545),(1113,531),(1128,516),(1146,506),(1163,506),(1176,514),(1180,528),(1173,543),(1162,557),(1152,570),(1144,584),(1139,600),(1136,620),(1132,640),(1130,660),(1126,680),(1118,698),(1105,716),(1099,735),(1099,750),(1107,764),(1122,778)],
 cut(R[2],[1138,792],[1187,997]),cut(R[3],[1194,1012]),R[4],cut(R[13][::-1],None,[1146,1766]),[(1136,1749),(1129,1730)],cut(R[12][::-1],[1123,1715],[1112,1650]),[(1111,1630),(1115,1608),(1124,1588)],cut(R[12][::-1],[1140,1573]),[(1291,1494)]]
P=[]
for q in seq:
    for p in q:
        p=np.array(p,float)
        if not P or np.hypot(*(p-P[-1]))>1: P.append(p)
P=(np.array(P)-[1000,1030])*.69
def res(P,d=1.):
    L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=int(L[-1]//d); t=np.linspace(0,L[-1],n+1); return np.c_[np.interp(t,L,P[:,0]),np.interp(t,L,P[:,1])]
def gs(A,s):
    m=int(4*np.max(s))+2; a=np.r_[2*A[0]-A[m:0:-1],A,2*A[-1]-A[-2:-m-2:-1]]; k=np.arange(-m,m+1); s=np.broadcast_to(s,(len(A),)); return np.array([(a[i:i+2*m+1]*np.exp(-k**2/2/s[i]**2)[:,None]).sum(0)/np.exp(-k**2/2/s[i]**2).sum() for i in range(len(A))])
A=res(P); px=lambda x,y:(np.array([x,y])-[1000,1030])*.69; near=lambda x,y,a=None:int(np.argmin(np.hypot(*((A if a is None else a)-px(x,y)).T)))
sg=np.full(len(A),6.); h0,h1=near(925,688),near(1110,768); sg[h0:h1]=3.6
for x,y,v in [(1579,1611,14),(1136,1749,8),(714,365,5),(900,684,5)]:
    i=near(x,y); j=np.abs(np.arange(len(A))-i); w=np.clip((55-j)/20,0,1); sg=np.maximum(sg,sg*(1-w)+v*w) if v>6 else sg*(1-w)+v*w
B=res(gs(A,gs(sg[:,None],8)[:,0])); 

G=np.fromfile('raw/occ_G.bin',np.uint8).reshape(4400,2600); nc,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(G,np.ones((3,3),np.uint8)),connectivity=8); big=np.zeros(nc,bool)
for i in range(1,nc): big[i]=max(st[i,2],st[i,3])*.3>3.2
H=((big[lab])&(G>0)).astype(np.uint8)
cv2.fillPoly(H,[np.array([[1148, 1191], [1213, 1122], [1233, 1119], [1230, 1127], [1162, 1213], [1152, 1206]],np.int32)],0); cv2.line(H,(1162, 1214),(1235, 1122),1,3)
dt=cv2.distanceTransform(1-H,cv2.DIST_L2,5)*.3
def dat(P):
    q=(P-[-300,-660])/.3; return cv2.remap(dt.astype(np.float32),q[:,0].astype(np.float32)[None],q[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]
def want(P):
    v=np.full(len(P),7.4); k=lambda x,y:int(np.argmin(np.hypot(*(P-px(x,y)).T))); a,b=k(930,688),k(1099,752); v[a:b]=5.4; v[:k(850,364)]=6.2; a,b=k(690,158),k(695,380); v[a:b]=5.2; v[k(1129,1730):]=5.6; return v
B0=B; T=np.gradient(B0,axis=0); N=np.c_[-T[:,1],T[:,0]]/np.hypot(*T.T)[:,None]; d=np.zeros(len(B0)); v=want(B0)
for it in range(500):
    P1=B0+N*d[:,None]; g=dat(P1+N*.9)-dat(P1-N*.9); need=np.clip(v-dat(P1),0,3); d+=np.sign(g)*np.minimum(need,.6)*.5*np.clip(np.abs(g)/.4,0,1); d=gs(d[:,None],3.)[:,0]*.7+d*.3; d*=.998
B=res(gs(B0+N*d[:,None],2.5))
n=len(B); S=np.arange(n)
W=np.full(n,6.2); at=lambda x,y:near(x,y,B)
def rng(a,b,v,f=12):
    global W; i,j=sorted((a,b)); k=np.clip((S-i+f)/f,0,1)*np.clip((j+f-S)/f,0,1); W=W*(1-k)+v*k
i17=at(742,372); rng(0,at(850,364),5.0); rng(at(835,358),i17,5.); rng(at(714,365),at(690,158),4.8); rng(at(682,146),at(695,380),4.3); rng(at(925,688),at(1099,750),4.0); rng(at(1129,1730),n,4.4); c0=dat(B); W=np.minimum(W,np.maximum(3.2,c0-.75)); W=np.minimum(W,gs(W[:,None],5)[:,0]); W=np.array([W[max(0,i-3):i+4].min() for i in range(n)])
# 離牆距離
ix=((B-[-300,-660])/.3).astype(int); c=dt[ix[:,1],ix[:,0]]
T=np.gradient(B,axis=0); hd=np.unwrap(np.arctan2(T[:,0],T[:,1])); K=np.gradient(gs(hd[:,None],2)[:,0]); print('len',n,'minR',1/np.abs(K).max())
def loc(i): return (B[i]/.69+[1000,1030]).round().astype(int).tolist()
bad=c<W+.8; i=0
while i<n:
    if bad[i]:
        j=i
        while j<n and bad[j]: j+=1
        m=i+int(np.argmin((c-W)[i:j])); print('tight',i,j,loc(m),'clear',round(c[m],1),'w',round(W[m],1)); i=j
    i+=1
for i in range(40,n-40):
    if abs(K[i])==np.abs(K[i-25:i+25]).max() and abs(K[i])>.045: print('turn',i,loc(i),'R',round(1/K[i],1))
# 自己和自己太近
for i in range(0,n,3):
    d=np.hypot(*(B-B[i]).T); d[max(0,i-60):i+60]=99; j=d.argmin()
    if d[j]<W[i]+W[j]+1.5: print('self',i,j,round(d[j],1))
json.dump(B.round(2).tolist(),open('track.json','w')); json.dump(W.round(2).tolist(),open('width.json','w')); json.dump(np.minimum(c,20).round(1).tolist(),open('clear.json','w'))
I=cv2.imread('occ.png'); 
for o,cl in((1,(0,170,0)),(-1,(0,170,0)),(0,(255,140,0))):
    N=np.c_[-T[:,1],T[:,0]]/np.hypot(*T.T)[:,None]; q=((B+N*(W*o)[:,None]-[-300,-660])/.3).astype(np.int32); cv2.polylines(I,[q],False,cl,4)
f=lambda x,y:(int(((x-1000)*.69+300)/.3),int(((y-1030)*.69+660)/.3)); C=[]
for a,b,cc,d in((640,130,970,470),(890,480,1220,790),(1080,1480,1330,1880)): x0,y0=f(a,b); x1,y1=f(cc,d); C.append(cv2.resize(I[y0:y1,x0:x1],(int(900*(x1-x0)/(y1-y0)),900)))
cv2.imwrite('occ4.jpg',np.hstack(C))
