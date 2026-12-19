"""Gol listesi + top verisi -> tam/gol.json, arayuz/veri/tam/top.bin"""
import json,pickle,numpy as np
Z=pickle.load(open('tam/oyuncu3.pkl','rb'));R=Z['R'];N=Z['N'];L,W=Z['LEN'],Z['WID'];A=np.load('tam/top_yol.npz')['A'];t_=lambda s:int(s.split(':')[0])*60+float(s.split(':')[1])
KES={'sol':'2:55.2 9:38.3 10:46.7 18:50.2 20:14.2 24:39.2 27:23 32:33.4 34:25.4 43:20.5 53:48.1 54:36','sag':'27:48.2 29:22.2 37:14.1 42:02.6 49:37.9 51:14 52:55.2 56:05'}
OLA={'sol':'11:52.3 17:20 37:52 40:43.3 56:59.5','sag':'15:42.1 31:11.5 34:12 36:17.5 54:03.5'}
B=A.copy();B[~np.isfinite(B[:,0])|(B[:,0]<-2.5)|(B[:,0]>L+2.5)|(B[:,1]<-1.5)|(B[:,1]>W+1.5),3]=0
G=[]
for kes,S in ((True,KES),(False,OLA)):
    for ad,s in S.items():
        for q in s.split():
            t=t_(q);tk='koyu' if ad=='sol' else 'beyaz';at=None
            for k in range(int((t-.15)*30),int((t-5)*30),-1):   # geriye doğru: topa en son değen hücumcu
                if B[k,3]==0:continue
                kk=int(round((k/30-2)*15));en=min(((np.hypot(*(r['x'][kk,:2]-B[k,:2])),r) for r in R if np.isfinite(r['x'][kk,0]) and r['no'] not in (1,11)),key=lambda z:z[0])
                if en[0]<1.2 and en[1]['tk']==tk and B[k,2]<1.2:at=en[1]['no'];break
            G.append(dict(k=int(round((t-2)*15)),takim=tk,kesin=kes,atan=at))
G.sort(key=lambda g:g['k']);json.dump(G,open('tam/gol.json','w'));sn=lambda k:f'{int((k/15+2)//60)}:{int((k/15+2)%60):02d}'
print([(sn(g['k']),g['takim'],'GOL' if g['kesin'] else 'olabilir',g['atan']) for g in G]);print('kesin koyu',sum(g['kesin'] and g['takim']=='koyu' for g in G),'beyaz',sum(g['kesin'] and g['takim']=='beyaz' for g in G),'olabilir',sum(not g['kesin'] for g in G))
T=np.zeros((N,4),np.int16);ks=np.arange(N)*2+60;iyi=np.where(B[:,3]>0)[0]
for i,k in enumerate(ks):
    j=np.searchsorted(iyi,k);b=iyi[j] if j<len(iyi) else None;a=iyi[j-1] if j else None
    if b is not None and b-k<=1 or a is not None and k-a<=1:
        q=b if b is not None and b-k<=1 else a;w=B[max(q-2,0):q+3];w=w[w[:,3]>0];p=np.median(w[:,:2],0);T[i]=(*np.round(p*100),round(min(B[q,2],7)*100),int(B[q,3]))
    elif a is not None and b is not None and b-a<=36 and np.hypot(*(B[b,:2]-B[a,:2]))<25:
        u=(k-a)/(b-a);p=B[a]*(1-u)+B[b]*u;T[i]=(round(p[0]*100),round(p[1]*100),0,4)
T.tofile('arayuz/veri/tam/top.bin');print('top görünen %',round(100*np.mean((T[:,3]>0)&(T[:,3]<4))),'tahmin %',round(100*np.mean(T[:,3]==4)))
