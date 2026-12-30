import numpy as np,wave,os,base64,json,sys
from scipy.signal import butter,sosfiltfilt
U='/mnt/user-data/uploads/'; S=44100
A={'wood':'6bc65296-5691','lake':'ab5540b1-5692','rain':'01fa54fa-5693','night':'dfead817-5694','dusk':'b4447f8f-5695','day':'973beb29-5696'}
js={}; raw=sys.argv[1] if len(sys.argv)>1 else None
for k,f in A.items():
    os.system(f'ffmpeg -y -v error -i {U}{f}.mp4 -vn -ac 1 -ar {S} -c:a pcm_f32le -f f32le /tmp/x.f32'); a=np.fromfile('/tmp/x.f32',np.float32).astype(float)
    n=2205; e=np.sqrt(np.add.reduceat(a**2,np.arange(0,len(a),n))/n); g=np.where(e>10**(-66/20))[0]; a=a[(g[0]+8)*n:(g[-1]-7)*n]   # 去掉前後空白和淡入淡出
    r0=20*np.log10(a.std()+1e-9); a=sosfiltfilt(butter(3,170,'highpass',fs=S,output='sos'),a)
    if k in('wood','rain'): from scipy.signal import sosfilt; a=sosfilt(butter(1,6500,'lowpass',fs=S,output='sos'),a)   # 去掉一點沙沙的底噪
    b=np.sqrt(np.convolve(a**2,np.ones(S*2)/S/2,'same')); a=a/np.maximum(b,np.median(b)*.5)**.45   # 忽大忽小拉平一些
    x=int(1.6*S); t=np.linspace(0,np.pi/2,x); L=len(a)-x; o=a[:L].copy(); o[:x]=a[:x]*np.sin(t)+a[L:]*np.cos(t)   # 頭尾交疊成無縫循環
    o=o/o.std()*.1; o=np.tanh(o*1.4)/1.4; P=int(.1*S); w=np.concatenate([o[-P:],o,o[:P]])
    wv=wave.open('/tmp/y.wav','wb'); wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(S); wv.writeframes((np.clip(w,-1,1)*32767).astype('<i2').tobytes()); wv.close()
    os.system('ffmpeg -y -v error -i /tmp/y.wav -c:a aac -b:a 56k -cutoff 14000 /tmp/y.m4a'); d=open('/tmp/y.m4a','rb').read(); js[k]=[round(L/S,6),base64.b64encode(d).decode()]
    sm=np.sqrt(np.convolve(np.concatenate([o,o])**2,np.ones(2205)/2205,'same')); j=np.abs(np.diff(o,append=o[0]))
    print(k,'循環 %.1fs 原 %.0f dB 接縫跳動 %.4f（平均 %.4f）接縫音量差 %.1f dB'%(L/S,r0,j[-1],j.mean(),20*np.log10(sm[L-2000]/sm[L+2000])),len(d)//1024,'KB')
    if raw: os.makedirs(raw,exist_ok=True); (np.clip(o,-1,1)*32767).astype('<i2').tofile(f'{raw}/{k}.raw')
open('/home/claude/race/site/amb.js','w').write('window.AMBB='+json.dumps(js)+';')
