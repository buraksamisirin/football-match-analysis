"""Pikselin normal oynama payı (min kanal, 90. yüzdelik): gurultu.py video bos_saha.png cikti.png"""
import cv2,sys,numpy as np
v=cv2.VideoCapture(sys.argv[1]);n=int(v.get(7));bg=cv2.imread(sys.argv[2]).min(2).astype(np.int16);L=[]
for i in np.linspace(5,n-5,90).astype(int):
    v.set(1,int(i));ok,f=v.read()
    if not ok:continue
    if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
    L.append(np.clip(f.min(2).astype(np.int16)-bg,0,255).astype(np.uint8))
L=np.stack(L);o=np.zeros(bg.shape,np.uint8)
for y in range(0,1080,60):o[y:y+60]=np.percentile(L[:,y:y+60],85,axis=0).astype(np.uint8)
cv2.imwrite(sys.argv[3],cv2.dilate(o,np.ones((3,3),np.uint8)))
print(np.percentile(o,[10,50,90,99]))
