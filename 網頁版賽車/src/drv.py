import json,sys
# 開到指定里程後擺出狀態再拍
def shot(name,s,v,be,extra=''):
    return [name,f"""(()=>{{const r=__r;if(r.phase!=='race'){{r.startRace('race');r.phase='race'}}const e=r.ents[0],p=r.at({s},r.RL[{s}]*.7);r.ents.forEach((q,i)=>{{const S={s}+(i?[0,9,17,-7][i]:0),z=r.at(S,i?[0,-2,2.4,1.5][i]:r.RL[{s}]*.6);q.put(S,0);q.x=z[0];q.z=z[1];q.vx=Math.sin(z[2])*{v};q.vz=Math.cos(z[2])*{v};q.h=z[2];q.s=S;q.prog=S-160+1520}});e.h-=({be});e.be=-({be});e.dr={be}?Math.sign({be}):0;e.drT=1;e.st=.4;e.n=1.4;e.lap=2;{extra};r.camIn();for(let i=0;i<5;i++){{const h=e.h,b=e.be;for(const q of r.ents){{q.x+=q.vx/60;q.z+=q.vz/60;q.y=r.hAt(q.x,q.z);q.seg=r.near(q.x,q.z).i}}__fr(1/60)}}r.hud(1);return r.renderer.info.render.calls+' '+r.renderer.info.render.triangles}})()"""]
S=[['-p',"(()=>{window.__fr=dt=>{__r.phase='race';__r.run=false;__r.frame(dt)}})()"],
 shot('a',215,42,0),shot('b',486,24,.6),shot('c',620,38,0,"e.nt=2;__r.miniB"),shot('d',1447,24,.65),shot('e',1240,40,0),shot('f',30,34,0)]
json.dump(S,open('v3.json','w'))
