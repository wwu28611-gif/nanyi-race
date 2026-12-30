import numpy as np,scipy.io.wavfile as w,json,subprocess
sr,a=w.read('/tmp/s2.wav'); a=a.astype(float)/32768; m=a.mean(1); on=np.load('/tmp/on.npy'); hop=220/sr
O=lambda s,e:on[int(round(s/hop)):int(round(e/hop))]
peak=lambda s,e:s+np.argmax(O(s,e))*hop
st=peak(1.93,2.10); hit=peak(55.44,55.60)
C=st-.30; T0=st-.018-C; HIT=hit-.012; LE=HIT-.03
# 循環：兩小節（約 2.51 秒），重音對齊＋波形最像
n=int(.06*sr); i=int(LE*sr); ref=m[i-n:i]; y0=O(LE-1.2,LE); r=[]
for d in np.arange(2.42,2.60,1/sr):
    q=int(i-d*sr); y=m[q-n:q]; c=np.dot(ref,y)/np.sqrt((ref@ref)*(y@y)); z=O(LE-d-1.2,LE-d); k=min(len(z),len(y0)); r.append((c+.6*np.corrcoef(z[:k],y0[:k])[0,1],c,d))
s,c,d=max(r); LS=LE-d; q=int(LS*sr); i=q+int(round(d*sr)); LE=i/sr; LS=q/sr; print('start',st,'hit',hit,'loop',LS,LE,d,'corr',c,'score',s)
f=np.linspace(0,1,n)[:,None]; g=max(0,c); den=np.sqrt(np.cos(f*np.pi/2)**2+np.sin(f*np.pi/2)**2+2*g*np.cos(f*np.pi/2)*np.sin(f*np.pi/2)); raw=a.copy()
a[i-n:i]=(raw[i-n:i]*np.cos(f*np.pi/2)+raw[q-n:q]*np.sin(f*np.pi/2))/den
# 最後一個長音：補一點音量和起音，之後照原本殘響收掉
h=int(HIT*sr); L=len(a)-h; t=np.arange(L)/sr; a[h:]*=(1+.75*np.exp(-t/.10)+.55*(1-np.exp(-t/.25)))[:,None]
E=58.75; b=a[int(C*sr):int(E*sr)].copy(); s0=int(T0*sr); b[:s0]=0; k=int(.012*sr); b[s0:s0+k]*=np.linspace(0,1,k)[:,None]; e=int(1.2*sr); b[-e:]*=np.linspace(1,0,e)[:,None]**1.5
b=np.tanh(b/np.abs(b).max()*1.15); b*=.89/np.abs(b).max(); o=(b*32767).astype(np.int16); w.write('go.wav',sr,o); o.tofile('go.raw')
T={k:round(float(v),5) for k,v in dict(T0=T0,LS=LS-int(C*sr)/sr,LE=LE-int(C*sr)/sr,HIT=HIT-int(C*sr)/sr,END=len(b)/sr).items()}; T['JA']=T['JB']=None; json.dump(T,open('cue_go.json','w')); print(T)
subprocess.run('ffmpeg -v error -y -i go.wav -c:a aac -b:a 160k go.m4a',shell=True)
x=b.mean(1); I,J=int(round(T['LE']*sr)),int(round(T['LS']*sr)); lp=np.r_[x[I-4000:I],x[J:J+4000]]; dd=np.abs(np.diff(lp)); print('接點跳動',dd[3999].round(4),'附近最大',dd.max().round(4),'99%',np.quantile(dd,.99).round(4))
db=lambda s,l=.05:round(20*np.log10(np.sqrt((x[int(s*sr):int((s+l)*sr)]**2).mean())+1e-6),1)
print('循環音量',[db(T['LS']+v,.1) for v in np.arange(0,d-.1,.25)],'擊後',[db(T['HIT']+v) for v in(-.1,-.05,0,.05,.1,.3,.6,1,1.5,2,2.5,3)])
u=np.r_[on[:0],O(LE-1.2,LE)]; v=O(LS,LS+1.2); print('循環前後節拍 (十六分音符) 相位: 前',[round((j*hop-1.2)%.1048,3) for j in np.argsort(u)[-5:]],'後',[round(j*hop%.1048,3) for j in np.argsort(v)[-5:]])
