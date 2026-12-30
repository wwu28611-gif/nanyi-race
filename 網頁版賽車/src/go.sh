cd /home/claude/race; timeout ${5:-240} python3 -u /home/claude/r7/shot.py site $1 $2 ${4:-1280 640 high} 2>&1 | sed '/agent-proxy/,$d' | cut -c1-900; python3 - $2 $3 <<'P'
import cv2,numpy as np,sys,glob,os
f=sorted(glob.glob(sys.argv[1]+'/*.jpg')); r=[cv2.imread(x) for x in f]; n=2 if r[0].shape[1]>r[0].shape[0] else 4
while len(r)%n: r.append(r[0]*0)
a=np.vstack([np.hstack(r[i:i+n]) for i in range(0,len(r),n)]); k=min(1,1920/a.shape[1]); cv2.imwrite(sys.argv[2],cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
P
