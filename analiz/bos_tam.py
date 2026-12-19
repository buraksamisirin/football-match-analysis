"""Maç boyunca boş saha görüntüsü (ortanca): bos_tam.py video cikti.png [bas son]"""
import cv2,sys,numpy as np
v=cv2.VideoCapture(sys.argv[1]);n=int(v.get(7));a,b=(float(sys.argv[3]),float(sys.argv[4])) if len(sys.argv)>4 else (0,n/30);L=[]
for t in np.linspace(a+3,b-3,70):
    v.set(0,t*1000);ok,f=v.read()
    if ok:L.append(f if f.shape[1]==1920 else cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR))
L=np.stack(L);o=np.zeros_like(L[0])
for y in range(0,1080,90):o[y:y+90]=np.median(L[:,y:y+90],axis=0)
cv2.imwrite(sys.argv[2],o)
