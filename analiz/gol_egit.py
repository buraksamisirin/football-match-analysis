"""Gol puanını kullanıcının onay ekranındaki kararlarıyla eğitir -> tam/gol_model.json, mac.json içindeki p (her pozisyon kendi eğitiminin dışında puanlanır)"""
import sys,json,numpy as np,warnings;warnings.filterwarnings('ignore')
sys.path.insert(0,'analiz');import gol_karar as K,gol_puan as P
from gol_puan import X,NO,BY,F,N,L,W,ax,ay,ad,H5,K5,sn
D=json.load(open('arayuz/veri/tam/duzeltme.json'))['gol'];M=json.load(open('tam/gol.json'));C=K.adaylar()
from gol_ek import ek
U=[]   # (t,kale,gol,kullanici)
for g in M:
    t=g['k']/15+2;a='sol' if g['takim']=='koyu' else 'sag';y_=[c for c in C if c[1]==a and abs(c[0]-t)<4];c=min(y_,key=lambda c:abs(c[0]-t)) if y_ else [t,a];U.append((c[0],a,D[str(g['k'])]['karar']=='gol',1))
for t,a in C:
    if not any(a==q[1] and abs(t-q[0])<8 for q in U[:len(M)]):U.append((t,a,False,0))
O=[{**K.ozellik(t,a),**ek(t,a)} for t,a,_,_ in U];y=np.array([q[2] for q in U],float);ku=np.array([q[3] for q in U],bool);T=np.array([q[0] for q in U]);print(len(U),'pozisyon',int(y.sum()),'gol')
def mat(ad_):
    M_=np.array([[o[k] for k in ad_] for o in O],float);md=np.nanmedian(M_,0);M_=np.where(np.isfinite(M_),M_,md);lo,hi=np.percentile(M_,[2,98],0);M_=np.clip(M_,lo,hi);return (M_-M_.mean(0))/(M_.std(0)+1e-9)
def fit(Z,w_,lam):
    w=np.zeros(Z.shape[1])
    for _ in range(40):
        p=1/(1+np.exp(-Z@w));r=lam*np.r_[np.ones(len(w)-1),1e-4];w-=np.linalg.solve((Z*(w_*p*(1-p))[:,None]).T@Z+np.diag(r),Z.T@(w_*(p-y))+r*w)
    return w
def dene(ad_,lam,wd=.3):
    Z=np.c_[mat(ad_),np.ones(len(U))];wt=np.where(ku,1.,wd);p=np.zeros(len(U))
    for i in range(len(U)):m=wt*(np.abs(T-T[i])>=20);p[i]=1/(1+np.exp(-Z[i]@fit(Z,m,lam)))
    g,n=p[ku&(y>0)],p[ku&(y==0)];auc=np.mean([(a>b) for a in g for b in n]);r=dict(dogru35=int((g>=.5).sum()+(n<.5).sum()),gol=int((g>=.5).sum()),yanlis35=int((n>=.5).sum()),digerYanlis=int((p[~ku]>=.5).sum()),auc=round(float(auc),2));return r,p,Z,wt
ESKI=['det','dis','har','par','gur','temiz','top','yak','icerde','gir','dizi','yavas','uzak'];SON=['dizi','hucGeri','savIleri','sonraHiz','onceHiz','kaleciYakin','kalHiz'];FILE=['det','dis','har','temiz','gur','yak']
S_=FILE+SON;r,p,Z,wt=dene(S_,4);print(r)
H=np.array([[o[k] for k in S_] for o in O],float);md=np.nanmedian(H,0);H=np.where(np.isfinite(H),H,md);lo,hi=np.percentile(H,[2,98],0);H=np.clip(H,lo,hi)
json.dump(dict(isaret=S_,orta=md.tolist(),alt=lo.tolist(),ust=hi.tolist(),ort=H.mean(0).tolist(),sapma=H.std(0).tolist(),agirlik=fit(Z,wt,4).tolist(),sinama=r),open('tam/gol_model.json','w'),indent=1)
f='arayuz/veri/tam/mac.json';m=json.load(open(f))
for g,q in zip(m['gol'],p[:len(M)]):assert any(g['k']==z['k'] for z in M);g.setdefault('p1',g['p']);g['p']=round(float(q),2)
json.dump(m,open(f,'w'),ensure_ascii=False);json.dump(m['gol'],open('tam/gol.json','w'))
