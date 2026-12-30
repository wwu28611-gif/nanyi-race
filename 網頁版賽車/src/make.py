# 音檔 → site/sfx.js、Unreal 用的 raw
import numpy as np,wave,os,base64,io,sys
from scipy.signal import butter,sosfilt,resample_poly
U='/mnt/user-data/uploads/'; S=44100
def rd(f):
    os.system(f'ffmpeg -y -v error -i "{f}" -ac 1 -ar {S} /tmp/x.wav'); w=wave.open('/tmp/x.wav'); return np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
def fade(a,i=.002,o=.04):
    a=a.copy(); n=int(i*S); m=min(int(o*S),len(a)-n); a[:n]*=np.linspace(0,1,n); a[-m:]*=np.linspace(1,0,m)**1.5; return a
norm=lambda a,p=.89:a/np.abs(a).max()*p
hp=lambda a,f:sosfilt(butter(2,f,'highpass',fs=S,output='sos'),a)
def small(a,k):   # 小喇叭放不出低音：用飽和補泛音，原聲留著
    a=norm(a,1); h=hp(np.tanh(a*5)+.35*np.abs(np.tanh(a*4)),260); return norm(fade(a+h*k,.0005,.03))
G={'wallL':('bf4dfec5-08_hit_wall_light',1.7),'wallM':('5a6da082-08_hit_wall_mid',1.6),'wallH':('8d349646-08_hit_wall_heavy',1.5),'car':('b5d5bdd1-09_hit_car',1.7),'cone':('e07c3a43-10a_hit_cone_light',2.2),'obs':('99ba6720-10b_hit_obstacle_heavy',1.7),'land':('9e9b77c9-11_land_after_jump',1.5)}
O={k:small(rd(U+f+'.wav'),h) for k,(f,h) in G.items()}
c=rd(U+'98a144ed-5657.mp4'); cut=lambda a,b,o:norm(fade(hp(c[int(a*S):int(b*S)],60),.002,o))
for k,v in {'wood0':(3.352,3.62,.10),'wood1':(3.628,3.80,.07),'wood2':(3.795,3.99,.09),'wood3':(2.925,3.335,.18)}.items(): O[k]=cut(*v)
js={}; raw=sys.argv[1] if len(sys.argv)>1 else None
for k,a in O.items():
    b=resample_poly(a,1,2) if k[:4]!='wood' else resample_poly(a,320,441); r=22050 if k[:4]!='wood' else 32000
    f=io.BytesIO(); w=wave.open(f,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(r); w.writeframes((np.clip(b,-1,1)*32767).astype('<i2').tobytes()); w.close(); js[k]=base64.b64encode(f.getvalue()).decode()
    F=np.abs(np.fft.rfft(a))**2; q=np.fft.rfftfreq(len(a),1/S); print(k,round(len(a)/S,2),'s 300Hz以上能量 %d%%'%(100*F[q>300].sum()/F.sum()),len(js[k])//1024,'KB')
    if raw: os.makedirs(raw,exist_ok=True); (np.clip(resample_poly(a,160,147),-1,1)*32767).astype('<i2').tofile(f'{raw}/{k}.raw')
import json; open('/home/claude/race/site/sfx.js','w').write('window.SFXB='+json.dumps(js)+';')
