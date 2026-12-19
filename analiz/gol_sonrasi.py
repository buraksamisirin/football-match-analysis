import numpy as np,pickle
Z=pickle.load(open('tam/oyuncu3.pkl','rb'));R=Z['R'];N=Z['N'];L,W=Z['LEN'],Z['WID'];X=np.array([r['x'] for r in R]);G=np.array([r['gorunur'] for r in R]);X[~G]=np.nan
T=np.load('tam/top_yol.npz')['A']
al=[i for i,r in enumerate(R) if r['no'] not in (1,11)];by=np.array([R[i]['tk']=='beyaz' for i in al]);x=X[al,:,0];v=np.hypot(X[al,:,2],X[al,:,3]);v[v>9]=np.nan
with np.errstate(all='ignore'):
    ken=(np.nansum((x<L/2+1)&by[:,None],0)+np.nansum((x>L/2-1)&~by[:,None],0))/np.maximum(np.isfinite(x).sum(0),1);hz=np.nanmean(v,0)
F=15;sm=lambda q,n:np.convolve(np.nan_to_num(q,nan=1.2),np.ones(n)/n,'same');K5=sm(ken,F*4);H5=sm(hz,F*6)
ic=slice(F*80,F*3400);pk=lambda q:round(100*np.mean(K5[ic]<q));ph=lambda q:round(100*np.mean(H5[ic]<q))
ol=[('sol',175.2),('sol',578.15),('sol',712.2),('sag',942.1),('sol',1040),('sol',1130),('sol',1214.2),('sol',1479.4),('sol',1643),('sag',1668),('sag',1762.1),('sag',1871.5),('sag',2052),('sol',2065.2),('sag',2234),('sag',2418),('sol',2443.2),('sag',2522),('sol',2600.2),('sol',2680.2),('sol',2821),('sag',2977.5),('sag',3074),('sag',3175.1),('sag',3243),('sol',3228),('sol',3276.2),('sag',3365),('sol',3419)]
for ad,t in ol:
    k=int((t-2)*F);a=slice(k+F*4,min(k+F*28,N));kk=int(t*30);g=T[kk:kk+30*30];d=g[:,3]>0
    mer=(np.hypot(g[d,0]-L/2,g[d,1]-W/2)<3).sum()/30
    print(f'{ad} {int(t//60)}:{int(t%60):02d} kendi yarıya dönme tepe %{100*K5[a].max():.0f} (yüzdelik {pk(K5[a].max())}) | en yavaş an {H5[a].min():.2f} m/s (yüzdelik {ph(H5[a].min())}) | top ortada {mer:.1f}sn')
r=np.random.default_rng(0);q=r.integers(F*80,F*3350,300);print('rastgele an: dönme tepe ort %',round(100*np.mean([K5[a+F*4:a+F*28].max() for a in q])),'en yavaş ort',round(np.mean([H5[a+F*4:a+F*28].min() for a in q]),2),'; dönme tepe yüzdelikleri',np.percentile([K5[a+F*4:a+F*28].max() for a in q],[25,50,75,90]).round(2))
print('--- başlangıç dizilişleri')
d=T[:,3]>0;m30=(d&(np.hypot(np.nan_to_num(T[:,0],nan=99)-L/2,np.nan_to_num(T[:,1],nan=99)-W/2)<2.5)).astype(float);m=np.convolve(m30,np.ones(150),'same')[::2][:N]/30   # 5 sn içinde ortada geçen süre
sk=K5+np.minimum(m[:len(K5)] if len(m)>=N else np.pad(m,(0,N-len(m))),2)*.12;k=0;bul=[]
s=sk.copy();s[:F*90]=0
while True:
    k=int(np.argmax(s))
    if s[k]<.84:break
    bul.append((k,K5[k],m[k] if k<len(m) else 0,H5[k]));s[max(0,k-F*25):k+F*25]=0
for k,a,b,c in sorted(bul):
    t=k/F+2;on=[f'{ad} {int(q//60)}:{int(q%60):02d}' for ad,q in ol if 0<t-q<40]
    # önceki 35 sn'de topun kalelere en çok yaklaştığı an
    z=T[max(int((t-35)*30),0):int(t*30)];zd=z[:,3]>0;e=[]
    for ad,kx in (('sol',0),('sag',L)):
        u=np.where(zd,np.hypot(z[:,0]-kx,np.maximum(np.abs(z[:,1]-W/2)-2,0)),99);i=int(np.nanargmin(u));w=max(t-35,0)+i/30;e.append(f'{ad} {u[i]:.1f}m @{int(w//60)}:{w%60:04.1f}')
    print(f'{int(t//60)}:{int(t%60):02d} diziliş %{100*a:.0f} top ortada {b:.1f}sn hız {c:.1f}',on,e)
