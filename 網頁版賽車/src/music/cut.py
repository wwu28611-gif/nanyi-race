import numpy as np,scipy.io.wavfile as w,json,subprocess
from scipy.signal import correlate
sr,a=w.read('/tmp/s.wav'); a=a.astype(float)/32768; C=6.4; m=a.mean(1)
env=np.log1p(np.abs(np.convolve(m**2,np.ones(220)/220,'same'))*1e4); env=np.maximum(0,np.diff(env,prepend=0))
def seg(s,e): return env[int(s*sr):int(e*sr)]
# 跳接點：讓兩段的重音對齊
best=max(((np.dot(seg(13.8,17.8),seg(13.8+l,17.8+l)[:len(seg(13.8,17.8))]),l) for l in np.arange(12.10,12.30,.001)),key=lambda q:q[0]); lag=best[1]
on=int(15.368*sr); z=seg(15.2,15.55); ja=15.2+np.argmax(np.convolve(z,np.ones(200),'same'))/sr-.012
# 長音循環：找波形最像的接點
LE=64.10; n=int(.15*sr); ref=a[int(LE*sr)-n:int(LE*sr)].mean(1); r=[]
for d in np.arange(1.2,2.6,1/sr*4):
    q=int((LE-d)*sr); y=a[q-n:q].mean(1); r.append((np.dot(ref,y)/np.sqrt((ref@ref)*(y@y)),d))
c,d=max(r); LS=LE-d; print('lag',lag,'ja',ja,'loop',LS,LE,'corr',c)
i=int(LE*sr); q=int(LS*sr); f=np.linspace(0,1,n)[:,None]; k=np.sin(f*np.pi/2); a[i-n:i]=a[i-n:i]*np.cos(f*np.pi/2)+a[q-n:q]*k
b=a[int(C*sr):int(65.7*sr)].copy(); b[:int(.26*sr)]=0; h=int(.012*sr); s=int(.26*sr); b[s:s+h]*=np.linspace(0,1,h)[:,None]; e=int(1.1*sr); b[-e:]*=np.linspace(1,0,e)[:,None]**1.5
b*=.89/np.abs(b).max(); o=(b*32767).astype(np.int16); w.write('yao.wav',sr,o); o.tofile('yao.raw')
T=dict(T0=.28,JA=round(ja-C,4),JB=round(ja+lag-C,4),LS=round(LS-C,5),LE=round(LE-C,5),HIT=round(64.135-C,4),END=round(len(b)/sr,3)); json.dump(T,open('cue.json','w')); print(T)
subprocess.run('ffmpeg -v error -y -i yao.wav -c:a aac -b:a 160k yao.m4a',shell=True)
