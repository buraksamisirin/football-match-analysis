"""Ortak kamera/saha geometrisi. Dünya: x = kamera 2'nin yakın kalesinden uzaklık, y = uzak yan çizgiden (birim: metre)."""
import numpy as np,cv2,json
class Kamera:
    def __init__(s,p,don=False): # p: log f,k1,k2,rv(3),t(3); don: sahanın karşı köşesindeki kamera
        s.f=np.exp(p[0]);s.k1,s.k2=p[1:3];s.R,_=cv2.Rodrigues(np.array(p[3:6],float));s.t=np.array(p[6:9],float);s.c=-s.R.T@s.t;s.don=don
    def proj(s,X):
        c=(s.R@np.asarray(X,float).T).T+s.t;r=np.hypot(c[:,0],c[:,1])+1e-9;th=np.arctan2(r,c[:,2]);td=th*(1+s.k1*th**2+s.k2*th**4)
        return np.c_[960+s.f*td*c[:,0]/r,540+s.f*td*c[:,1]/r]
    def yer(s,uv):
        uv=np.atleast_2d(uv).astype(float);d=(uv-[960,540])/s.f;td=np.hypot(d[:,0],d[:,1])+1e-9;th=td.copy()
        for _ in range(25): th=td/(1+s.k1*th**2+s.k2*th**4)
        v=np.c_[np.sin(th)*d[:,0]/td,np.sin(th)*d[:,1]/td,np.cos(th)]@s.R
        z=np.where(v[:,2]>1e-4,v[:,2],np.nan);return s.c[:2]-(s.c[2]/z)[:,None]*v[:,:2]
def yukle(yol=None):
    from ortam import KAL;yol=yol or KAL
    j=json.load(open(yol));S=j['olcek'];L,W=2*j['H']*S,S;K={}
    for n in ('1','2'):
        k=Kamera(j['kam'+n]);don=n=='1'
        K[int(n)]=(lambda uv,k=k,don=don:(lambda g:np.array([L,W])-g if don else g)(k.yer(uv)*S),
                   lambda X,k=k,don=don:k.proj(np.c_[(np.array([L,W])-np.atleast_2d(X)[:,:2] if don else np.atleast_2d(X)[:,:2])/S,np.zeros(len(np.atleast_2d(X)))]))
    return K,L,W,j['bd']*S,j['bw']*S
