import sys,cv2,numpy as np,collections
sys.path.insert(0,'analiz');from top_iz import K,S,L,W
def pr(c,X):
    X=np.atleast_2d(X).astype(float);X=np.c_[L-X[:,0],W-X[:,1],X[:,2]] if c==1 else X;return K[c].proj(np.c_[X[:,:2]/S,-X[:,2]/S])
fa,fb,kir=np.loadtxt('tam/fark.txt');pts={c:np.loadtxt(f'tam/pts{c}.txt') for c in (1,2)};sn=lambda t:f'{int(t//60)}:{int(t%60):02d}';EV=[]
A=np.load('tam/top_yol.npz')['A']
for c,kx,yon,ad in ((2,0.,-1,'sol'),(1,L,1,'sag')):
    # file hacmi: çizginin 0.15-1.3 m gerisi
    P=pr(c,[(kx+yon*a,W/2+b,z) for a in (.2,1.3) for b in (-2.1,2.1) for z in (0,1.9)]).astype(np.float32);hull=cv2.convexHull(P)
    q=np.load(f'tam/top{c}.npy');ic=np.array([cv2.pointPolygonTest(hull,(float(u),float(v)),False)>=0 for u,v in q[:,1:3]]);q=q[ic]
    t=pts[c][np.minimum(q[:,0].astype(int),len(pts[c])-1)];t=t-np.where(t-fa<kir,fa,fb) if c==1 else t
    # sabit noktalar: farklı dakikalarda aynı yerde
    h=collections.defaultdict(set)
    for r,z in zip(q,t):h[int(r[1]//6),int(r[2]//6)].add(int(z//60))
    sab=np.array([max(len(h.get((int(r[1]//6)+a,int(r[2]//6)+b),())) for a in (-1,0,1) for b in (-1,0,1))>=7 for r in q]);q=q[~sab];t=t[~sab];print(ad,'filedeki tespit',len(ic[ic]),'sabit olmayan',len(q),'hull',hull.reshape(-1,2).astype(int).tolist())
    o=np.argsort(t);q,t=q[o],t[o];i=0
    while i<len(t):
        j=i
        while j+1<len(t) and t[j+1]-t[j]<1.5:j+=1
        s=q[i:j+1,3]
        if j-i>=3 and s.max()>.45:EV.append((t[i],ad,j-i+1,t[j]-t[i],float(s.max()),float(np.sort(s)[-5:].mean())))
        i=j+1
EV.sort();print(len(EV));print([(sn(a),b,n,round(d,1),round(m,2)) for a,b,n,d,m,_ in EV if 70<a<3435])
np.save('tam/file_olay.npy',np.array([(a,0 if b=='sol' else 1,n,d,m) for a,b,n,d,m,_ in EV]))
