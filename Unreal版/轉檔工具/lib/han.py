"""漢寶德紀念館（第二版）：尺寸由影片畫面反算；a 往內、b 往右、z 高"""
from mesh import *
import subprocess
from mathutils import Matrix
G=2.7; H=17.7; F=-7.5; A=-6.55
Lw=lambda a:-8.3+(a+6.9)*.18      # 左矮牆往外斜
RW_=12.0                           # 右矮牆
SF=lambda a:G+7.4-(a+7.15)/10.7*1.0 # 紅色斜天花板高度
RL=lambda a:-.05-(a+7.15)/10.7*3.55; RR=lambda a:4.72+(a+7.15)/10.7*2.43
def cutp(p,o,P,z0,z1):
    t=Part('x').prism([(*q,z0) for q in P],[(*q,z1) for q in P],o.data.materials[0].name,0); mo=o.modifiers.new('c','BOOLEAN'); mo.object=t; mo.operation='DIFFERENCE'; mo.solver='EXACT'; o.modifiers.move(len(o.modifiers)-1,0)
def poly(p,P,z0,z1,m,bv=.006): return p.prism([(*q,z0) for q in P],[(*q,z1) for q in P],m,bv)
def rail(p,P,zs=(.2,.38,.56,.74,.92),h=1.08,posts=1.3,m='RailGrey'):
    """沿折線 P（扶手底點）做扁鐵立柱＋橫桿"""
    for a,b in zip(P[:-1],P[1:]):
        a,b=np.array(a,float),np.array(b,float);L=np.linalg.norm(b-a);n=max(1,int(round(L/posts)))
        for i in range(n+1): q=a+(b-a)*i/n; p.box(q[0]-.025,q[0]+.025,q[1]-.025,q[1]+.025,q[2]-.02,q[2]+h,m,.004)
        for z in zs: p.tube(a+[0,0,z],b+[0,0,z],.008,m,6)
        p.tube(a+[0,0,h],b+[0,0,h],.024,m,8)
def tower():
    p=Part('SM_Han_Tower'); T=.35
    o=p.box(-7.5,7.5,-7.5,7.5,G,H,'Conc',.012,top=H)
    p.cut(o,-7.15,7.15,-7.15,7.15,G+.25,H-.55); p.cut(o,-7.15,7.15,-7.15,7.15,H-.4,H+1)
    p.cut(o,-8,-6.9,-1.6,4.72,G+7.5,G+13.7)
    p.cut(o,2.58,3.42,-7.8,-6.9,G+3.0,G+5.3); p.cut(o,-4.5,-3.65,-7.8,-6.9,G+5.95,G+8.15)
    p.cut(o,1.15,2.75,6.9,7.8,G+.25,G+2.95); p.cut(o,1.4,2.45,6.9,7.8,G+11.3,G+13.5)
    for z0,z1 in((13.05,13.38),(10.8,12.35),(8.1,9.75),(3.95,4.25),(1.5,3.2),(.3,.6)): p.cut(o,6.9,7.8,-2.6,1.0,G+z0,G+z1)
    cutp(p,o,[(-6.9,RL(-6.9)-.02),(3.4,RL(3.4)-.02),(3.4,RL(3.4)-.5),(-6.9,RL(-6.9)-.5)],H-.7,H+.2)   # 天光縫
    # 後段落地的服務盒
    p.box(3.9,7.5,-7.5,7.5,-.3,G+.02,'Conc',.004,top=H)
    f=p.finish(ub=-7.5,ua=-7.5,vz=H)
    d=Part('SM_Han_Window'); b0,bm,b1=-1.6,-.05,4.72; t0,t1=G+7.5,G+13.7; ax,bx=F-1.1,.55
    d.box(F+.14,F+.18,b0+.05,bm-.02,t0+.06,t1-.06,'GlassClear',0)
    for x in(b0,bm-.06): d.box(F+.06,F+.24,x,x+.06,t0,t1,'Frame',.004)
    for z in(t0,t0+3.0,t1-.06): d.box(F+.06,F+.24,b0,bm,z,z+.06,'Frame',.004)
    W=.18; T0,T1=t0+.3,t1+.08; e=np.array([ax,bx]); r=np.array([F,b1]); u=(r-e)/np.linalg.norm(r-e); nn=np.array([-u[1],u[0]]); nn=nn if nn[0]>0 else -nn
    q=lambda P,z:(P[0],P[1],z)
    d.prism([q(e,T0),q(r,t0),q(r,t1-.02),q(e,T1)],[q(e+nn*W,T0),q(r+nn*W+u*.05,t0),q(r+nn*W+u*.05,t1-.02),q(e+nn*W,T1)],'Conc',.010,top=H)
    E_=e+nn*W
    d.prism([(F+.3,bm,t0),(E_[0],E_[1]-.03,T0),(E_[0],E_[1]-.03,T1-.05),(F+.3,bm,t1-.03)],[(F+.3,bm+.05,t0),(E_[0]+.02,E_[1]+.03,T0),(E_[0]+.02,E_[1]+.03,T1-.05),(F+.3,bm+.05,t1-.03)],'RedPaint',.004)
    d.box(F-.03,F+.05,bm-.035,bm-.005,t0,t1-.03,'RailGrey',.003)   # 紅牆上的金屬壓條
    d.prism([(F+.02,bm,t0),(E_[0],E_[1]-.02,T0),(F+.02,b1-.02,t0)],[(F+.02,bm,t0+.05),(E_[0],E_[1]-.02,T0+.05),(F+.02,b1-.02,t0+.05)],'RedPaint',.003)
    d.prism([(F+.02,bm,t1-.05),(E_[0],E_[1],T1-.06),(F+.02,b1-.02,t1-.05)],[(F+.02,bm,t1),(E_[0],E_[1],T1),(F+.02,b1-.02,t1)],'Conc',.003)
    d.prism([(F+.3,b1-.02,t0),(F+.34,b1-.02,t0),(F+.34,b1-.02,t1),(F+.3,b1-.02,t1)],[(F+.3,bm,t0),(F+.34,bm,t0),(F+.34,bm,t1),(F+.3,bm,t1)],'RedPaint',0)
    # 背面窗與百葉
    for z0,z1 in((10.8,12.35),(8.1,9.75),(1.5,3.2)):
        d.box(7.26,7.29,-2.6,1.0,G+z0,G+z1,'GlassClear',0)
        for b in(-2.6,-1.75,.25,.94): d.box(7.22,7.34,b,b+.06,G+z0,G+z1,'Frame',.004)
        for z in(z0,z1-.06): d.box(7.22,7.34,-2.6,1.0,G+z,G+z+.06,'Frame',.004)
        d.box(7.15,7.54,-2.62,1.02,G+z0-.05,G+z0,'RailGrey',.004)
    for z0,z1 in((13.05,13.38),(3.95,4.25),(.3,.6)):
        for z in np.arange(z0+.03,z1,.055): d.prism([(7.3,-2.6,G+z),(7.36,-2.6,G+z+.04),(7.36,1.0,G+z+.04),(7.3,1.0,G+z)],[(7.305,-2.6,G+z),(7.365,-2.6,G+z+.04),(7.365,1.0,G+z+.04),(7.305,1.0,G+z)],'Metal',0)
        d.box(7.2,7.22,-2.6,1.0,G+z0,G+z1,'Frame',0)
    for b in(-5.2,2.6): d.box(7.3,7.9,b-.03,b+.03,H-.02,H+.05,'Frame',.004); d.box(7.82,8.0,b-.07,b+.07,H-.1,H+.06,'Frame',.01)
    # 左側懸空樓梯、兩扇門
    def door(a0,a1,z0,z1,s,opn=0):
        y=s*7.3
        for a in(a0,a1-.05): d.box(a,a+.05,y-.06,y+.06,z0,z1,'Frame',.004)
        d.box(a0,a1,y-.06,y+.06,z1-.05,z1,'Frame',.004)
        if not opn: d.box(a0+.05,a1-.05,y-.012,y+.012,z0+.02,z1-.05,'GlassClear',0); d.box(a0+.05,a1-.05,y-.03,y+.03,z0+.02,z0+.12,'Frame',.004)
    door(2.58,3.42,G+3.0,G+5.3,-1); door(-4.5,-3.65,G+5.95,G+8.15,-1); door(1.4,2.45,G+11.3,G+13.5,1); door(1.15,2.75,G+.25,G+2.95,1,1)
    B0=-8.55
    d.prism([(1.4,-7.5,G+2.84),(3.7,-7.5,G+2.84),(3.7,B0,G+2.9),(1.4,B0,G+2.9)],[(1.4,-7.5,G+3),(3.7,-7.5,G+3),(3.7,B0,G+3),(1.4,B0,G+3)],'Conc',.006)
    d.prism([(-5.1,-7.5,G+5.79),(-3.4,-7.5,G+5.79),(-3.4,B0,G+5.85),(-5.1,B0,G+5.85)],[(-5.1,-7.5,G+5.95),(-3.4,-7.5,G+5.95),(-3.4,B0,G+5.95),(-5.1,B0,G+5.95)],'Conc',.006)
    n=17; ru=4.8/n
    for i in range(n): a=1.4-i*ru; z=G+3+2.95*(i+1)/(n+1); d.box(a-ru-.03,a,B0,-7.5,z-.09,z,'Conc',.005)
    rail(d,[(3.65,-7.6,G+3),(3.65,B0+.05,G+3),(1.4,B0+.05,G+3),(-3.4,B0+.05,G+5.95),(-5.05,B0+.05,G+5.95),(-5.05,-7.6,G+5.95)])
    # 右側四樓小陽台
    d.prism([(.2,7.5,G+11.02),(3.0,7.5,G+11.02),(3.0,8.6,G+11.1),(.2,8.6,G+11.1)],[(.2,7.5,G+11.2),(3.0,7.5,G+11.2),(3.0,8.6,G+11.2),(.2,8.6,G+11.2)],'Conc',.006); rail(d,[(.25,7.6,G+11.2),(.25,8.55,G+11.2),(2.95,8.55,G+11.2),(2.95,7.6,G+11.2)],posts=1.0)
    d.box(-7.13,7.13,-7.13,RL(0)-2.2,H-.42,H-.4,'Pave',0)
    return [f,d.finish(ub=-7.5,ua=-7.5,vz=H)]
def hall():
    """二樓挑空展場：紅色斜天花板、天光、直梯＋懸空梯"""
    p=Part('SM_Han_Hall'); z2=G+.25
    p.box(-7.15,7.15,-7.15,7.15,z2-.02,z2+.012,'FloorIn',0)
    C0,C1=3.55,3.85                      # 後側剪力牆
    o=p.box(C0,C1,-7.15,7.15,z2,H-.5,'Conc',.004,top=H); p.cut(o,C0-.2,C1+.2,.5,2.9,z2,z2+2.35)
    for b in np.arange(.55,2.85,.76): p.box(C0-.03,C0+.02,b,b+.03,z2+2.42,z2+3.0,'Frame',0)
    for z in np.arange(2.45,3.0,.05): p.box(C0-.02,C0+.01,.55,2.85,z2+z,z2+z+.012,'Frame',0)
    for z in(4.6,7.4,10.2): p.box(C1,7.15,-7.15,7.15,G+z,G+z+.25,'Conc',.004)
    p.box(C1,7.15,3.2,3.4,z2,G+4.6,'Conc',.004); p.box(C1,7.15,-3.4,-3.2,z2,G+4.6,'Conc',.004)
    # 紅盒子：斜底板＋兩側紅牆
    Q=[(-7.15,RL(-7.15)),(C0,RL(C0)),(C0,RR(C0)),(-7.15,RR(-7.15))]
    p.prism([(*q,SF(q[0])) for q in Q],[(*q,SF(q[0])+.28) for q in Q],'RedPaint',.004)
    def side(fn,s,gap=None):
        segs=[(-7.15,C0)] if gap is None else [(-7.15,gap[0]),(gap[1],C0)]
        for x0,x1 in segs: p.prism([(x0,fn(x0),SF(x0)),(x1,fn(x1),SF(x1)),(x1,fn(x1)-s*.14,SF(x1)),(x0,fn(x0)-s*.14,SF(x0))],[(x0,fn(x0),H-.52),(x1,fn(x1),H-.52),(x1,fn(x1)-s*.14,H-.52),(x0,fn(x0)-s*.14,H-.52)],'RedPaint',0)
        if gap: x0,x1=gap; zt=SF(x0)+.28+2.3; p.prism([(x0,fn(x0),zt),(x1,fn(x1),zt),(x1,fn(x1)-s*.14,zt),(x0,fn(x0)-s*.14,zt)],[(x0,fn(x0),H-.52),(x1,fn(x1),H-.52),(x1,fn(x1)-s*.14,H-.52),(x0,fn(x0)-s*.14,H-.52)],'RedPaint',0)
    side(RL,-1,(-5.05,-3.95)); side(RR,1)
    for a,b in((-5.5,1.2),(-5.2,3.6),(-2.6,.8),(-2.4,4.2),(.6,-.6),(.8,2.6),(1.0,5.2)): z=SF(a); p.prism([(a+.07*np.cos(t),b+.07*np.sin(t),z-.012) for t in np.arange(12)/12*6.283],[(a+.07*np.cos(t),b+.07*np.sin(t),z+.01) for t in np.arange(12)/12*6.283],'Lamp',0)
    # 直梯：沿剪力牆往左側門
    n=16; w0,w1=1.55,C0-.02; b0=-1.1; ru=4.5/n; h=2.75
    for i in range(n): p.box(w0,w1,b0-(i+1)*ru,b0-i*ru,z2+(h*(i-1)/n if i else 0),z2+h*(i+1)/n,'FloorIn',.004)
    P=[(w0,b0,z2),(w1,b0,z2),(w1,b0-4.5,z2+h-.2),(w0,b0-4.5,z2+h-.2)]
    zl=z2+h; p.box(1.4,w1,-7.15,b0-4.5,zl-.2,zl,'FloorIn',.005)
    rail(p,[(w0+.06,b0,z2+.15),(w0+.06,b0-4.5,zl),(1.46,-5.95,zl)])
    # 懸空梯：沿左牆往前
    m=17; ru2=4.7/m; zt=G+5.95
    for i in range(m): a=1.4-i*ru2; z=zl+(zt-zl)*(i+1)/(m+1); p.box(a-ru2-.03,a,-7.15,-6.1,z-.1,z,'Conc',.004)
    p.box(-5.05,-3.3,-7.15,-5.9,zt-.22,zt,'Conc',.006)
    rail(p,[(1.4,-6.15,zl),(-3.3,-6.15,zt)])
    # 第三段：清水模板梯橫越到紅盒子
    top=SF(-4.5)+.28; m=int(round((top-zt)/.165)); ru3=.3; bb=-5.9
    for i in range(m): z=zt+(top-zt)*(i+1)/m; p.prism([(-5.05,bb+i*ru3,z-.36),(-3.95,bb+i*ru3,z-.36),(-3.95,bb+(i+1)*ru3,z-.2),(-5.05,bb+(i+1)*ru3,z-.2)],[(-5.05,bb+i*ru3,z),(-3.95,bb+i*ru3,z),(-3.95,bb+(i+1)*ru3,z),(-5.05,bb+(i+1)*ru3,z)],'Conc',.004)
    be=bb+m*ru3; p.prism([(-5.05,be,top-.25),(-3.95,be,top-.25),(-3.95,RL(-3.95)+.02,top-.25),(-5.05,RL(-5.05)+.02,top-.25)],[(-5.05,be,top),(-3.95,be,top),(-3.95,RL(-3.95)+.02,top),(-5.05,RL(-5.05)+.02,top)],'Conc',.004)
    for x in(-5.0,-4.0): rail(p,[(x,bb,zt),(x,be,top),(x,RL(x)-.05,top)])
    # 壁燈、展台、展覽看板（內容留白）
    for a,b,da,db in[(-7.12,-5,1,0),(-7.12,-2.5,1,0),(-7.12,2.5,1,0),(-7.12,5.2,1,0),(-3,7.12,0,-1),(-.5,7.12,0,-1),(-1.5,-7.12,0,1),(.8,-7.12,0,1)]:
        z=z2+2.75; p.tube((a,b,z),(a+da*.14,b+db*.14,z),.015,'White',8); p.tube((a+da*.14,b+db*.14,z-.1),(a+da*.14,b+db*.14,z+.05),.045,'White',12); p.tube((a+da*.14,b+db*.14,z-.105),(a+da*.14,b+db*.14,z-.1),.036,'Lamp',12)
    for a,b in((-6,3.4),(-5.2,5.4),(-3.6,6.2),(-2.2,6.2)): p.box(a-.18,a+.18,b-.18,b+.18,z2,z2+.95,'DoorGrey',.004)
    p.box(-4.4,-3.9,-1.2,1.6,z2,z2+.48,'DoorGrey',.006); p.box(C0-.05,C0,3.3,4.7,z2+.5,z2+2.3,'Sign',.004)
    for b in(-6.1,-4.9): p.box(-7.0,-6.95,b,b+1.05,z2+.75,z2+1.35,'Sign',.006); p.box(-6.95,-6.945,b+.02,b+1.03,z2+.77,z2+1.33,'Screen',0)
    return [p.finish(ub=-7.5,ua=-7.5,vz=H)]
def ground():
    p=Part('SM_Han_Ground')
    p.box(A,A+.35,-7.15,-3.62,-.3,G,'Conc'); p.box(A,A+.35,4.72,8.3,-.3,G-.04,'Conc'); p.box(A,A+.35,-3.62,4.72,G-.16,G,'Conc',.004)
    # 左右兩側：落地窗＋頂住量體的厚牆
    for a0,a1 in((-2.35,-1.45),(1.15,2.05)):
        p.box(a0,a1,5.3,8.5,-.6,G-.06,'Conc',.012); p.box((a0+a1)/2-.012,(a0+a1)/2+.012,7.62,8.4,G-.063,G-.056,'Frame',0)
        if a0>0: p.box(a0,a1,-8.35,-5.6,-.6,G-.45,'Conc',.012)
    def glassline(b,a0,a1,n):
        w=(a1-a0)/n
        for i in range(n+1): p.box(a0+i*w-.03,a0+i*w+.03,b-.05,b+.05,.0,G,'Frame2',.004)
        for z in(.0,G-.08): p.box(a0,a1,b-.05,b+.05,z,z+.06,'Frame2',.004)
        for i in range(n): p.box(a0+i*w+.03,a0+(i+1)*w-.03,b-.008,b+.008,.06,G-.08,'GlassClear',0); dots((a0+i*w+.05,a0+(i+1)*w-.05),b+.012*np.sign(b),1)
    def dots(r_,c,ax):
        for x in np.arange(r_[0]+.04,r_[1]-.05,.11):
            for z in(1.32,1.42):
                if ax==1: p.box(x,x+.055,c-.001,c+.001,z,z+.055,'Frost',0)
                else: p.box(c-.001,c+.001,x,x+.055,z,z+.055,'Frost',0)
    for s in(1,-1):
        b=5.6*s
        (glassline(b,A+.35,-2.35,3),glassline(b,-1.45,1.15,2)) if s>0 else glassline(b,A+.35,1.15,5); glassline(b,2.05,3.9,2)
    # 正面：灰色大門（一扇開著）、六片落地玻璃
    p.box(A+.04,A+.10,-3.6,-2.42,.03,G-.2,'DoorGrey',.006); p.box(A-1.12,A+.06,-1.27,-1.21,.03,G-.2,'DoorGrey',.006)
    p.tube((A-1.02,-1.36,.5),(A-1.02,-1.36,2.1),.016,'Steel',10)
    for z in(.65,1.95): p.tube((A-1.02,-1.36,z),(A-1.02,-1.24,z),.01,'Steel',8)
    g0,g1=-1.18,4.7; n=6; w=(g1-g0)/n
    for i in range(n+1): p.box(A+.02,A+.14,g0+i*w-.03,g0+i*w+.03,.0,G-.16,'Frame2',.004)
    for z in(.0,G-.22): p.box(A+.03,A+.13,g0,g1,z,z+.06,'Frame2',.004)
    for i in range(n): p.box(A+.07,A+.085,g0+i*w+.03,g0+(i+1)*w-.03,.06,G-.22,'GlassClear',0); dots((g0+i*w+.05,g0+(i+1)*w-.05),A+.066,0)
    p.box(A+.02,3.95,-5.6,5.6,-.2,.02,'FloorIn',0); p.box(A+.02,A+.4,-7.1,-5.6,-.2,.02,'FloorIn',0)
    # 清水模天花板與大梁、筒燈
    p.box(-3.6,-3.0,-5.6,5.6,G-.42,G+.01,'Conc',.008); p.box(.9,1.5,-5.6,5.6,G-.42,G+.01,'Conc',.008); p.box(-6.2,3.9,.6,1.2,G-.38,G+.01,'Conc',.008)
    for a in(-5.2,-1.8,2.6):
        for b in(-4,-1.4,2.8,4.4): p.tube((a,b,G-.24),(a,b,G),.075,'White',16); p.tube((a,b,G-.245),(a,b,G-.24),.06,'Lamp',16)
    p.box(3.86,3.9,-1.6,-.7,.02,2.1,'DoorGrey',.004); p.box(3.84,3.9,.6,2.2,1.25,2.0,'Frame',.006); p.box(3.835,3.84,.66,2.14,1.31,1.94,'White',0)
    def leg(a,b,c,d,z0,z1,r=.018): p.tube((a,b,z0),(c,d,z1),r,'Wood',8)
    # 長桌與椅子
    ta,tb=-4.7,3.1; p.box(ta-.5,ta+.5,tb-1.25,tb+1.25,.70,.74,'Wood',.006); p.box(ta-.48,ta+.48,tb-1.23,tb+1.23,.74,.748,'GlassDark',0)
    for x in(-.42,.42):
        for y in(-1.12,1.12): p.box(ta+x-.035,ta+x+.035,tb+y-.035,tb+y+.035,.02,.70,'Wood',.006)
    def chair(a,b,s):
        p.box(a-.23,a+.23,b-.24,b+.24,.43,.465,'Wood',.012)
        for x in(-1,1):
            for y in(-1,1): leg(a+x*.22,b+y*.25,a+x*.18,b+y*.2,.02,.44 if x*s<0 else .74)
        K=[(a+s*(.24*np.cos(t)),b+.27*np.sin(t),.74) for t in np.linspace(-1.75,1.75,11)]
        for q,k in zip(K[:-1],K[1:]): p.tube(q,k,.021,'Wood',8)
    for y in(-.8,0,.8): chair(ta-.78,tb+y,-1); chair(ta+.78,tb+y,1)
    def lounge(a,b,yaw):
        c,s=np.cos(yaw),np.sin(yaw); f=lambda x,y,z:(a+x*c-y*s,b+x*s+y*c,z)
        for x0,z0,x1,z1,m,e in((-.3,.34,.25,.40,'Wood',0),(-.32,.36,-.55,.80,'Wood',0),(-.27,.375,.2,.425,'Sign',.02),(-.30,.40,-.50,.76,'Sign',.02)):
            hw=.33-e*3; p.prism([f(x0,-hw,z0),f(x1,-hw,z1),f(x1,hw,z1),f(x0,hw,z0)],[f(x0,-hw,z0+.022),f(x1,-hw,z1+.022),f(x1,hw,z1+.022),f(x0,hw,z0+.022)],m,.006)
        for x,y in((.28,.3),(.28,-.3),(-.4,0)): q,k=f(x,y,.02),f(x*.6,y*.6,.36); p.tube(q,k,.02,'Wood',8)
    lounge(-.2,-3.6,.6); lounge(-.4,-2.0,-.4); lounge(1.6,-3.6,2.4); lounge(1.9,-2.0,3.4)
    for a,b in((.7,-3.0),(.9,-2.1)):
        p.tube((a,b,.44),(a,b,.465),.3,'Wood',24)
        for t in(0,2.1,4.2): leg(a+.24*np.cos(t),b+.24*np.sin(t),a+.18*np.cos(t),b+.18*np.sin(t),.02,.44,.015)
    # 館名：排法照影片（右側四行小字靠右），字型用一般字體
    p2=Part('SM_Han_Name'); fo=bpy.data.fonts.load(subprocess.run(['fc-match','-f','%{file}','serif:lang=zh-tw'],capture_output=True,text=True).stdout)
    for tx_,b0,z0,sz,al in[('漢寶德',-6.35,1.70,.46,'LEFT'),('紀 念 館',-4.42,2.03,.135,'RIGHT'),('HAN PAO-TEH',-4.42,1.90,.082,'RIGHT'),('MEMORIAL',-4.42,1.79,.082,'RIGHT'),('MUSEUM',-4.42,1.68,.082,'RIGHT')]:
        cu=bpy.data.curves.new('t','FONT'); cu.body=tx_; cu.font=fo; cu.size=sz; cu.extrude=.008; cu.resolution_u=3; cu.align_x=al; t=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); wd=max(v.co.x for v in me.vertices)-min(v.co.x for v in me.vertices); k_={'漢':1.32,'紀':.42,'H':.46,'M':.36}[tx_[0]]*(.88 if tx_=='MUSEUM' else 1)/wd; me.transform(Matrix.Diagonal((k_,k_,1,1))); me.transform(Matrix(((0,0,-1,A-.03),(-1,0,0,-b0),(0,1,0,z0),(0,0,0,1)))); me.materials.clear(); me.materials.append(mat('Sign')); bpy.data.objects.remove(t)
        o=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o); o['top']=2.1; p2.obs.append(o)
    p.tube((-7.35,-7.6,0),(-7.35,-7.6,1.3),.02,'DoorGrey'); p.box(-7.40,-7.37,-7.85,-7.35,1.05,1.65,'White',.004)
    return [p.finish(ub=-7.5,ua=-7.5,vz=G),p2.finish()]
PQ=[(-19.0,-.65),(-9.0,1.55),(-9.0,11.35),(-19.0,11.35)]
ZST=lambda a:.52+(a+12.3)/13.2*(G+.25-.52)
def court():
    p=Part('SM_Han_Court'); eps=.006; pl=lambda a:-.65+(a+19)*.22
    J=[(-21,-19.35)]
    for x0,x1 in J:
        poly(p,[(x0+eps,Lw(x0)),(x1-eps,Lw(x1)),(x1-eps,-.98),(x0+eps,-.98)],-1.2,0,'Pave'); 
        for b0,b1 in((-.96,3.3),(3.312,8.5),(8.512,RW_)): p.box(x0+eps,x1-eps,b0,b1,-1.2,0,'Pave',.006)
    for x0,x1 in((-19.35,-14.2),(-14.2,-9.0)): poly(p,[(x0+eps,Lw(x0)),(x1-eps,Lw(x1)),(x1-eps,pl(x1)-.36),(x0+eps,pl(x0)-.36)],-1.2,0,'Pave')
    poly(p,[(-9+eps,Lw(-9)),(-6.6,Lw(-6.6)),(-6.6,-1.15),(-9+eps,-1.15)],-1.2,0,'Pave')
    # 水池：緣石、池底
    def cop(q,k,w): 
        q,k=np.array(q),np.array(k);d=(k-q)/np.linalg.norm(k-q);nn=np.array([-d[1],d[0]])*w; poly(p,[tuple(q),tuple(k),tuple(k-nn),tuple(q-nn)],-1.2,.02,'Conc',.008)
    cop(PQ[1],PQ[0],-.35); cop((-9,1.2),(-9,RW_),.35); cop((-19,-.98),(-19,RW_),-.35)
    p.box(-19,-9,11.35,11.6,-1.2,.02,'Conc',.006); p.box(-19,-9,11.6,11.82,-1.2,-.06,'Sign',0); p.box(-19,-9,11.82,RW_,-1.2,.02,'Conc',.006)
    for a in np.arange(-18.98,-9.05,.05): p.box(a,a+.012,11.6,11.82,-.02,.012,'Metal',0)
    for a in(-9,-19): pass
    poly(p,PQ,-1.2,-.55,'Pebble',0); p.quad([(*q,-.13) for q in PQ],'Water'); p.box(-18.95,-18.6,3.2,3.75,.02,.08,'White',.01)
    # 池中三塊大踏石，再接懸挑梯
    for i,(a0,a1) in enumerate(((-18.3,-16.65),(-16.4,-14.85),(-14.6,-12.75))): p.box(a0,a1,8.5,10.02,-.09+i*.16,.13+i*.16,'Pave',.012); p.box(a0+.3,a1-.3,8.9,9.6,-.6,-.05+i*.16,'Conc',0)
    n=24; r_=13.2/n
    for i in range(n):
        a=-12.3+i*r_; z=ZST(a+r_); p.prism([(a,8.55,z-.13),(a+r_-.03,8.55,z-.13),(a+r_-.03,10.16,z-.2),(a,10.16,z-.2)],[(a,8.55,z),(a+r_-.03,8.55,z),(a+r_-.03,10.16,z),(a,10.16,z)],'Pave',.006)
    zp=G+.25; p.box(.88,3.1,7.5,10.45,zp-.18,zp,'Conc',.008)
    p.prism([(-14.6,10.15,-.6),(3.1,10.15,-.6),(3.1,10.15,zp-.18),(.9,10.15,zp+1.05),(-14.6,10.15,1.28)],[(-14.6,10.45,-.6),(3.1,10.45,-.6),(3.1,10.45,zp-.18),(.9,10.45,zp+1.05),(-14.6,10.45,1.28)],'Conc',.010)
    rail(p,[(-12.2,8.6,ZST(-12.2)+.05),(.85,8.6,zp)],posts=1.45); rail(p,[(.95,10.4,zp),(3.05,10.4,zp),(3.05,7.62,zp)],posts=1.0)
    # 矮牆
    for x0,x1 in((-23.4,-17.6),(-17.58,-12.2),(-12.18,-6.9)): poly(p,[(x0,Lw(x0)-.3),(x1,Lw(x1)-.3),(x1,Lw(x1)),(x0,Lw(x0))],-1.5,.78,'Conc',.010)
    for x0,x1 in((-23.6,-17.6),(-17.58,-11.6),(-11.58,-5.6),(-5.58,3.5)): p.box(x0,x1,RW_,RW_+.32,-1.5,.95,'Conc',.010)
    # 左邊橫牆與門洞
    y=G-.05; p.box(A,A+.35,-14.5,-8.95,-.6,y,'Conc'); p.box(A,A+.35,-8.95,-8.1,2.2,y,'Conc',.004); p.box(A,A+.35,-8.1,-7.15,-.6,y,'Conc',.004); p.box(A,A+.35,-8.95,-8.1,-.6,.0,'Pave',.004)
    # 前緣三階、右邊緩坡、粗面石條
    st=.14; c0=Lw(-22.3)
    for k in range(3): p.box(-21.5-k*.5,-21.0-k*.5,Lw(-21-k*.5),4.6,-1.2,-st*(k+1),'Pave',.012)
    p.prism([(-21,4.6,0),(-24.2,4.6,-.55),(-24.2,RW_,-.55),(-21,RW_,0)],[(-21,4.6,-1.2),(-24.2,4.6,-1.2),(-24.2,RW_,-1.2),(-21,RW_,-1.2)],'Pave',.006)
    p.box(-24.2,-22.52,Lw(-23.4),4.6,-1.2,-.555,'Strip',.006); p.box(-26.0,-24.2,Lw(-24)-.4,RW_+1.4,-1.2,-.56,'Strip',.008); p.box(-26.15,-26.0,Lw(-24)-.6,RW_+1.6,-1.2,-.54,'Conc',.015)
    p.box(-19.4,-18.95,-9.6,-9.15,0,1.12,'DoorGrey',.02); p.box(-19.42,-19.4,-9.55,-9.2,.55,1.05,'White',.002)
    # 館邊：黑石帶與草地底
    for q in((A-1.05,A+.02,-1.1,8.3),(A+.36,3.9,5.66,7.6),(A+.36,3.9,-7.4,-5.66),(-6.15,3.9,-8.5,-7.4)): p.box(*q,-.6,-.03,'Pebble',0)
    p.box(-9+.02,A-1.05,-1.13,8.5,-.6,-.015,'GrassP',0); p.box(A+.36,3.9,7.6,10.15,-.6,-.0,'GrassP',0); p.box(-9,A+.36,8.5,10.15,-.6,-.0,'GrassP',0); p.box(-9,3.9,10.45,RW_,-.6,.0,'GrassP',0)
    # 右後側機房地坑與格柵
    p.box(4.2,7.5,7.5,11.6,-.6,1.45,'Conc',.01)
    for a in np.arange(4.4,7.3,.045): p.box(a,a+.01,7.7,11.4,1.45,1.485,'Metal',0)
    for b in(7.6,8.9,10.2,11.45): p.box(4.3,7.4,b,b+.06,1.44,1.49,'RailGrey',0)
    return [p.finish(ub=-9.3,ua=-21,vz=0)]
def pebble():
    r=np.random.default_rng(5); V=[];Fc=[];N=[];o=0; import mathutils
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1); bv=np.array([v.co for v in bm.verts]); bf=np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    for i in range(95):
        s=r.uniform(.018,.042)*np.array([r.uniform(.9,1.5),r.uniform(.7,1.05),r.uniform(.45,.7)]); R_=np.array(mathutils.Euler((r.normal(0,.3),r.normal(0,.3),r.uniform(0,6.3))).to_matrix()); v=bv*(1+.10*np.sin(bv@r.normal(0,2.2,3))[:,None]); q=(v*s)@R_.T; c=np.array([*r.uniform(-.25,.25,2),r.uniform(.0,.03)]); V.append(q+c); n=(bv/s)@R_.T; N.append(n/np.linalg.norm(n,axis=1,keepdims=True)); Fc.append(bf+o); o+=len(bv)
    V=np.vstack(V);Fc=np.vstack(Fc);N=np.vstack(N);z=np.zeros((Fc.size,2)); return [emit('SM_Pebble',V,Fc.tolist(),['Pebble'],[0]*len(Fc),z,z,N[Fc.ravel()].tolist())]
if __name__=='__main__':
    for k in(sys.argv[1:] or ['tower','hall','ground','court','pebble']):
        clear()
        for o in globals()[k](): export(o)
