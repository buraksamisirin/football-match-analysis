"""Kameralar arası saat farkını maç boyunca ölçer -> tam/fark.txt (kam2 saniyesi, fark)"""
import numpy as np,glob
from scipy.optimize import linear_sum_assignment as lsa
A={}
for c in (1,2):
    a=np.concatenate([np.load(f) for f in sorted(glob.glob(f'tam/d{c}_*.npy'))]);p=np.loadtxt(f'tam/pts{c}.txt');a=a[a[:,9]>.5];a=a[np.argsort(a[:,0],kind='stable')];A[c]=(p[np.minimum(a[:,0].astype(int),len(p)-1)],a)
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
    return np.mean(E) if E else 9
F=np.arange(-1.5,1,.0667);O=[]
for b in range(5,3520,45):
    ts=np.arange(b,b+60,.3);P=np.array([puan(f,ts) for f in F]);i=int(np.argmin(P))
    if 0<i<len(F)-1:q=np.polyfit(F[max(i-3,0):i+4],P[max(i-3,0):i+4],2);f=-q[1]/(2*q[0])
    else:f=F[i]
    O.append((b+30,f,P.min()))
O=np.array(O);np.savetxt('tam/fark_ham.txt',O,fmt='%.3f');print(' '.join(f'{a/60:.0f}dk:{b:.2f}' for a,b,_ in O))
