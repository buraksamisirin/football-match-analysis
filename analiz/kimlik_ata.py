"""Takım içinde kimlikleri en baştan dağıtır: görünüş + oyuncular arası mesafe (permütasyonlar üzerinde Viterbi)."""
import sys,pickle,itertools,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,VERI,SON as SONSN,yaz
D=sys.argv[1];Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));R=Z['R'];N=Z['N'];E=np.load(D+'/kim/E.npy');M=np.load(D+'/kim/M.npy');par=np.load(D+'/kim/par.npy')
P=np.full((len(R),N,2),np.nan);G=np.zeros((len(R),N),bool)
for i,r in enumerate(R):P[i,r['a']:r['a']+len(r['x'])]=r['x'][:,:2];G[i,r['a']:r['a']+len(r['x'])]=r['gorunur']
tak=np.array([r['tk'] for r in R]);sl=M[:,0].astype(int);k=np.minimum(M[:,1].astype(int),N-1);pid=par[sl,k];W=30;T=N//W+1;wi=k//W
def viterbi(C,ucuz):  # C[t,slot,kimlik] maliyet; ucuz[t,i,j] yer değiştirme bedeli
    n=C.shape[1];S=np.array(list(itertools.permutations(range(n))),np.int8);ix={tuple(p):a for a,p in enumerate(S)};cift=list(itertools.combinations(range(n),2));K=np.zeros((len(cift),len(S)),np.int32)
    for q,(i,j) in enumerate(cift):
        U=S.copy();U[:,[i,j]]=U[:,[j,i]];K[q]=[ix[tuple(p)] for p in U]
    V=np.zeros(len(S));B=[]
    for t in range(len(C)):
        b=np.arange(len(S),dtype=np.int32)
        if t:
            for _ in range(2):
                for q,(i,j) in enumerate(cift):
                    c=V[K[q]]+ucuz[t,i,j];m=c<V
                    if m.any():yb=b[K[q]];V=np.where(m,c,V);b=np.where(m,yb,b)
        B.append(b);V=V+sum(C[t,i,S[:,i]] for i in range(n));V=V-V.min()
    s=int(np.argmin(V));Y=[s]
    for t in range(len(C)-1,0,-1):s=B[t][s];Y.append(s)
    return S[np.array(Y[::-1])]
def bedel(ss):
    n=len(ss);u=np.full((T,n,n),14.)
    for a in range(n):
        for b in range(n):
            if a==b:continue
            d=np.nan_to_num(np.hypot(*(P[ss[a]]-P[ss[b]]).T),nan=3.);g=G[ss[a]]&G[ss[b]]
            for t in range(T):
                q=slice(max((t-1)*W,0),(t+1)*W);m=d[q].min() if d[q].size else 9;kayip=(~g[q]).mean() if g[q].size else 1;u[t,a,b]=2.5 if m<1.2 else 4 if m<2 else 7 if m<3.5 else 14-5*kayip
    return u
def kume(tkm,tur=12,tek=20):
    ss=np.where(tak==tkm)[0];n=len(ss);q=np.where(np.isin(sl,ss))[0];yer={s:a for a,s in enumerate(ss)};e=E[q];w=np.clip(M[q,3]/110,.4,1.);u=bedel(ss);si=np.array([yer[a] for a in sl[q]]);ti=wi[q]
    pu=np.unique(pid[q][pid[q]>=0]);oz=[];ag=[]
    for p in pu:
        z=pid[q]==p
        if z.sum()>=6:v=(e[z]*w[z,None]).sum(0);oz.append(v/np.linalg.norm(v));ag.append(z.sum())
    oz=np.array(oz);ag=np.array(ag,float);en=None;rng=np.random.default_rng(1)
    for r in range(tek):   # parçaları kümele, en iyi başlangıcı seç
        c=[oz[rng.choice(len(oz),p=ag/ag.sum())]]
        for _ in range(n-1):d=np.clip(1-np.max(oz@np.array(c).T,1),0,None)**1*ag;c.append(oz[rng.choice(len(oz),p=d/d.sum())])
        c=np.array(c)
        for _ in range(40):
            a=(oz@c.T).argmax(1);c=np.array([(oz[a==h]*ag[a==h,None]).sum(0) if (a==h).any() else oz[rng.integers(len(oz))] for h in range(n)]);c/=np.linalg.norm(c,axis=1,keepdims=True)
        s=(ag*(oz@c.T).max(1)).sum()
        if en is None or s>en[0]:en=(s,c)
    c=en[1]
    for it in range(tur):
        L=(e@c.T)/.12;L=L-np.log(np.exp(L-L.max(1,keepdims=True)).sum(1,keepdims=True))-L.max(1,keepdims=True);L=np.maximum(L,-5.)*w[:,None]*.6;C=np.zeros((T,n,n));np.add.at(C,(ti,si),-L);Y=viterbi(C,u);id_=Y[ti,si];c2=np.array([(e[id_==h]*w[id_==h,None]).sum(0) for h in range(n)]);c2/=np.linalg.norm(c2,axis=1,keepdims=True);fark=np.abs(c2-c).max();c=c2
        if fark<1e-3:break
    dg=((e@c.T).argmax(1)==id_).mean();print(tkm,'tur',it+1,'görüntü kimlikle uyuşuyor %',round(100*dg),'değişim anı',int((Y[1:]!=Y[:-1]).any(1).sum()),'kimlikler arası en yakın benzerlik',np.round(np.sort((c@c.T)[np.triu_indices(n,1)])[-3:],2));return ss,q,id_,Y,c
if __name__=='__main__':
    S={}
    for t in ('beyaz','koyu'):S[t]=kume(t)
    pickle.dump(S,open(D+'/kim/ata.pkl','wb'));import cv2;X=np.load(D+'/kim/X.npy',mmap_mode='r');o=[]
    for t in S:
        ss,q,id_,Y,c=S[t]
        for h in range(len(ss)):
            z=q[(id_==h)&(M[q,3]>85)];z=z[np.argsort(M[z,1])];o.append(np.hstack([X[a] for a in z[np.linspace(0,len(z)-1,26).astype(int)]]))
    cv2.imwrite(D+'/kim/ata.png',cv2.resize(np.vstack(o),None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA))
