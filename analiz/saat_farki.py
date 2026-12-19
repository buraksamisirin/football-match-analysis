"""İki kaydın saat farkını kendisi bulur, ortada bir kez atlama varsa onu da -> fark.txt (ilk fark, sonraki fark, atlama sn). Videolar aynı maçtan değilse çıkış kodu 3."""
import sys,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,yaz
from scipy.optimize import linear_sum_assignment as lsa
A={}
for c in(1,2):
    a=np.load(f'{MK}/d{c}_00.npy');p=np.loadtxt(f'{MK}/pts{c}.txt');a=a[a[:,9]>.5];a=a[np.argsort(a[:,0],kind='stable')];A[c]=(p[np.minimum(a[:,0].astype(int),len(p)-1)],a)
def al(c,t):
    T,a=A[c];i=np.searchsorted(T,t-.034);j=np.searchsorted(T,t+.034)
    if i>=j:return a[:0]
    z=a[i:j];return z[z[:,0]==z[0,0]]
def puan(f,ts):
    E=[]
    for t in ts:
        a,b=al(1,t+f),al(2,t)
        if len(a)<4 or len(b)<4:continue
        C=np.minimum(np.hypot(a[:,1,None]-b[None,:,1],a[:,2,None]-b[None,:,2])+(np.sign(a[:,7,None]-145)!=np.sign(b[None,:,7]-145))*1.5,3);i,j=lsa(C);E.append(np.mean(np.sort(C[i,j])[:8]))
    return np.mean(E) if E else 9.
son=min(A[1][0][-1],A[2][0][-1]);rng=np.random.default_rng(0)
# önce geniş arama: ±40 sn
ts=np.sort(rng.uniform(min(60,son*.1),son-45,260));G=np.arange(-40,40.01,.25);P=np.array([puan(f,ts) for f in G]);ad=sorted(range(len(G)),key=lambda i:P[i])[:3];print('geniş arama',[(round(G[i],2),round(P[i],2)) for i in ad],'ortanca',round(float(np.median(P)),2),flush=True)
m=G[ad[0]];F=np.arange(m-1.6,m+1.61,.0667);O=[]
for b in np.arange(5,son-55,45):
    ts=np.arange(b,b+60,.3);q=np.array([puan(f,ts) for f in F]);i=int(np.argmin(q))
    if 0<i<len(F)-1:z=np.polyfit(F[max(i-3,0):i+4],q[max(i-3,0):i+4],2);f=-z[1]/(2*z[0]) if z[0]>0 else F[i]
    else:f=F[i]
    O.append((b+30,np.clip(f,F[0],F[-1]),q.min()))
O=np.array(O);np.savetxt(f'{MK}/fark_ham.txt',O,fmt='%.3f');print(' '.join(f'{a/60:.0f}dk:{b:.2f}' for a,b,_ in O));t,f,h=O.T
if np.median(h)>1.6 or np.median(P)-P.min()<.15:print('VİDEOLAR UYUŞMUYOR',np.median(h));sys.exit(3)
tek=np.abs(f-np.median(f)).mean();en=None
for i in range(3,len(f)-2):
    a,b=np.median(f[:i]),np.median(f[i:]);e=(np.abs(f[:i]-a).sum()+np.abs(f[i:]-b).sum())/len(f)
    if en is None or e<en[0]:en=(e,a,b,i)
if en and en[0]<tek*.6 and abs(en[1]-en[2])>.1:
    _,a,b,i=en;ts=np.arange(max(t[i-1]-110,5),min(t[i]+110,son-5),.0667);d=np.array([puan(a,[q])-puan(b,[q]) for q in ts]);d[~np.isfinite(d)]=0;d[np.abs(d)>3]=0;kir=float(ts[int(np.argmin(np.cumsum(d)))])
else:a=b=float(np.median(f));kir=1e9
kal=np.abs(f-np.where(t<kir,a,b));print('fark',round(a,3),round(b,3),'atlama',kir,'kalan sapma',round(float(np.median(kal)),3),'90%',round(float(np.percentile(kal,90)),2))
np.savetxt(f'{MK}/fark.txt',[[a,b,kir]],fmt='%.4f');yaz(farkSapma=round(float(np.percentile(kal,90)),2),ortak=float(min(np.loadtxt(f'{MK}/pts2.txt')[-1],np.loadtxt(f'{MK}/pts1.txt')[-1]-max(a,b))))
