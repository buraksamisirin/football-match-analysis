import numpy as np,pickle
A=np.load('tam/top_yol.npz')['A'];N=len(A);Z=pickle.load(open('tam/oyuncu3.pkl','rb'));L,W=Z['LEN'],Z['WID'];F=30;x,y,z,d=A[:,0],A[:,1],A[:,2],A[:,3]>0;sn=lambda k:f'{int(k/30//60)}:{int(k/30%60):02d}'
# santrada duran top
mer=np.hypot(x-L/2,y-W/2);O=[];k=0
yak=d&(mer<2.2)
while k<N:
    if yak[k]:
        j=k
        while j+1<N and (yak[j+1:j+20]).any():j+=1+int(np.argmax(yak[j+1:j+20]))
        q=np.arange(k,j+1)[yak[k:j+1]]
        if j-k>=20 and np.ptp(x[q])<2.5:
            # en uzun durağan bölüm
            hz=np.hypot(np.gradient(x[q]),np.gradient(y[q]))*30;dur=(np.hypot(x[q]-np.median(x[q]),y[q]-np.median(y[q]))<.6).sum()/30
            O.append((k,j,round(dur,1),round(float(np.median(mer[q])),1)))
        k=j+1
    else:k+=1
print('santrada duran top:',[(sn(a),round((b-a)/30,1),c,e) for a,b,c,e in O if c>.6])
# kale bölgesi
ev=[]
for ad,kx,yon in (('sol',0.,1),('sag',L,-1)):
    ic=(x-kx)*yon;g=d&(ic<.5)&(np.abs(y-W/2)<2.8)&(np.nan_to_num(z)<2.6);k=0
    while k<N:
        if g[k]:
            j=k
            while j+1<N and g[j+1:j+60].any():j+=1+int(np.argmax(g[j+1:j+60]))
            q=np.arange(k,j+1)[g[k:j+1]];ev.append((k,ad,len(q),round((j-k)/30,1),round(float(np.nanmin(ic[q])),1),round(float(np.nanmean(A[q,4])),2)));k=j+1
        else:k+=1
ev.sort();print('kale çizgisi olayları',len(ev));print([(sn(a),b,c,dd,e,f) for a,b,c,dd,e,f in ev])
