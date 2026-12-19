"""Takımları ve ayrı renkli kalecileri bulur; tespitlerdeki renk sütunlarını ortak ölçeğe yazar:
7: 145'in üstü = kalesi solda olan takım, altı = kalesi sağda olan; 8: 1/2 = soldaki/sağdaki ayrı renkli kaleci. Ham tespitler h{c}.npy içinde kalır.
Kaleci renginden değil yerinden tanınır; takımlar saha içindeki oyunculardan ayrılır, farklı giyinen oyuncu kişi sayısını dengeleyen takıma verilir."""
import sys,glob,itertools,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,yaz
from saha import yukle
from scipy.cluster.vq import kmeans2
_,L,W,_,_=yukle();H={c:np.concatenate([np.load(f) for f in sorted(glob.glob(f'{MK}/ham{c}_*.npy'))]) for c in(1,2)}
oz=lambda a:np.c_[a[:,10]*.55,a[:,11]-128,a[:,12]-128].astype(float)   # ışık farkı renkten az saysın
iyi={c:(H[c][:,9]>.6)&np.isfinite(H[c][:,10])&(H[c][:,6]>55) for c in H};Z={c:oz(H[c]) for c in H}
X=np.concatenate([Z[c][iyi[c]] for c in(1,2)]);T=np.concatenate([H[c][iyi[c]] for c in(1,2)]);kam=np.concatenate([np.full(iyi[c].sum(),c) for c in(1,2)])
rng=np.random.default_rng(0);q=rng.choice(len(X),min(40000,len(X)),replace=False)
def kume(k,t):np.random.seed(t);M,et=kmeans2(X[q],k,minit='++',iter=60);M=M[np.isfinite(M).all(1)];return ((X[q][:,None]-M[None])**2).sum(2).min(1).mean(),M
M=min((kume(8,t) for t in range(6)),key=lambda v:v[0])[1];et=((X[:,None]-M[None])**2).sum(2).argmin(1);n=len(M)
gr=T[:,0].astype(np.int64)*2+kam;x,y=T[:,1],T[:,2];ORTA=(x>7)&(x<L-7);pay=np.bincount(et[ORTA],minlength=n)/ORTA.sum()   # saha içi payları
# kaleci: kale önündeki en derin kişi; rengi orada en çok görülen küme(ler)
def kaleci(s):
    d=x if s==0 else L-x;i=np.where((d<5)&(np.abs(y-W/2)<4))[0];i=i[np.lexsort((d[i],gr[i]))];i=i[np.r_[True,np.diff(gr[i])>0]] if len(i) else i
    if len(i)<200:return [],0
    b=np.bincount(et[i],minlength=n)/len(i);m=int(b.argmax());K=[m]+[k for k in range(n) if k!=m and b[k]>.08 and ((M[k]-M[m])**2).sum()<26**2];return K,float(b[K].sum())
KL=[kaleci(0),kaleci(1)]
# takımlar: her görüntüde benzer sayıda kişi, toplamda da eşit görünme
u,ix=np.unique(gr[ORTA],return_inverse=True);C=np.zeros((len(u),n));np.add.at(C,(ix,et[ORTA]),1);C=C[C.sum(1)>=5];C=C[::max(len(C)//4000,1)];en=None;P=[]
def dag(S):w=pay[S]+1e-9;m=(M[S]*w[:,None]).sum(0)/w.sum();return float((w*((M[S]-m)**2).sum(1)).sum()/w.sum()),m
kucuk=pay<.012
for S in itertools.product((0,1,2),repeat=n):
    S=np.array(S);a,b,o=[np.where(S==v)[0] for v in(0,1,2)]
    if not len(a) or not len(b) or a[0]>b[0] or pay[o].sum()>.05 or (S[kucuk]!=2).any():continue
    A,B=C[:,a].sum(1),C[:,b].sum(1);den=np.mean(np.abs(A-B)/np.maximum(A+B,1));(va,ma),(vb,mb)=dag(a),dag(b);ay=((ma-mb)**2).sum()/(va+vb+60);or_=abs(np.log(pay[a].sum()/pay[b].sum()))
    # iki takım arasında birbirine çok benzeyen iki küme ayrı düşmesin
    ic=min((((M[i]-M[j])**2).sum()**.5 for i in a for j in b if pay[i]>.02 and pay[j]>.02),default=99)
    P.append((2*den-.06*np.log1p(ay)+1.5*pay[o].sum()+.45*or_+.012*max(0,16-ic),tuple(a),tuple(b),tuple(o),den,ay,or_))
P.sort(key=lambda v:v[0])
if not P:print('TAKIM RENGİ AYRILAMADI');sys.exit(3)
_,a,b,o,den,ay,or_=P[0];tk0=lambda v:{k:(0 if k in v[1] else 1 if k in v[2] else 2) for k in range(n) if pay[k]>.05}
YAK=[v for v in P[1:60] if v[0]-P[0][0]<.02 and tk0(v)!=tk0(P[0]) and tk0(v)!={k:(q if q==2 else 1-q) for k,q in tk0(P[0]).items()}]   # neredeyse aynı derecede iyi başka bölüşüm
a,b,o=[np.array(v,int) for v in(a,b,o)]
xo=lambda s:float(x[ORTA&np.isin(et,s)].mean());t=T[:,0];dl=np.linspace(t.min(),t.max()+1,9);fk=[]
for i in range(8):m=ORTA&(t>=dl[i])&(t<dl[i+1]);fk.append(float(x[m&np.isin(et,a)].mean()-x[m&np.isin(et,b)].mean()))
if xo(a)>xo(b):a,b=b,a;fk=[-f for f in fk]
yon=sum(f>2 for f in fk)>=2
# ayrı renkli kaleci: kendi takımının renginde değilse
OZ=[0,0]
for s,tk in((0,a),(1,b)):
    K,g=KL[s]
    if K and g>.5 and pay[[k for k in K if k in tk]].sum()<.02 and K[0] not in tk:OZ[s]=1
print('küme',[(i,[round(float(v)) for v in M[i]],round(float(pay[i]),3)) for i in range(n)]);print('denge',round(den,2),'ayrım',round(ay,1),'pay oranı',round(or_,2),'sol',a,'sağ',b,'diğer',o,'kaleci kümeleri',KL,'özel',OZ,'ort x farkı',np.round(fk,1))
for v in P[1:4]:print('   ikinci seçenek',np.round(v[0]-P[0][0],3),v[1:4],np.round(v[4:],2))
def ad(s):
    m0=M[s[np.argmax(pay[s])]];yk=s[((M[s]-m0)**2).sum(1)<24**2]        # takımın çoğunun giydiği renk; tek kişilik fark adı değiştirmez
    cok=pay[yk].sum()/pay[s].sum()>.6;s=yk if cok else s;v,m=dag(s);l,A,B=m[0]/.55,m[1],m[2];kr=np.hypot(A,B);h=np.degrees(np.arctan2(B,A))%360;r=cv2.cvtColor(np.uint8([[[np.clip(l,0,255),np.clip(A+128,0,255),np.clip(B+128,0,255)]]]),cv2.COLOR_LAB2RGB)[0,0]
    if not cok:return 'Karışık',l,r
    if 225<h<315 and kr>=13 and l<62:return 'Lacivert',l,r
    if kr<16 or l<52:return('Beyaz' if l>150 else 'Koyu' if l<115 else 'Gri'),l,r
    return('Kırmızı' if h<48 or h>=345 else 'Turuncu' if h<72 else 'Sarı' if h<122 else 'Yeşil' if h<190 else 'Mavi' if h<300 else 'Mor'),l,r
(na,la,ra),(nb,lb,rb)=ad(a),ad(b)
if na==nb:na,nb=(('Açık','Koyu') if la>lb else ('Koyu','Açık'))
for c in(1,2):
    r=H[c].copy();ok=np.isfinite(r[:,10]);d=np.sqrt(((np.nan_to_num(Z[c])[:,None]-M[None])**2).sum(2));da,db=d[:,a].min(1),d[:,b].min(1);s=np.clip((db-da)/(db+da+1e-6)*3,-1,1);yk=d.argmin(1);cls=np.zeros(len(r))
    for v in(0,1):
        if not OZ[v]:continue
        K=KL[v][0];dr=r[:,1] if v==0 else L-r[:,1];m=ok&np.isin(yk,K)
        if not np.isin(K,np.r_[a,b]).any():m&=dr<L*.45            # rengi kimsede yok: yarı sahada her yerde odur
        else:                                                     # rakiple aynı renk: yalnızca kale önündeki en derin kişi
            i=np.where(m&(dr<9)&(np.abs(r[:,2]-W/2)<6))[0];i=i[np.lexsort((dr[i],r[i,0]))];i=i[np.r_[True,np.diff(r[i,0])>0]] if len(i) else i;m=np.zeros(len(r),bool);m[i]=True
        cls[m]=1+v
    r[:,7]=np.where(ok,145+25*s,145);r[:,8]=cls;np.save(f'{MK}/d{c}_00.npy',r[:,:10].astype(np.float32))
yaz(ozel=OZ,takim=[dict(ad=na,renk=[int(v) for v in ra]),dict(ad=nb,renk=[int(v) for v in rb])],kaleDegisti=bool(yon),ayrim=round(float(ay),1),payOrani=round(float(or_),2),formaBelirsiz=bool(YAK or or_>.155))
print(na,ra,nb,rb,'özel kaleci',OZ,'BELİRSİZ' if YAK or or_>.155 else '','kale değişti' if yon else '')
