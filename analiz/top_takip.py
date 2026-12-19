"""Top takibi: iki kameradaki tespitleri tek bir top yoluna bağlar.
takip(w1,w2,t1,t2,B1,B2): w: kare,u,v,skor,ölçek ; t: kare->ortak saat (sn) ; B: oyuncu kutuları"""
import sys,bisect,collections,numpy as np
sys.path.insert(0,'analiz');from ortam import MK;from top_iz import isin,ucgen,grup,temiz,K,S,L,W
FPS=30;ORAN=1
def yer(c,uv):  # topun yerdeki noktası (z=0.11 m)
    p,v=isin(c,np.atleast_2d(uv));s=(-.11-p[2])/v[:,2];g=p+s[:,None]*v;g[(s<0)|(s>80)]=np.nan;return g[:,:2]
def sabit(w,nk):  # aynı yerde kalan tespitler (çizgi, direk, tabela)
    h=collections.defaultdict(set)
    for r in w:h[int(r[1]//6),int(r[2]//6)].add(int(r[0]//150))
    T=max(len({int(a//150) for a in w[:,0]}),1);kotu={q for q,s in h.items() if len(s)>max(4,.2*T)};
    return np.array([not any((int(r[1]//6)+a,int(r[2]//6)+b) in kotu for a in (-1,0,1) for b in (-1,0,1)) for r in w])
def sabit2(c,w):  # tüm maçta aynı yerde tekrar tekrar çıkan tespitler; topun durabileceği yerler (santra, penaltı) için yüksek eşik
    h=collections.Counter(zip((w[:,1]//5).astype(int),(w[:,2]//5).astype(int),(w[:,0]//900).astype(int)));g=collections.Counter((a,b) for a,b,_ in h);esik=max(5,min(22,round(22*w[:,0].max()/106500)))
    k={q for q,n in g.items() if n>=esik};print('kamera',c,'sabit nokta',len(k));return np.array([(int(a//5),int(b//5)) not in k for a,b in w[:,1:3]])
def iz_puani(G,cap):  # her tespit için: düzgün bir iz üzerindeyse uzunluğu ve ortalama skoru
    P={};T=[];bit=[]
    for n in sorted(G):
        kul=set();l=G[n]
        for t in sorted(T,key=lambda t:-len(t)):
            a=t[-1];g=n-a[0];v=(a[1:3]-t[-3][1:3])/(a[0]-t[-3][0]) if len(t)>2 else 0;p=a[1:3]+v*g;lim=(6 if len(t)<3 else 2.2)*cap(a)+(.5*np.hypot(*v) if len(t)>2 else 0);m=None
            for i,r in enumerate(l):
                d=np.hypot(*(r[1:3]-p))
                if i not in kul and d<lim*max(g,1)**.5 and (m is None or d<m[0]):m=(d,i)
            if m:t.append(l[m[1]]);kul.add(m[1])
        T+=[[r] for i,r in enumerate(l) if i not in kul];bit+=[t for t in T if n-t[-1][0]>4];T=[t for t in T if n-t[-1][0]<=4]
    for t in bit+T:   # kısa boşlukları izin üzerinden doldur (taranmayan kareler)
        if len(t)<3:continue
        for a,b in zip(t[:-1],t[1:]):
            g=int(b[0]-a[0])
            for q in range(1,g):
                r=a+(b-a)*q/g;r[0]=a[0]+q;r[3]=min(a[3],b[3]);G.setdefault(int(r[0]),[]);G[int(r[0])]=list(G[int(r[0])])+[r];P[int(r[0]),round(float(r[1]),1),round(float(r[2]),1)]=None
        yeni=[]
        for a,b in zip(t[:-1],t[1:]):yeni+=[r for q in range(1,int(b[0]-a[0])) for r in G[int(a[0])+q] if P.get((int(r[0]),round(float(r[1]),1),round(float(r[2]),1)),0) is None]
        sk=float(np.mean([r[3] for r in t]));git=np.hypot(*np.ptp(np.array([r[1:3] for r in t]),0))/cap(t[0])
        for r in yeni:P[int(r[0]),round(float(r[1]),1),round(float(r[2]),1)]=(len(t)*ORAN,sk,git)
    for t in bit+T:
        sk=float(np.mean([r[3] for r in t]));git=np.hypot(*np.ptp(np.array([r[1:3] for r in t]),0))/cap(t[0])
        for r in t:P[int(r[0]),round(float(r[1]),1),round(float(r[2]),1)]=(len(t)*ORAN,sk,git)
    return P
def basta(B,n,u,v):
    b=B.get(n-n%2)
    if b is None:return 0
    x,y,w,h=b.T;ic=(u>x-.05*w)&(u<x+1.05*w)&(v>y-.06*h)&(v<y+h*1.03)
    if not ic.any():return 0
    r=(v-y[ic])/h[ic];return 2.6 if (r<.3).any() else (1.8 if (r<.75).any() else .35)
def takip(w,t,B,ses=True):
    G={};P={}
    for c in (1,2):
        q=temiz(c,w[c]);q=q[q[:,3]>.3];q=q[sabit(q,0)];G[c]=grup(q)
        kc=K[c].c*S
        def cap(r,c=c,kc=kc):
            g=yer(c,r[1:3])[0];kk=np.array([L-kc[0],W-kc[1]]) if c==1 else kc[:2];d=np.hypot(*(g-kk)) if np.isfinite(g).all() else 50;return max(K[c].f*.22/np.hypot(min(d,55),3.5),3)
        G[c+10]=cap;P[c]=iz_puani(G[c],cap)
    zam=collections.defaultdict(dict)
    for c in (1,2):
        for n in G[c]:zam[int(round(t[c](n)*FPS))].setdefault(c,n)
    D=[]  # düğüm: k, puan, gözlemler{c:(u,v,çap)}, yer, z
    def puan(c,r):
        n=int(r[0]);u,s,git=P[c][n,round(float(r[1]),1),round(float(r[2]),1)];p=np.clip(.5*r[3]+.5*s,.02,.97);a=np.log(p/(1-p))*.8
        a+=.9*min(u-1,8)/8 if u>1 else -.8;a+=.5 if git>3 and u>4 else (-.4 if git<1.2 and u>12 else 0);return a-basta(B[c],n,r[1],r[2])*.9
    for k in sorted(zam):
        g={c:np.asarray(G[c][n]) for c,n in zam[k].items()};ps={c:[puan(c,r) for r in g[c]] for c in g};es={1:set(),2:set()}
        if 1 in g and 2 in g:
            for x,y,z,d,i,j in ucgen(g[1],g[2],.45):
                a=ps[1][i]+ps[2][j]+1.6-d*1.5;a-=.8 if 1.3<z<2.0 else 0
                D.append((k,a,{1:g[1][i],2:g[2][j]},(x,y),max(z,0.)))
        for c in g:
            Y=yer(c,g[c][:,1:3])
            for i,r in enumerate(g[c]):
                y=Y[i];ic=np.isfinite(y).all() and -2.5<y[0]<L+2.5 and -1<y[1]<W+1
                D.append((k,ps[c][i]-(0 if ic else .7),{c:r},tuple(y) if ic else None,0.))
    D.sort(key=lambda q:q[0]);ks=[q[0] for q in D];N=len(D);en=np.zeros(N);ge=np.full(N,-1);ARA=45;ust=0.;usti=-1;eski=[]
    ptr=0
    for i,(k,a,o,y,z) in enumerate(D):
        while ptr<i and ks[ptr]<k-ARA:  # uzun boşluk: yeniden başlama bedeli
            if en[ptr]>ust:ust,usti=en[ptr],ptr
            ptr+=1
        b,bi=max(0.,ust-2.5),usti if ust>2.5 else -1
        for m in range(ptr,i):
            km,_,om,ym,zm=D[m]
            if km==k:break
            if en[m]<=b:continue
            dt=(k-km)/FPS;hz=None
            for c in o:
                if c in om:
                    cp=G[c+10](o[c]);h=np.hypot(*(o[c][1:3]-om[c][1:3]))/cp*.22;h=max(h-.15,0)/dt;hz=h if hz is None else max(hz,h)
            if hz is None:
                if y is None or ym is None:hz=20
                else:hz=max(np.hypot(y[0]-ym[0],y[1]-ym[1])-1.2,0)/dt
            if hz>32:continue
            q=en[m]-(hz/14)**2*.35-.02*(k-km-1)-(.15 if set(o)!=set(om) else 0)
            if q>b:b,bi=q,m
        en[i]=a+b;ge[i]=bi
    i=int(np.argmax(en));Y=[]
    while i>=0:Y.append(D[i]);i=ge[i]
    return Y[::-1]
if __name__=='__main__':  # top_takip.py bas son cikti.pkl  (ortak saat, sn)
    import pickle;ORAN=2
    bas,son,out=float(sys.argv[1]),float(sys.argv[2]),sys.argv[3];pts={c:np.loadtxt(f'{MK}/pts{c}.txt') for c in (1,2)};fa,fb,kir=np.loadtxt(f'{MK}/fark.txt')
    zm={1:pts[1]-np.where(pts[1]-fa<kir,fa,fb),2:pts[2]};w={};B={}
    for c in (1,2):
        q=np.load(f'{MK}/top{c}.npy');q=q[sabit2(c,q)];z=zm[c][np.minimum(q[:,0].astype(int),len(zm[c])-1)];w[c]=q[(z>=bas)&(z<son)];d=collections.defaultdict(list)
        for l in (x for f in ((['tam/kisi1.csv'] if c==1 else ['tam/kisi2a.csv','tam/kisi2b.csv']) if MK=='tam' else [f'{MK}/kisi{c}.csv']) for x in open(f)):
            h=l.split(',')
            if len(h)==6 and bas<=zm[c][min(int(h[0]),len(zm[c])-1)]<son and float(h[5])>.4:d[int(h[0])].append([float(v) for v in h[1:5]])
        B[c]={k:np.array(v) for k,v in d.items()}
    Y=takip(w,{c:(lambda n,c=c:zm[c][min(n,len(zm[c])-1)]) for c in (1,2)},B);pickle.dump(Y,open(out,'wb'));print(bas,len(Y),'kare, kapsam %',round(100*len(Y)/((son-bas)*FPS)),flush=True)
