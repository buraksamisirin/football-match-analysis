"""Pasları bulur -> mac.json'daki `pas` listesi.  pas_bul.py KLASOR [cikti.json]   (KLASOR: top_ele.py ile elenmiş topun yolu, top_yol.npz)
Her karede topun hangi oyuncunun ayağında olduğu iki kameranın görüntüsünden çıkarılır (oyuncunun kutusu ile topun yeri), el değiştirmeler listelenir, güvenilir olanlar seçilir.
Kayıt: a,b numaralar; k,e topun ayaktan çıktığı ve vardığı kare; ax,ay,bx,by iki oyuncunun o andaki yeri (dm). Site oyuncuyu yerinden bulur, numara sonradan düzeltilse de pas doğru kişide kalır.
Seçicinin katsayıları ilk maçta gözle bakılan 160 örnekten öğrenildi."""
import sys,os,json,glob,collections,numpy as np
sys.path[:0]=['analiz','arayuz'];from ortam import MK,VERI,BILGI,KIM;import takip
from scipy.ndimage import maximum_filter1d;from scipy.optimize import linear_sum_assignment as lsa
D=sys.argv[1];M=takip.Mac(KIM);m=M.m;N,FPS,L,W=M.N,M.F,M.L,M.W;X=M.X;P=len(X);NO=M.no;TK=[o['takim'] for o in m['oyuncu']];AYNI=lambda a,b:TK[a]==TK[b]
A=np.load(D+'/top_yol.npz')['A'];ks=np.arange(N)*2+60;b=np.full((N,8),np.nan);b[:,3]=0   # topun kaydı: x,y,z,durum,skor,u,v,kamera
for d in(0,1,-1):q=(b[:,3]==0)&(ks+d<len(A));z=A[np.minimum(ks+d,len(A)-1)];q&=z[:,3]>0;b[q]=z[q]
G={c:M.izdus(c,X[...,0],X[...,1]) for c in(1,2)};U={c:np.maximum(M.uzak(c,X[...,0],X[...,1]),4) for c in(1,2)}
UT=np.maximum(np.hypot(b[:,0]-np.where(b[:,7]==1,L,0),b[:,1]-np.where(b[:,7]==1,0,W)),5)   # topun kameraya uzaklığı
def kutular(c):
    """her oyuncunun kutusu: x orta, ayak y, boy, en"""
    pts=np.loadtxt(f'{MK}/pts{c}.txt');by=collections.defaultdict(list)
    for f in sorted(glob.glob(f'{MK}/kisi{c}*.csv')):
        q=np.loadtxt(f,delimiter=',')
        for r in q[q[:,5]>.35]:by[int(r[0])].append(r[1:])
    k_=np.arange(N);at=m.get('atlama');t=k_/FPS+m['ofset'][str(c)]-BILGI.get('pts0',[0,0])[c-1]+((k_/FPS>=at['sn'])*at['fark'] if c==1 and at else 0);n=np.searchsorted(pts,t-.01);R=np.full((P,N,4),np.nan);u,v=G[c];H=1975/np.maximum(U[c],8)
    for k in range(N):
        B=next((by[n[k]+d] for d in(0,1,-1) if n[k]+d in by),None)
        if B is None:continue
        B=np.array(B);dx,dy,h=[q for q in(np.abs(B[:,0]+B[:,2]/2-u[:,k,None])/H[:,k,None],np.abs(B[:,1]+B[:,3]-v[:,k,None])/H[:,k,None],B[:,3]/H[:,k,None])];o=(h>.7)&(h<1.3)&(dx<.45)&(dy<.45);C=np.where(o,dx+dy+.5*np.abs(h-1)-.3*B[:,4],99.)
        for i,j in zip(*lsa(C)):
            if C[i,j]<99:x,y,w,h_=B[j,:4];R[i,k]=x+w/2,y+h_,h_,w
    for i in range(P):   # kısa boşluklar
        g=np.where(np.isfinite(R[i,:,0]))[0]
        for a,e in zip(g[:-1],g[1:]):
            if 1<e-a<=8:R[i,a+1:e]=R[i,a]+(R[i,e]-R[i,a])*((np.arange(a+1,e)-a)/(e-a))[:,None]
    return R
def kirik(g=5):
    """topun yolundaki ani yön/hız değişimi (m/sn): vuruşun izi"""
    s=1129/UT;K=np.zeros(N)
    for k in range(g,N-g):
        a=np.arange(k-g,k+1);c=np.arange(k,k+g+1);en=0
        for cm in(1,2):
            ia=a[(b[a,3]>0)&(b[a,7]==cm)];ic=c[(b[c,3]>0)&(b[c,7]==cm)]
            if len(ia)<2 or len(ic)<2 or ia[-1]-ia[0]<2 or ic[-1]-ic[0]<2:continue
            p,q=[np.polyfit(i-k,b[i,5:7],1) for i in(ia,ic)];sc=np.median(s[np.r_[ia,ic]]);art=max(np.abs(np.polyval(p[:,0],ia-k)-b[ia,5]).mean(),np.abs(np.polyval(q[:,0],ic-k)-b[ic,5]).mean())/sc
            if np.hypot(*(p[1]-q[1]))/sc<.8 and art<.35:en=max(en,np.hypot(*(p[0]-q[0]))/sc*FPS)
        K[k]=en
    return K
def hiz():
    v=np.full(N,np.nan);s=1129/np.maximum(UT,4)
    for g in(1,2,3):
        a,c=np.maximum(np.arange(N)-g,0),np.minimum(np.arange(N)+g,N-1);q=np.hypot(b[a,5]-b[c,5],b[a,6]-b[c,6])/s/((c-a)/FPS);v=np.where((b[a,7]==b[c,7])&np.isnan(v)&np.isfinite(q),q,v)
    return v
def yakinlik(BX,skor):
    """E: topun o oyuncuda olma puanı, en: ayağa uzaklığı (m)"""
    E=np.full((P,N),np.nan);en=np.full((P,N),9.)
    for c in(1,2):
        q=np.where((b[:,7]==c)&((b[:,3]==3)|(b[:,4]>=skor)))[0];B=BX[c][:,q];v_=np.isfinite(B[...,0]);s0=1129/U[c][:,q];mx=np.where(v_,B[...,0],G[c][0][:,q]);my=np.where(v_,B[...,1],G[c][1][:,q]);s=np.where(v_,np.clip(B[...,2]/1.75,s0*.8,s0*1.25),s0);yb=np.where(v_,B[...,3]/2,.25*s)
        la=np.maximum(np.abs(b[q,5]-mx)-yb*.8,0)/s;ve=(my-b[q,6])/s;e=la**2/(2*.35**2)+np.where(ve<-.12,(ve+.12)**2/(2*.22**2),np.where(ve<.5,0,(np.minimum(ve,3)-.5)**2/(2*.45**2)));d=np.hypot(X[:,q,0]-b[q,0],X[:,q,1]-b[q,1]);e=np.where(d>6,9,e)+np.where(v_,0,.25)
        e=np.where(b[q,3]==3,.6*e+.4*np.minimum(d,4)**2/(2*.8**2)+np.maximum(b[q,2]-1.3,0)**2,e);E[:,q]=-np.minimum(np.nan_to_num(e,nan=9),6);en[:,q]=np.nan_to_num(np.hypot(la,np.where(ve<0,np.maximum(-ve-.12,0)*1.6,np.maximum(ve-.5,0))),nan=9)
    return E,en
def sahip(E,en,v,K,bos,al,ver,kb,ks=3.):
    """en olası sahiplik dizisi: oyuncu ya da -1 (boşta)"""
    T=E+np.where((K==maximum_filter1d(K,7))&(K>ks),np.clip((K-ks)/5,0,1)*kb*3,0)[None]*np.clip(1.9-en,0,1)-np.clip((np.nan_to_num(v)-8)*.2,0,2)[None];yok=np.isnan(E).all(0);T[:,yok]=-.05;T=np.nan_to_num(T,nan=-6);F=np.where(yok,0,-bos);V=np.zeros(P+1);Z=np.zeros((N,P+1),np.int8);r=np.arange(P)
    for k in range(N):
        i=int(V[:P].argmax());u=V[i];o=r.copy();s=V[:P].copy();q=V[P]-al>s;s[q]=V[P]-al;o[q]=P;q=u-al-ver-.3>s;s[q]=u-al-ver-.3;o[q]=i;Z[k,:P]=o;f=V[P];Z[k,P]=P
        if u-ver>f:f=u-ver;Z[k,P]=i
        V=np.r_[s+T[:,k],f+F[k]];V-=V.max()
    H=np.zeros(N,np.int8);s=int(V.argmax())
    for k in range(N-1,-1,-1):H[k]=s;s=Z[k,s]
    H[H==P]=-1;R=[];a=0
    for k in range(1,N+1):   # topun gerçekten ayakta göründüğü ilk ve son kare
        if k<N and H[k]==H[a]:continue
        if H[a]>=0:
            q=np.where(en[H[a],a:k]<1.3)[0]+a
            if len(q):R.append((int(H[a]),int(q[0]),int(q[-1]),len(q)))
        a=k
    return R
def adaylar():
    BX={c:kutular(c) for c in(1,2)};K=kirik();v=hiz();Q=[];print('kutu var',[round(float(np.isfinite(BX[c][...,0]).mean()),2) for c in(1,2)])
    for sk in(.4,.6,.8):   # farklı ayarlarla bulunanlar birleşir, kaç kez bulunduğu güven verir
        gz=(b[:,3]==3)|(b[:,4]>=sk);E,en=yakinlik(BX,sk)
        for p in((1,3,1,1),(1,2,1,1.2),(1.5,3,2,1.5),(1.5,2,1,1.5),(1,3,2,1.5)):
            R=sahip(E,en,v,np.where(gz,K,0),*p)
            for (i,_,k,na),(j,e,_,nb) in zip(R[:-1],R[1:]):
                if i==j or e-k>4*FPS or not np.hypot(*(X[i,k]-X[j,e]))>=2.5:continue
                z=next((z for z in Q if z['a']==i and z['b']==j and abs(z['k']-k)<12 and abs(z['e']-e)<20),None)
                if z:z['oy']+=1;continue
                o=np.arange(k,e+1);sn=(e-k)/FPS;top=float(np.hypot(*(b[k,:2]-b[e,:2])));Q.append(dict(a=i,b=j,k=k,e=e,oy=1,kap=gz[o].mean(),ea=en[i,k],eb=en[j,e],sn=sn,sk=np.nan_to_num(np.nanmedian(b[o,4])),top=top,hz=top/max(sn,.07),na=na,nb=nb))
    return Q
def puan(q):return 1/(1+np.exp(-(KAT[-1]+np.dot(KAT[:-1],[q['kap'],q['ea'],q['eb'],q['sn'],q['oy'],q['sk'],np.log(q['na']),np.log(q['nb']),np.log(q['hz']+1),max(q['sn']-2,0)]))))
KAT=[0.965,0.254,1.38,-0.216,0.0248,1.1,0.0892,0.119,0.128,-0.78,-1.39]
def sec(Q,es=.76):
    S=[]
    for q in Q:q['p']=float(puan(q))
    for q in sorted(Q,key=lambda q:-q['p']):   # aynı anda iki geçiş olamaz: güvenilir olan kalır
        if q['top']<2 or not 1.8<=q['hz']<=30 or q['sn']>2.6 or any(min(q['e'],z['e'])-max(q['k'],z['k'])>.25*min(q['e']-q['k'],z['e']-z['k']) for z in S):continue
        S.append(q)
    return sorted([q for q in S if q['p']>=es and AYNI(q['a'],q['b'])],key=lambda q:q['k']),S
if __name__=='__main__':
    Q=adaylar();S,T=sec(Q);o=[[int(round(10*float(v))) for v in(*X[q['a'],q['k']],*X[q['b'],q['e']])] for q in S]
    R=[dict(a=NO[q['a']],b=NO[q['b']],k=int(q['k']),e=int(q['e']),ax=z[0],ay=z[1],bx=z[2],by=z[3],p=int(100*q['p'])) for q,z in zip(S,o)]
    c=sys.argv[2] if len(sys.argv)>2 else VERI+'/mac.json';j=R
    if c.endswith('mac.json'):j=json.load(open(c));j['pas']=R
    json.dump(j,open(c+'.gecici','w'),ensure_ascii=False,separators=(',',':'));os.replace(c+'.gecici',c);y=[q for q in T if q['p']>=.76];print('aday',len(Q),'pas',len(R),'aynı takım oranı',round(len(R)/max(len(y),1),2))
