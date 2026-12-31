# 產生不含配樂的公開版：python3 pub.py 目的資料夾
import re,sys,shutil,os
d=sys.argv[1]; shutil.rmtree(d,ignore_errors=True); shutil.copytree(os.path.dirname(os.path.abspath(__file__))+'/site',d,ignore=shutil.ignore_patterns('music_go*','music_yao*'))
p=d+'/race.js'; s=open(p).read(); s,n=re.subn(r'const CUE = \{.*?\}\}, Q','const CUE = {}, Q',s,count=1); assert n==1; open(p,'w').write(s)
p=d+'/index.html'; s=open(p).read(); q=s.replace('；配樂：去程韋瓦第《夏》第三樂章，回程《瑤族舞曲》',''); assert q!=s; q=q.replace('<title>','<meta name="description" content="南藝大校園賽車，點開就能玩">\n<title>',1); open(p,'w').write(q); open(d+'/.nojekyll','w').close()
import hashlib as _h
p=d+'/race.js'; s=open(p).read(); assert s.count("'amb.js'")==1; open(p,'w').write(s.replace("'amb.js'","'amb.js?v=%s'"%_h.md5(open(d+'/amb.js','rb').read()).hexdigest()[:8]))
p=d+'/race.js'; s=open(p).read(); assert s.count("'music_oiia.js'")==1; open(p,'w').write(s.replace("'music_oiia.js'","'music_oiia.js?v=%s'"%_h.md5(open(d+'/music_oiia.js','rb').read()).hexdigest()[:8]))
# 檔案內容一變網址就變，瀏覽器不會用到舊檔
import man
man.put(d,True); assert '"race.js":[' in open(d+'/index.html').read()
