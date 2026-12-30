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
G.pop('cone'); O={k:small(rd(U+f+'.wav'),h) for k,(f,h) in G.items()}
cut=lambda c,a,b,o:norm(fade(hp(c[int(a*S):int(b*S)],45),.001,o),1)
def kick(n,f0,f1,d):   # 低頻重擊
    t=np.arange(n)/S; f=f1+(f0-f1)*np.exp(-t*28); return np.sin(2*np.pi*np.cumsum(f)/S)*np.exp(-t/d)
def punch(a,drive,k,f0=150,f1=52,d=.09):   # 前端加重、壓厚、補低頻
    n=len(a); t=np.arange(n)/S; env=1+1.1*np.exp(-t/.018); x=np.tanh(a*env*drive)*.8+kick(n,f0,f1,d)*k; return norm(fade(np.tanh(x*1.25),.0008,.05),.97)
c=rd(U+'98a144ed-5657.mp4')
for k,v in {'wood0':(3.352,3.79,.12),'wood1':(3.628,3.99,.12),'wood2':(2.925,3.45,.2),'wood3':(1.995,2.50,.22)}.items(): O[k]=punch(cut(c,*v),4.2,.75)
v=rd(U+'9dbdc290-5658.mp4'); O['crashH']=punch(cut(v,.996,2.35,.6),2.6,.7,130,42,.14); O['crashM']=punch(cut(v,.996,1.42,.2),2.2,.5,130,48,.09)
p=rd(U+'19906c54-5690.mp4'); br=lambda a,k:norm(a+hp(a,420)*k,1); O['pla']=punch(br(cut(p,1.148,1.56,.14),4.5),3.0,.28,170,62,.05)
for k,v in {'plb0':(2.128,2.40,.08),'plb1':(2.418,2.565,.04)}.items(): O[k]=norm(fade(np.tanh(br(cut(p,*v),3.5)*2.2),.0008,.04),.95)
js={}; raw=sys.argv[1] if len(sys.argv)>1 else None
for k,a in O.items():
    b=resample_poly(a,1,2) if k[:3] not in('woo','cra','pla','plb') else resample_poly(a,320,441); r=22050 if k[:3] not in('woo','cra','pla','plb') else 32000
    f=io.BytesIO(); w=wave.open(f,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(r); w.writeframes((np.clip(b,-1,1)*32767).astype('<i2').tobytes()); w.close(); js[k]=base64.b64encode(f.getvalue()).decode()
    F=np.abs(np.fft.rfft(a))**2; q=np.fft.rfftfreq(len(a),1/S); print(k,round(len(a)/S,2),'s 300Hz以上能量 %d%%'%(100*F[q>300].sum()/F.sum()),len(js[k])//1024,'KB')
    if raw: os.makedirs(raw,exist_ok=True); (np.clip(resample_poly(a,160,147),-1,1)*32767).astype('<i2').tofile(f'{raw}/{k}.raw')
import json; open('/home/claude/race/site/sfx.js','w').write('window.SFXB='+json.dumps(js)+';')
