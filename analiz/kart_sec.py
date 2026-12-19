"""Her oyuncu için yüzü en iyi görünen 5 fotoğraf -> kart_{no}_{1..5}.jpg. Girdi: kart_foto.py adayları ve yuz_bul çıktısı"""
import sys,glob,collections,cv2,numpy as np
sys.path[:0]=['arayuz','analiz'];from takip import Mac;from ortam import MK,KIM,VERI
D=f'{MK}/kart';G=collections.defaultdict(list);M=Mac(KIM);az=[]
for l in open(f'{D}/yuz.txt'):
    a,*b=l.split();q,w,_y,mx,my=map(float,b);im=cv2.imread(f'{D}/{a}')
    if im is None:continue
    h=im.shape[0];yuz=w>.055 and my>.58 and .25<mx<.75 and q>.05;net=0
    if yuz:z=cv2.resize(im,(400,500));fx,fy=int(mx*400),int((1-my)*500);c=cv2.cvtColor(z[max(fy-30,0):fy+110,max(fx-50,0):fx+50],6);net=cv2.Laplacian(c,cv2.CV_64F).var()
    G[int(a[:2])].append(((q*2+min(h,360)/900+min(net,900)/3000+1) if yuz else min(h,360)/900,a,int(a.split('_')[2][:-4])))
for no in M.no:
    L=[]
    for ara in(150,40,0):
        for s in sorted(G[no],reverse=True):
            if len(L)<5 and s not in L and all(abs(s[2]-t[2])>ara for t in L):L.append(s)
    if len(L)<5:az.append(no)
    for j in range(5):
        if L:im=cv2.imread(f'{D}/{L[j%len(L)][1]}');h,w=im.shape[:2];im=im[int(h*.06):int(h*.86),int(w*.1):int(w*.9)]
        else:im=cv2.imread(f'{VERI}/foto_{no}.jpg') ;im=np.full((192,96,3),90,np.uint8) if im is None else im[:120,:96]
        im=cv2.resize(im,(720,900),interpolation=cv2.INTER_LANCZOS4);b=cv2.GaussianBlur(im,(0,0),2.4);im=cv2.addWeighted(im,1.35,b,-.35,0);cv2.imwrite(f'{VERI}/kart_{no}_{j+1}.jpg',im,[1,88])
print('fotoğraf tamam, az adayı olan',az)
