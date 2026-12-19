"""İki kameranın top adaylarını 3B'de birleştirip düzgün giden izleri çıkarır."""
import sys,json,collections,numpy as np
sys.path.insert(0,'analiz');from saha import Kamera
from top_etiket import kutular,kutuda
from ortam import KAL
j=json.load(open(KAL));S=j['olcek'];L,W=2*j['H']*S,S;K={c:Kamera(j[f'kam{c}']) for c in (1,2)}
def isin(c,uv):
    k=K[c];d=(uv-[960,540])/k.f;td=np.hypot(*d.T)+1e-9;th=td.copy()
    for _ in range(25):th=td/(1+k.k1*th**2+k.k2*th**4)
    v=np.c_[np.sin(th)*d[:,0]/td,np.sin(th)*d[:,1]/td,np.cos(th)]@k.R;p=k.c*S
    if c==1:v=v*[-1,-1,1];p=np.array([L-p[0],W-p[1],p[2]])
    return p,v/np.linalg.norm(v,axis=1)[:,None]
def temiz(c,w):  # filigran yazısı
    x,y=w[:,1],w[:,2];return w[~((y<75)&(x>1450))]
def grup(A,r=7):  # aynı karedeki yakın tespitleri birleştir (en yüksek skor)
    G=collections.defaultdict(list)
    for q in A[np.argsort(-A[:,3])]:
        l=G[int(q[0])]
        if all(np.hypot(q[1]-z[1],q[2]-z[2])>r for z in l):l.append(q)
    return {k:np.array(v) for k,v in G.items()}
def ucgen(A,B,enfazla=.4):
    p1,v1=isin(1,A[:,1:3]);p2,v2=isin(2,B[:,1:3]);w=p1-p2;bb=v1@v2.T;d_=(v1@w)[:,None];e_=(v2@w)[None];den=1-bb**2+1e-9
    s=(bb*e_-d_)/den;t=(e_-bb*d_)/den;P1=p1+s[...,None]*v1[:,None];P2=p2+t[...,None]*v2[None];dist=np.linalg.norm(P1-P2,axis=2);P=(P1+P2)/2;z=-P[...,2]
    ok=(dist<enfazla)&(s>0)&(t>0)&(z>-.35)&(z<7)&(P[...,0]>-2.5)&(P[...,0]<L+2.5)&(P[...,1]>-.8)&(P[...,1]<W+.8)
    return [(P[x,y,0],P[x,y,1],z[x,y],dist[x,y],x,y) for x,y in zip(*np.where(ok))]
