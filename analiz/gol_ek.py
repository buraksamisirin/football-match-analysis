"""Golden önceki ve sonraki oyuncu hareketleri (gol puanının ikinci yarısı)."""
import sys,numpy as np,warnings;warnings.filterwarnings('ignore')
sys.path.insert(0,'analiz');import gol_puan as P
from ortam import KALECI
from gol_puan import X,NO,BY,F,N,L,W,ax,ay,ad,H5,K5
al=np.array([n not in KALECI for n in NO]);V=np.array([r['x'][:,2:4] for r in P.R]);V[~P.G]=np.nan;sp=np.hypot(V[...,0],V[...,1]);sp[sp>9]=np.nan
def ek(t,a):
    k=int((t-2)*F);c,kx,yon=P.KL[a];hu=al&(BY==(a=='sag'));sv=al&(BY==(a=='sol'));o={};s=lambda u,v:slice(max(0,min(k+int(u*F),N-1)),max(1,min(k+int(v*F),N)))
    m=lambda g,u,v,q:float(np.nanmean(q[g][:,s(u,v)]));d=np.abs(X[...,0]-kx)
    o['onceHiz']=m(al,-6,-.5,sp);o['sonraHiz']=m(al,2,10,sp);o['yavasla']=o['sonraHiz']-o['onceHiz'];o['hucGeri']=m(hu,8,14,d)-m(hu,-.5,.5,d);o['savIleri']=m(sv,8,14,d)-m(sv,-.5,.5,d);o['hucGeri20']=m(hu,14,22,d)-m(hu,-.5,.5,d)
    i=int(t*30);w=lambda u,v:slice(int(max(0,i+u*30)),int(min(len(ax),i+v*30)));g=w(-3,0);b=ad[g];u=np.abs(ax[g]-kx);o['topUzakOnce']=float(np.nanmax(np.where(b,u,np.nan))) if b.any() else 0
    g=w(1,5);b=ad[g];o['sonraYakin']=float(np.mean(np.abs(ax[g]-kx)[b]<6)) if b.any() else .5;g=w(5,38);b=ad[g];o['orta']=float((b&(np.hypot(np.nan_to_num(ax[g],nan=99)-L/2,np.nan_to_num(ay[g],nan=99)-W/2)<2.2)).sum()/30)
    kn=KALECI[a!='sol'];sv_=np.where(BY==(a=='sol'))[0];kl=NO.index(kn) if kn in NO else int(sv_[np.argmin(np.nanmean(np.where(np.isfinite(d[sv_][:,s(-2,1)]),d[sv_][:,s(-2,1)],60),1))]);o['kaleciYakin']=float(np.nanmean(d[kl][s(1,6)]<1)) ;o['duz']=float(K5[s(6,30)].max());o['dur']=float(H5[s(1,15)].min());o['kalHiz']=float(np.nanmax(sp[kl][s(-.6,.8)])) if np.isfinite(sp[kl][s(-.6,.8)]).any() else 0
    return o
