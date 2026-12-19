"""Bütün işaretleri tek gol puanında birleştirir -> tam/gol_puan.json
Doğrular: yakın görüntüden tek tek bakılan anlar + kullanıcının kendi kararları."""
import json,numpy as np,sys
sys.path.insert(0,'analiz');from ortam import MK,SON;import gol_puan as P
from gol_puan import KL,ic_,ad,ax,ay,az,X,NO,K5,H5,W,L,F,N,sn
HR={'sol':np.load(f'{MK}/file_hareket2.npy'),'sag':np.load(f'{MK}/file_hareket1.npy')};GU={}
for a,esik in(('sol',20),('sag',24)):
    q=HR[a];q=q[(q[:,5]>=esik)&(q[:,3]<900)&(q[:,4]<3000)];q=q[np.argsort(q[:,0],kind='stable')]
    if a=='sag':   # sürekli aynı yerde kıpırdayan şeyler (yedek toplar, oturan kişi)
        h={}
        for r in q:h.setdefault((int(r[1]//8),int(r[2]//8)),set()).add(int(r[0]//20))
        q=q[[len(h[int(r[1]//8),int(r[2]//8)])<max(4,min(14,round(14*SON/3435))) for r in q]]
    # hızlı giden leke çiftleri: ardışık karelerde 90-1600 px/sn
    t=q[:,0];j=np.arange(len(q));fast=[]
    for i in range(len(q)):
        b=np.searchsorted(t,t[i]+.11,'right');s=slice(i+1,b);dt=t[s]-t[i];m=dt>.02
        if m.any():
            d=np.hypot(q[s,1][m]-q[i,1],q[s,2][m]-q[i,2])/dt[m];k=(d>90)&(d<1600)&(np.abs(np.log(q[s,3][m]/q[i,3]))<.9)
            if k.any():fast.append((t[i],d[k].min(),q[i,5],q[i,4]))
    GU[a]=(q,np.array(fast))
import cv2
def dar(a):   # yakın direğin dışında kalan şerit hariç file hacmi
    c,kx,yon=KL[a];y0,y1=[P.pr(c,[(kx,W/2+b,0)])[0][1] for b in(-2.1,2.1)];r=(-2.1,1.75) if y1>y0 else (-1.75,2.1)
    return cv2.convexHull(P.pr(c,[(kx+yon*q,W/2+b,z) for q in(.05,1.2) for b in r for z in(0,1.9)]).astype(np.float32))
DAR={a:dar(a) for a in KL};icte=lambda a,u,v:cv2.pointPolygonTest(DAR[a],(float(u),float(v)),False)>=0
DT={a:(ic_[a][0],ic_[a][1],np.array([icte(a,r[1],r[2]) for r in ic_[a][1]])) for a in KL}
for a in KL:
    q,fa_=GU[a];k={float(r[0]):icte(a,r[1],r[2]) for r in q};GU[a]=(q,np.c_[fa_,[k[float(t)] for t in fa_[:,0]]])
def adaylar():
    """kanıtın en yoğun olduğu anlar; 3 sn içinde tek aday"""
    C=[]
    for a,(c,kx,yon) in KL.items():
        n=(SON+5)*10;e=np.zeros(n);fa_=GU[a][1]
        for r in fa_:e[min(int(r[0]*10),n-1)]+=.35
        tt,dq,_=DT[a]
        for t,r in zip(tt,dq):
            if t<SON+4:e[int(t*10)]+=max(0,r[3]-.3)*3
        g=np.where(ad&((ax-kx)*-yon<.8)&(np.abs(ay-W/2)<2.7)&(az<2.8))[0]/30
        for t in g:
            if t<SON+4:e[int(t*10)]+=.12
        e=np.minimum(e,2.5);y=np.convolve(e,np.r_[np.ones(12),np.zeros(11)],'same');y[:720 if MK=='tam' else 150]=0;y[(SON-5)*10:]=0;y=np.where(y>.2,y,0)
        while y.max()>0:
            k=int(np.argmax(y));w=np.where(e[max(k-13,0):k+13]>.1)[0];t=(max(k-13,0)+(w[0] if len(w) else 13))/10;C.append([t,a]);y[max(k-30,0):k+30]=0
    return sorted(C)
def ozellik(t,a):
    c,kx,yon=KL[a];q,fa_=GU[a];o={};tt,dq,di=DT[a];m=(tt>t-1)&(tt<t+3);mi=m&di;o['det']=max(0,float(dq[mi,3].max())-.35) if mi.sum()>=2 else 0;o['dis']=float((m&~di).sum()/(m.sum()+1))
    w=(fa_[:,0]>t-.6)&(fa_[:,0]<t+2);b=(fa_[:,0]>t-9)&(fa_[:,0]<t-1);o['har']=float(np.log1p(min(w.sum(),12)));o['par']=float(min(fa_[w,2].max(),60)/60) if w.any() else 0;o['gur']=float(np.log1p(b.sum()));o['temiz']=o['har']*float(b.sum()<6);o['top']=float(np.median(fa_[w,3])/2000) if w.any() else 0
    A_,B_=int((t-1.5)*30),int((t+1)*30);d=ad[A_:B_];u=np.hypot(np.maximum(0,(ax[A_:B_]-kx)*-yon),np.maximum(0,np.abs(ay[A_:B_]-W/2)-2));u=np.where(d,u,99);o['yak']=float(min(u.min(),8)/8)
    k=int((t-2)*F);s=slice(max(k-12,0),k+1);ic=((X[:,s,0]-kx)*-yon<.5)&(np.abs(X[:,s,1]-W/2)<2.3);o['icerde']=float(ic.any());s=slice(min(k+10,N-1),min(k+F*9,N));ic=((X[:,s,0]-kx)*-yon<.35)&(np.abs(X[:,s,1]-W/2)<2.3);o['gir']=float(min(ic.sum(1).max()/F,3)/3)
    s=slice(min(k+F*4,N-1),min(k+F*28,N));o['dizi']=float(K5[s].max());o['yavas']=float(H5[slice(min(k+F,N-1),min(k+F*15,N))].min())
    A_,B_=int((t+1.5)*30),min(int((t+9)*30),len(ax));u=np.where(ad[A_:B_],np.abs(ax[A_:B_]-kx),np.nan);o['uzak']=float(np.mean(np.nan_to_num(u)>12)) if len(u) else 0
    return o
G1='9:38.4 17:20 18:50 20:14 24:39 27:22.5 32:33.5 34:25 35:18.2 43:20 53:48 54:36 56:59.4|27:48 29:22 37:14 42:02.5 44:01 49:37.5 51:14 52:55.3 56:04.8'
BEL='10:46.5 19:15 40:43 40:50.7 37:52|15:42 31:12 36:17 54:03.3 44:57 37:57'   # görüntüden emin olunamayan: öğretmede yok
z=lambda s:int(s.split(':')[0])*60+float(s.split(':')[1]);ac=lambda S:[(z(q),a) for a,p in zip(('sol','sag'),S.split('|')) for q in p.split()]
if __name__=='__main__':
    C=adaylar();O=[ozellik(*c) for c in C];ad_=list(O[0]);M=np.array([[o[k] for k in ad_] for o in O]);M=(M-M.mean(0))/M.std(0)
    en=lambda S:{int(np.argmin([abs(t-q)+99*(a!=b) for q,b in C])):(t,a) for t,a in S};poz=en(ac(G1));bel=en(ac(BEL));kac=[sn(t)+a for i,(t,a) in poz.items() if abs(C[i][0]-t)>3 or C[i][1]!=a]
    y=np.array([i in poz for i in range(len(C))],float);kul=np.array([i not in bel for i in range(len(C))]);print(len(C),'aday, doğru',int(y.sum()),'kaçan',kac)
    def egit(m,lam=1.5):
        w=np.zeros(M.shape[1]+1);Z=np.c_[M,np.ones(len(M))];a=np.where(y>0,1.,.35)*m
        for _ in range(60):
            p=1/(1+np.exp(-Z@w));g=Z.T@(a*(p-y))+lam*np.r_[w[:-1],0];H=(Z*(a*p*(1-p))[:,None]).T@Z+lam*np.diag(np.r_[np.ones(len(w)-1),1e-4]);w-=np.linalg.solve(H,g)
        return w,1/(1+np.exp(-Z@w))
    w,_=egit(kul*1.);p=np.zeros(len(C))
    for i in range(len(C)):   # her aday, kendisi öğretmede yokken puanlanır; komşu 30 sn de çıkarılır
        m=kul*1.;m[[j for j in range(len(C)) if abs(C[j][0]-C[i][0])<30]]=0;p[i]=egit(m)[1][i]
    print({k:round(float(v),2) for k,v in zip(ad_,w)})
    for i in np.argsort(-p)[:60]:print(f'{sn(C[i][0])} {C[i][1]} %{100*p[i]:.0f}','GOL' if y[i] else '?' if i in bel else '-',end=' | ')
    print();print('düşük kalan goller',[(sn(C[i][0]),C[i][1],round(p[i],2)) for i in poz if p[i]<.5])
    for e in(.3,.4,.5,.6,.7):print(e,'doğru',int(((p>=e)&(y>0)).sum()),'/',int(y.sum()),'yanlış',int(((p>=e)&(y==0)&kul).sum()))
    json.dump([dict(t=round(float(t),2),kale=a,p=round(float(q),3),**{k:round(v,2) for k,v in o.items()}) for (t,a),q,o in zip(C,p,O)],open('tam/gol_puan.json','w'))
