"""Gol adaylarını bulur ve ilk maçın kararlarıyla eğitilmiş modelle puanlar -> gol.json, top.bin. Son karar kullanıcının."""
import sys,json,numpy as np,warnings;warnings.filterwarnings('ignore')
sys.path.insert(0,'analiz');from ortam import MK,VERI,KALECI,SON
import gol_karar as K;from gol_ek import ek
R=K.P.R;N=K.N;L,W=K.L,K.W;m=json.load(open('tam/gol_model.json'));C=K.adaylar();g_=lambda k:np.array(m[k])
def puanla(t,a):
    o={**K.ozellik(t,a),**ek(t,a)};h=np.array([o[q] for q in m['isaret']],float);h=np.where(np.isfinite(h),h,g_('orta'));z=(np.clip(h,g_('alt'),g_('ust'))-g_('ort'))/(g_('sapma')+1e-9);return float(1/(1+np.exp(-np.r_[z,1]@g_('agirlik'))))
P_=[puanla(t,a) for t,a in C]
if __name__=='__main__':
    A=np.load(f'{MK}/top_yol.npz')['A'];B=A.copy();B[~np.isfinite(B[:,0])|(B[:,0]<-2.5)|(B[:,0]>L+2.5)|(B[:,1]<-1.5)|(B[:,1]>W+1.5),3]=0;G=[];sinir=max(12,round(45*SON/3435))   # tekrarlar ayıklandıktan sonra sorulacak en çok an
    for i in np.argsort(-np.array(P_)):
        if len(G)>=sinir:break
        (t,a),p=C[i],P_[i]
        if p<.06 or any(abs(t-q['t'])<6 and a==q['a'] for q in G):continue
        tk='koyu' if a=='sol' else 'beyaz';at=None
        for k in range(min(int((t-.15)*30),len(B)-1),max(int((t-5)*30),0),-1):   # geriye doğru: topa en son değen hücumcu
            if B[k,3]==0:continue
            kk=int(np.clip(round((k/30-2)*15),0,N-1));z=[(np.hypot(*(r['x'][kk,:2]-B[k,:2])),r['no'],r['tk']) for r in R if np.isfinite(r['x'][kk,0]) and r['no'] not in KALECI];en=min(z) if z else (9,)
            if en[0]<1.2 and en[2]==tk and B[k,2]<1.2:at=en[1];break
        G.append(dict(t=t,a=a,k=int(round((t-2)*15)),takim=tk,kesin=p>=.5,atan=at,p=round(p,2)))
    G=[{k:v for k,v in q.items() if k not in('t','a')} for q in sorted(G,key=lambda q:q['k']) if 0<=q['k']<N];json.dump(G,open(f'{MK}/gol.json','w'));print(len(C),'an,',len(G),'soru,',sum(q['kesin'] for q in G),'büyük ihtimalle gol')
    T=np.zeros((N,4),np.int16);ks=np.arange(N)*2+60;iyi=np.where(B[:,3]>0)[0]
    for i,k in enumerate(ks):
        j=np.searchsorted(iyi,k);b=iyi[j] if j<len(iyi) else None;a=iyi[j-1] if j else None
        if b is not None and b-k<=1 or a is not None and k-a<=1:
            q=b if b is not None and b-k<=1 else a;w=B[max(q-2,0):q+3];w=w[w[:,3]>0];p=np.median(w[:,:2],0);T[i]=(*np.round(p*100),round(min(B[q,2],7)*100),int(B[q,3]))
        elif a is not None and b is not None and b-a<=36 and np.hypot(*(B[b,:2]-B[a,:2]))<25:
            u=(k-a)/(b-a);p=B[a]*(1-u)+B[b]*u;T[i]=(round(p[0]*100),round(p[1]*100),0,4)
    T.tofile(VERI+'/top.bin');print('top görünen %',round(100*np.mean((T[:,3]>0)&(T[:,3]<4))))
