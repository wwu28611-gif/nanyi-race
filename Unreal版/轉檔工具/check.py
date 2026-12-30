import sys; sys.path[:0]=['/home/claude/ue/Tools','/home/claude/uer/xw']
from fr import *
import glob,collections
from scipy.spatial import cKDTree
kt=cKDTree(TR); tris=collections.Counter(); slots=set(); bad=[]; neg=[]; bv=[]
from mathutils.bvhtree import BVHTree
roadT=[];grT=[]
for f in sorted(glob.glob(OUTR+'Mesh/*.fbx')):
    n=os.path.basename(f)[:-4]
    if not n.startswith(('SM_C_','SM_CG_','SM_R_','SM_D_')): continue
    clear(); bpy.ops.import_scene.fbx(filepath=f); o=bpy.context.selected_objects[0]; me=o.data; me.calc_loop_triangles(); V=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',V); A=np.array(o.matrix_world); V=V.reshape(-1,3)@A[:3,:3].T+A[:3,3]; P=np.stack([V[:,0],V[:,2],-V[:,1]],1); F=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',F); F=F.reshape(-1,3); tris[n.split('_')[1]+('_'+n.split('_')[2] if n[3] in'RD' else '')]+=len(F); slots|={m.name.split('.')[0] for m in me.materials}
    T=P[F]
    if n.startswith('SM_R_Road'):
        x,y,z=P.T; d,i=kt.query(np.c_[x,z]); s,o_,k=proj(x,z,i); m=(np.abs(o_)<=W[k]); e=np.abs(y-strip(s,np.clip(o_,-10,10)))[m]; bv.append(e.max()); roadT.append((T))
        # 面內取樣
        c=T.mean(1); d,i=kt.query(c[:,[0,2]]); s,o_,k=proj(c[:,0],c[:,2],i); bv.append(np.abs(c[:,1]-strip(s,np.clip(o_,-10,10))).max())
        g=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); neg.append((g[:,1]<0).sum())
    if n.startswith('SM_CG_') and n[6].isdigit(): d,_=kt.query(T.mean(1)[:,[0,2]]); grT.append(T[d<14])
    if n.startswith(('SM_CG_','SM_R_Road')): continue
    L=np.linalg.norm(T-np.roll(T,1,1),axis=2).max(1); d,_=kt.query(T.mean(1)[:,[0,2]]); hit=0;w_=set();ly=[];lo_=[]
    for t,l in zip(T[d<9+L],L[d<9+L]):
        q=min(60,max(1,int(np.ceil(l/.4)))); u,v=np.meshgrid(np.arange(q+1)/q,np.arange(q+1)/q); m=u+v<=1.0001; u,v=u[m][:,None],v[m][:,None]; p=t[0]*(1-u-v)+t[1]*u+t[2]*v; dd,i=kt.query(p[:,[0,2]]); h=TH[i]; o_=-(p[:,0]-TR[i,0])*np.cos(h)+(p[:,2]-TR[i,1])*np.sin(h); yy=p[:,1]-strip(i.astype(float),np.clip(o_,-10,10)); r=(np.abs(o_)<W[i]-.1)&(dd<W[i]+.6)&(yy>.15)&(yy<4.2)
        if r.any(): hit+=1; w_.add(int(i[r][0]//10*10)); ly.append(yy[r].min()); lo_.append((np.abs(o_)-W[i])[r].min())
    if hit: bad.append((n,hit,sorted(w_)[:8],round(min(ly),2),round(min(lo_),2)))
print('路面對 strip 最大誤差 cm',max(bv)*100,'朝下面數',sum(neg)); print('進車道',bad)
G=np.concatenate(grT); t=BVHTree.FromPolygons(G.reshape(-1,3).tolist(),np.arange(len(G)*3).reshape(-1,3).tolist()); mn=[];gap=[]
for T in roadT:
    c=np.r_[T.mean(1),T[:,0]]
    for p in c[::5]:
        h=t.ray_cast(p+[0,2,0],(0,-1,0)); 
        if h[0]: mn.append(p[1]-h[0].y)
mn=np.array(mn); print('路面高於地面 cm: min %.1f 1%% %.1f 中位 %.1f 樣本 %d 穿出 %d'%(mn.min()*100,np.percentile(mn,1)*100,np.median(mn)*100,len(mn),(mn<.003).sum()))
print(dict(tris),sum(tris.values())); S=sorted(slots); print(len(S)); json.dump(S,open(OUTR+'slots.json','w'))
tx={os.path.basename(f)[:-4] for f in glob.glob(OUTR+'Tex/*.png')}; print('缺貼圖',[s for s in S if s.startswith(('Sign','Flag')) and 'T_S_'+s.split('_',1)[1]+'_BC' not in tx or s.startswith('T_') and 'T_W_'+s[2:]+'_BC' not in tx])
