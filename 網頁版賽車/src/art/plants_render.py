"""路邊植物貼圖（bpy）：腎蕨葉、月桃葉、開花灌木叢、蟛蜞菊地被、落葉"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import leaf_render as LR; from leaf_render import *
LR.RES=768; OUT=sys.argv[1]; ONLY=sys.argv[2:]
def fern():
    m=M(5); r=m.r; col=G(.115,.21,.035)          # 直立一片：y -1..1，寬約 ±.45
    m.tube([G(0,-.99,0),G(.01,0,0),G(0,.93,0)],.013,G(.12,.10,.04)); n=30
    for i in range(n):
        t=i/n; y=-.86+1.78*t; w=.43*min(1,(t+.10)*3.2)*(1-t)**.55+.03
        for s in(-1,1): m.blade(G(0,y+(.012 if s>0 else 0),0),G(s,.22+r.uniform(-.08,.08),r.uniform(-.12,.05)),G(r.normal(0,.12),r.normal(0,.12),1),w*r.uniform(.93,1.05),.078,col*r.uniform(.82,1.2)+G(.05,.05,0)*t**2,fold=.25,droop=.3,prof=lambda t:min(1,t*9+.4)*(1-t)**.45*1.0,seg=5)
    return m
def ginger():
    m=M(6); r=m.r; col=G(.085,.175,.032); m.blade(G(0,-.98,0),G(0,1,0),G(0,0,1),1.95,.62,col,fold=.28,droop=.12,seg=16,prof=lambda t:(min(1,t*3.2)**.8*.96+.04)*(1-t**3.2)**.8)
    for i in range(26):
        t=.1+.8*i/26; y=-.98+1.95*t
        for s in(-1,1): m.blade(G(0,y,.05),G(s*.55,.95,.16),G(0,0,1),.42*math.sin(math.pi*min(1,t+.1))+.05,.022,col*r.uniform(.72,1.25),fold=.1,droop=0,seg=2,prof=lambda t:1-t)
    m.tube([G(0,-1,.03),G(0,0,.05),G(0,.95,.02)],.014,col*1.7); return m
def lantana():
    m=cluster(12,.150,.58,G(.082,.150,.032),34,lobes=6,nl=8,droop=.2); r=m.r
    for i in range(17):
        a=i*2.4+r.uniform(-.3,.3); R=.72*math.sqrt((i+.4)/17); p=G(math.cos(a)*R,math.sin(a)*R,.50-.25*R)
        for k in range(17):
            b=k*2.4; q=p+G(math.cos(b),math.sin(b),0)*.013*math.sqrt(k)+G(0,0,.03-.0016*k); c=G(.85,.42,.03) if k<5 else G(.80,.17,.035) if k<11 else G(.72,.07,.06)
            for g in range(4): m.blade(q,rot(G(1,0,0),b+g*1.57)+G(0,0,.2),G(math.cos(b)*.4,math.sin(b)*.4,1),.022,.02,c*r.uniform(.8,1.15),fold=0,droop=.2,seg=2)
    return m
def wedelia():
    m=M(8); r=m.r; col=G(.095,.19,.030)
    for i in range(430):
        a=i*2.39996; R=(.86+.10*math.sin(a*5)+.05*math.sin(a*13))*math.sqrt((i+.3)/430); p=G(math.cos(a)*R,math.sin(a)*R,r.uniform(-.05,.08)+.12*(1-R)); b=r.uniform(0,6.3)
        for k in(0,1): m.blade(p,rot(G(1,0,0),b+k*math.pi)+G(0,0,.18),G(r.normal(0,.3),r.normal(0,.3),1),.125*r.uniform(.7,1.2),.058,col*r.uniform(.72,1.25),droop=.3,prof=lambda t:min(1,t*4+.25)*(1-t)**.6*(1.25 if .35<t<.6 else 1))
    for i in range(26):
        a=i*2.4+1; R=.82*math.sqrt((i+.5)/26); p=G(math.cos(a)*R,math.sin(a)*R,.25)
        for g in range(9): m.blade(p,rot(G(1,0,0),g*.698)+G(0,0,.1),G(0,0,1),.05,.022,G(.85,.55,.02)*r.uniform(.85,1.1),fold=.05,droop=.2,seg=2)
        for g in range(5): m.blade(p+G(0,0,.012),rot(G(1,0,0),g*1.26),G(0,0,1),.013,.016,G(.55,.25,.01),seg=2)
    return m
def litter():
    m=M(9); r=m.r; P=[G(.30,.17,.055),G(.38,.23,.06),G(.24,.115,.045),G(.42,.33,.07),G(.17,.10,.05),G(.20,.24,.05)]
    for i in range(250):
        a=r.uniform(0,6.3); R=.93*r.random()**.62; m.blade(G(math.cos(a)*R,math.sin(a)*R,.002*i/3),rot(G(1,0,0),r.uniform(0,6.3))+G(0,0,r.uniform(-.1,.15)),G(r.normal(0,.3),r.normal(0,.3),1),r.uniform(.085,.15),r.uniform(.04,.062),P[r.choice(6,p=[.26,.22,.2,.12,.14,.06])]*r.uniform(.75,1.2),fold=r.uniform(.1,.6),droop=r.uniform(-.5,.6))
    return m
for k,f in {'fern':fern,'ginger':ginger,'lantana':lantana,'wedelia':wedelia,'litter':litter}.items():
    if ONLY and k not in ONLY: continue
    scene(); m=f(); print(k,len(m.f)); m.obj(); go(k)
