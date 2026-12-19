"""Kaçan golleri (gol olmayan şutları) bulur -> mac.json'daki `sut` listesi.  sut_bul.py KLASOR [cikti.json]   (KLASOR: top_ele.py ile elenmiş topun yolu, top_yol.npz)
Topun kaleye hızlı gidişi, kale ağzında görülmesi ve kale çevresindeki ani hareket tek puanda toplanır; puanın tepe yaptığı anlardan şuta benzeyenler seçilir.
Kayıt: k şutun çekildiği kare; takim atan takım; atan numara; x,y çekenin yeri (dm); s sonuç: k kaleci kurtardı, d dışarı; b 1 ise net fırsat; p puan; kesin: videodan gözle bakıldı.
Seçicinin katsayıları ilk maçta gözle bakılan 340 andan öğrenildi. O maçta ayrı tutularak denendi: seçilenlerin yarıya yakını gerçek şut, gerçek şutların onda yedisi listede, çekeni dörtte üç doğru. Bu yüzden sitede onaya sunulur.
KLASOR'ün yanında sut/goz_listesi.txt varsa (gözle hazırlanmış liste) tahmin yerine o yazılır."""
import sys,json,os,numpy as np
sys.path[:0]=['analiz','arayuz'];from pas_bul import *
import gol_karar as GK
bx,by,bz=b[:,0],b[:,1],b[:,2];va=(b[:,3]>0)&np.isfinite(bx);KALE=((0,0.,-1),(1,L,1))   # kale 0'a koyu, kale 1'e beyaz atar
KLC={i for i,o in enumerate(m['oyuncu']) if o.get('eldiven',o.get('kaleci'))};ATAK={'koyu':0,'beyaz':1}
for t in ATAK:   # kalecisi belli olmayan takımda kendi kalesine en yakın duran
    U_=[i for i in range(P) if TK[i]==t]
    if not KLC&set(U_):KLC.add(min(U_,key=lambda i:np.nanmedian(np.abs(X[i,:,0]-KALE[1-ATAK[t]][1]))))
def yol():
    """topun kaleye doğru hareketleri: (kare, kale, hız, çizgiyi geçeceği yer, kaleye uzaklık)"""
    R=[];iy=np.where(va)[0]
    for k in iy:   # bir kaç kareye oturan düzgün gidiş
        a=np.arange(max(0,k-3),min(N,k+4));en=None
        for cm in(0,1,2):
            i=a[va[a]&((b[a,3]==3) if cm==0 else (b[a,7]==cm))]
            if len(i)<3 or i[-1]-i[0]<3:continue
            p,q=np.polyfit(i-k,bx[i],1),np.polyfit(i-k,by[i],1);h=np.hypot(np.polyval(p,i-k)-bx[i],np.polyval(q,i-k)-by[i]).mean()
            if en is None or h<en[0]:en=(h,p[0]*FPS,q[0]*FPS,p[1],q[1])
        if en is None or en[0]>.6 or np.hypot(en[1],en[2])>45:continue
        for kale,gx,s in KALE:
            if en[1]*s<6:continue
            t=(gx-en[3])*s/(en[1]*s);y=en[4]+en[2]*t
            if -.15<t<1.4 and abs(gx-en[3])<24 and abs(y-W/2)<4.5:R.append((k,kale,np.hypot(en[1],en[2]),y,abs(gx-en[3]),k))
    T=[]
    for n in(1,2,3):   # topun kısa süre kaybolduğu hızlı gidiş
        for i,j in zip(iy[:-n],iy[n:]):
            if not 2<=j-i<=9:continue
            dt=(j-i)/FPS;dx,dy=bx[j]-bx[i],by[j]-by[i];h=np.hypot(dx,dy)/dt
            for kale,gx,s in KALE:
                if dx*s/dt<5 or h>42 or abs(gx-bx[i])>24:continue
                t=(gx-bx[i])*s/(dx*s/dt);y=by[i]+dy/dt*t
                if t<1.6 and abs(y-W/2)<4.5 and (gx-bx[j])*s>-2.5:T.append((i,kale,h,y,abs(gx-bx[i]),j))
    return R,T
def anlar():
    R,T=yol();e=np.zeros((2,N));yk=np.zeros((2,N));fl=np.zeros((2,N));g=lambda h,y:min(h/12,2)*(1 if abs(y-W/2)<3.2 else .5)
    for i,q,h,y,_,j in T:e[q,i:j+1]=np.maximum(e[q,i:j+1],g(h,y))
    for k,q,h,y,_,_ in R:e[q,k]+=g(h,y)
    for q,gx,_ in KALE:yk[q]=va&(np.abs(bx-gx)<3.2)&(np.abs(by-W/2)<3.6)
    for q,a in enumerate(('sol','sag')):
        for r in GK.GU[a][1]:
            k=int((r[0]-2)*FPS)
            if 0<=k<N:fl[q,k]+=1
    O=[];bas=int(m['basla']);son=int(m.get('son') or N)
    for q in(0,1):
        c=np.convolve(e[q]+.35*yk[q]+.25*np.minimum(fl[q],3),np.ones(15),'same');c[:bas]=0
        while c.max()>1:
            k=int(c.argmax());O.append((k,q,float(c[k])));c[max(0,k-38):k+38]=0
    return sorted(O),R,T,yk,fl
def ceken(H,en,k,q,geri=40,ileri=6):
    """şutu çeken: topa en son dokunan hücumcu"""
    gx=KALE[q][1];z=None
    for i,a,e,n in H:
        if e<k-geri or a>k+ileri or ATAK[TK[i]]!=q or i in KLC:continue
        t=min(e,k+ileri);u=np.hypot(gx-X[i,t,0],W/2-X[i,t,1]);p=-(k-t)*.05+min(n,6)*.08-max(u-22,0)*.15-en[i,t]*.4
        if np.isfinite(p) and (z is None or p>z[0]):z=(float(p),i,int(t),float(u))
    return z
def olcum(o,R,T,yk,fl,H,en):
    k,q,p=o;gx=KALE[q][1];a=[r for r in R+T if r[1]==q and k-18<=r[0]<=k+14];s=slice(max(0,k-15),k+16);z=ceken(H,en,k,q);v=[r[2] for r in a] or [0]
    sv=[(min(e,k+6),n) for i,a_,e,n in H if k-30<=e and a_<=k+6 and ATAK[TK[i]]!=q and i not in KLC];kl=next(i for i in KLC if ATAK[TK[i]]!=q);i_=np.where(va[s])[0]+s.start
    dk=np.hypot(X[kl,i_,0]-bx[i_],X[kl,i_,1]-by[i_]) if len(i_) else np.array([9.]);ku=np.hypot(X[kl,k,0]-gx,X[kl,k,1]-W/2);hk=np.nanmax(np.hypot(*(X[kl,min(N-1,k+10)]-X[kl,max(0,k-5)])))
    yak=sum(np.hypot(X[i,k,0]-gx,X[i,k,1]-W/2)<14 for i in range(P) if ATAK[TK[i]]==q and i not in KLC)
    f=[p,np.percentile(v,80),max((r[4] for r in a),default=0),len(a),yk[q,s].sum(),min(fl[q,s].sum(),20),z[0] if z else -3,min(z[3],25) if z else 25,float(z is None),max((t for t,_ in sv),default=k-31)-(z[2] if z else k-31),np.nan_to_num(dk.min(),nan=9),np.nan_to_num(ku,nan=5),np.nan_to_num(hk),yak,np.mean([abs(r[3]-W/2) for r in a]) if a else 4.5,va[s].mean()]
    return np.array(f,float),z
def vuran(k,q,geri=40,mx=2.5):
    """şutu çeken ve vurduğu kare: kaleye giden topun en son yanından geçtiği hücumcu"""
    gx=KALE[q][1];z=None;hu=[i for i in range(P) if ATAK[TK[i]]==q and i not in KLC]
    for t in range(max(0,k-geri),min(N,k+4)):
        d=np.hypot(X[hu,t,0]-bx[t],X[hu,t,1]-by[t]) if va[t] else np.array([np.nan])
        if not np.isfinite(d).any():continue
        j=int(np.nanargmin(d))
        if d[j]>mx:continue
        u=np.hypot(gx-X[hu[j],t,0],W/2-X[hu[j],t,1]);p=-(k-t)*.05-d[j]*.8-max(u-22,0)*.15
        if z is None or p>z[0]:z=(float(p),hu[j],t,float(u))
    return z
KAT=[0.0288,0.00602,-0.00484,0.0324,0.0507,0.0081,0.0742,-0.0291,-0.158,-0.00263,-0.0316,-0.0156,0.0353,0.107,-0.0966,0.181,-0.2389]
def kayit(k,q,i,**o):
    r=dict(k=int(k),takim=('koyu','beyaz')[q],atan=None if i is None else NO[i],**o)
    if i is not None:
        t=next((t for d in range(16) for t in(k-d,k+d) if 0<=t<N and np.isfinite(X[i,t]).all()),None)
        if t is not None:r.update(x=int(round(10*float(X[i,t,0]))),y=int(round(10*float(X[i,t,1]))))
    return r
def gozden(y):
    """her satır: şut anı (dk:sn), kale, atan numara, sonuç, net fırsat, [?: emin değil]"""
    R=[]
    for l in open(y):
        a=l.split()
        if not a:continue
        dk,s=a[0].split(':');R.append(kayit(int(round((int(dk)*60+float(s)-m['t0'])*FPS)),int(a[1]),NO.index(int(a[2])),s=a[3],b=int(a[4]),p=100,**({} if a[5:]==['?'] else dict(kesin=True))))
    return R
def tahmin(es=.55):
    H,en=hazir();O,R,T,yk,fl=anlar();S=[]
    for o in O:
        f,_=olcum(o,R,T,yk,fl,H,en);p=1/(1+np.exp(-(np.dot(KAT[:-1],np.nan_to_num(f))+KAT[-1])))
        if p<es:continue
        k,q,_=o;z=vuran(k,q);a=[abs(r[3]-W/2) for r in R+T if r[1]==q and k-18<=r[0]<=k+14];dis=len(a)>0 and f[10]>2 and np.median(a)>2.6
        S.append(kayit(z[2] if z else k,q,z[1] if z else None,s='d' if dis else 'k',b=int(bool(z) and z[3]<8),p=int(100*p)))
    return S
def hazir():
    BX={c:kutular(c) for c in(1,2)};E,en=yakinlik(BX,.4);return sahip(E,en,hiz(),kirik(),1,3,1,1),en
if __name__=='__main__':
    g=os.path.join(os.path.dirname(D.rstrip('/')),'sut/goz_listesi.txt');S=sorted(gozden(g) if os.path.exists(g) else tahmin(),key=lambda r:r['k'])
    c=sys.argv[2] if len(sys.argv)>2 else VERI+'/mac.json';j=S
    if c.endswith('mac.json'):j=json.load(open(c));j['sut']=S
    json.dump(j,open(c+'.gecici','w'),ensure_ascii=False,separators=(',',':'));os.replace(c+'.gecici',c);print('şut',len(S),'gözle' if os.path.exists(g) else 'tahmin')
