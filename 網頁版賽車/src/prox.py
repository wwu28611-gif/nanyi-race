import numpy as np,cv2,json
A=json.load(open('raw/ao.json')); d=np.fromfile('raw/dsm.bin',np.int16).reshape(A['gz'],A['gx'])/100.
m=(d>2.4).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3))); m=cv2.erode(m,np.ones((3,3)))
h=np.where(m>0,np.round(cv2.erode(d.astype(np.float32),np.ones((3,3)))/1.5)*1.5,0); u=(h*10).astype(int); H,W=u.shape; B=[]
for j,i in np.argwhere(u>=15):
    v=u[j,i]
    if v<15: continue
    w=1
    while i+w<W and u[j,i+w]==v: w+=1
    k=1
    while j+k<H and (u[j+k,i:i+w]==v).all(): k+=1
    u[j:j+k,i:i+w]=0
    if w*k>=3: B+= [int(i),int(j),int(w),int(k),v/10]
print('boxes',len(B)//5); json.dump(B,open('prox.json','w'))
