# 產生不含配樂的公開版：python3 pub.py 目的資料夾
import re,sys,shutil,os
d=sys.argv[1]; shutil.rmtree(d,ignore_errors=True); shutil.copytree('/home/claude/race/site',d,ignore=shutil.ignore_patterns('music*'))
p=d+'/race.js'; s=open(p).read(); s,n=re.subn(r'const CUE = \{.*?\}\}, Q','const CUE = {}, Q',s,count=1); assert n==1; open(p,'w').write(s)
p=d+'/index.html'; s=open(p).read(); q=s.replace('；配樂：去程韋瓦第《夏》第三樂章，回程《瑤族舞曲》',''); assert q!=s; q=q.replace('<title>','<meta name="description" content="南藝大校園賽車，點開就能玩">\n<title>',1); open(p,'w').write(q); open(d+'/.nojekyll','w').close()
