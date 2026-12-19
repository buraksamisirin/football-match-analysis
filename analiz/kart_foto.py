"""Oyuncu kartı için fotoğraf: kameraya yakın, tek başına ve yüzü dönük anlar. Kullanım: kart_foto.py aday|sec klasör"""
import sys,subprocess,glob,os,numpy as np,cv2
sys.path[:0]=['arayuz','analiz'];from takip import Mac;from ortam import KIM
M=Mac(KIM);BAS_=min(1300,M.N//10);P=len(M.no);D=sys.argv[2];F=M.F
if sys.argv[1]=='aday':
    V={n:cv2.VideoCapture(M.m['video'][str(n)]) for n in(1,2)};is_={1:[],2:[]}
    for i in range(P):
        a=[]
        for n in(1,2):
            x,y=M.X[i].T;u,v=M.izdus(n,x,y,.95);r=M.uzak(n,x,y);ot=np.delete(M.X,i,0);yk=np.nanmin(np.hypot(ot[...,0]-x,ot[...,1]-y),0)
            uu=np.stack([M.izdus(n,*o.T,.95)[0] for o in ot]);cak=np.nanmin(np.abs(uu-u),0)
            sx=np.r_[np.full(8,np.nan),x[16:]-x[:-16],np.full(8,np.nan)];sy=np.r_[np.full(8,np.nan),y[16:]-y[:-16],np.full(8,np.nan)]
            hiz=np.hypot(sx,sy);kx,ky=(M.L,0) if n==1 else (0,M.W);yon=-((x-kx)*sx+(y-ky)*sy)/np.maximum(r*hiz,.05)   # kameraya doğru gidiyorsa yüzü dönüktür
            px=(1300 if n==2 else 1000)/r;q=np.where((r>3.5)&(r<(15 if n==2 else 11))&(yk>1.1)&(cak>px*.55)&(v>140)&(u>130)&(u<1790)&(v<900),px/100+yon*.8-np.clip(hiz-2,0,3)*.2,-9);a+=[(q[k],n,k) for k in np.where((np.nan_to_num(q,nan=-9)>0)&(np.arange(M.N)>BAS_))[0]]
        a.sort(reverse=True);al=[]
        for s,n,k in a:
            if all(abs(k-z[1])>12 for z in al):al.append((n,k))
            if len(al)>=(int(sys.argv[3]) if len(sys.argv)>3 else 260):break
        for n,k in al:is_[n].append((k,i))
    for n in(1,2):
        for k,i in sorted(is_[n]):
            t=M.saat(n,k);c=V[n];c.set(0,(t-.35)*1000);b=None
            while True:
                ok,f=c.read()
                if not ok:break
                z=c.get(0)/1000
                if b is None or abs(z-t)<abs(b[0]-t):b=(z,f)
                if z>t+.05:break
            s=b[1].shape[1]/1920;x,y=M.X[i,k];u,v=M.izdus(n,x,y,1.05);_,ya=M.izdus(n,x,y,0);_,yu=M.izdus(n,x,y,1.8);h=(ya-yu)*1.35;w=h*.8;f=cv2.copyMakeBorder(b[1],400,400,400,400,cv2.BORDER_REPLICATE);a=lambda q:int(round(q*s))+400
            cv2.imwrite(f'{D}/{M.no[i]:02d}_{n}_{k}.png',f[a(v-h*.55):a(v+h*.45),a(u-w/2):a(u+w/2)])
