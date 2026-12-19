"""İki kamerayı birleştirir. birlestir.py kam1.mp4 t1 kam2.mp4 t2 fark bas sure cikti_oneki
t1/t2: kesitlerin tam maçtaki başlangıç saniyesi (kendi kameralarında); fark: kam1 zamanı - kam2 zamanı."""
import sys,cv2,json,pickle,numpy as np,collections
sys.path.insert(0,'analiz');from saha import yukle
from ortam import MK,KAL,KISI,OZEL
from scipy.optimize import linear_sum_assignment as lsa
v1,t1,v2,t2,FARK,BAS,SURE,OUT=sys.argv[1],float(sys.argv[2]),sys.argv[3],float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7]),sys.argv[8]
K,LEN,WID,BD,BW=yukle();FPS=15;DT=1/FPS;N=int(SURE*FPS)
j=json.load(open(KAL));S=j['olcek']
from saha import Kamera
C1=np.array([LEN,WID])-Kamera(j['kam1']).c[:2]*S;C2=Kamera(j['kam2']).c[:2]*S;CAM={1:C1,2:C2}
def merge(B):
    B=sorted(B,key=lambda b:-b[4]);O=[]
    for b in B:
        ok=True
        for k in O:
            iw=min(b[0]+b[2],k[0]+k[2])-max(b[0],k[0]);ih=min(b[1]+b[3],k[1]+k[3])-max(b[1],k[1])
            if iw>0 and ih>0 and (iw*ih/min(b[2]*b[3],k[2]*k[3])>.65 or iw*ih/(b[2]*b[3]+k[2]*k[3]-iw*ih)>.4): ok=False;break
        if ok:O.append(b)
    return O
def kov(p,c): # yer belirsizliği: derinlikte d² ile, yanda d ile büyür
    d=p-CAM[c];r=np.hypot(*d);u=d/r;w=np.array([-u[1],u[0]]);sr=.2+4*r*r/(3.5*1200);sw=.15+4*r/1200
    return sr**2*np.outer(u,u)+sw**2*np.outer(w,w)
def tespit_hazir(c):  # tam maç: tespit_tam.py çıktısı, gerçek zaman damgalarıyla
    import glob
    A=np.concatenate([np.load(f) for f in sorted(glob.glob(f'{MK}/d{c}_*.npy'))]);pts=np.loadtxt(f'{MK}/pts{c}.txt');R=collections.defaultdict(list);en={}
    n=A[:,0].astype(int);t=pts[np.minimum(n,len(pts)-1)];fa,fb,kir=np.loadtxt(f'{MK}/fark.txt')
    if c==1:t=t-np.where(t-fa<kir,fa,fb)          # kayıtta tek bir saat atlaması var
    t=t-BAS;kk=np.floor(t*FPS+.25).astype(int)
    u,ix=np.unique(n,return_index=True)
    for a,k in zip(u,kk[ix]):en.setdefault(int(k),int(a))          # kareye denk gelen ilk görüntü
    for r,k in zip(A,kk):
        if not(0<=k<N) or en[int(k)]!=int(r[0]):continue
        p=r[1:3].astype(float);mn,yel=float(r[7]),float(r[8]);sari=0 if yel<=.4 else 2 if yel>1.5 else 1   # 1: soldaki, 2: sağdaki ayrı renkli kaleci
        R[int(k)].append(dict(n=int(r[0]),p=p,c=c,b=tuple(r[3:7]),col=(mn,yel),P=kov(p,c),cf=float(r[9]),sari=sari,r=0. if sari else float(np.clip((mn-145)/25,-1,1))))
    print('kamera',c,'kare başına',round(np.mean([len(R[k]) for k in range(N)]),1));return R
def tespit(vid,t0,c,csv):
    bg=cv2.imread(f'analiz/bos_saha{c}.png').astype(np.int16);by=collections.defaultdict(list)
    for l in np.loadtxt(csv,delimiter=','):by[int(l[0])].append(l[1:])
    cap=cv2.VideoCapture(vid);R=collections.defaultdict(list);n=0;off=(BAS+(FARK if c==1 else 0)-t0)
    while 1:
        ok,f=cap.read()
        if not ok:break
        k=int(round((n/30-off)*FPS))
        if n%2==0 and 0<=k<N:
            fg=np.abs(f.astype(np.int16)-bg).max(2)>30
            for x,y,w,h,cf in merge([b for b in by[n] if b[4]>.35]):
                X0,X1,Y0,Y1=int(max(x,0)),int(min(x+w,1919)),int(max(y,0)),int(min(y+h,1079));m=fg[Y0:Y1,X0:X1]
                if m.size==0 or m.mean()<.15:continue
                rows=np.where(m.sum(1)>=2)[0];ft=Y0+rows[-1]+1 if len(rows) else Y1
                if Y1-ft>.25*h:ft=Y1
                p=K[c][0]([[x+w/2,ft]])[0]
                if not(np.isfinite(p).all() and -.5<p[0]<LEN+.5 and -.5<p[1]<WID+.5):continue
                a,b=int(Y0+.18*h),int(Y0+.45*h);ic=slice(int(X0+.2*(X1-X0)),int(X0+.8*(X1-X0))+1);mm=fg[a:b,ic];px=f[a:b,ic][mm]
                if len(px)<10 or mm.mean()<.35:col=(140.,0)       # renk belirsiz
                else:
                    q=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_BGR2HSV).reshape(-1,3);col=(float(np.median(px.min(1))),np.mean((q[:,0]>18)&(q[:,0]<34)&(q[:,1]>140)))
                R[k].append(dict(p=p,c=c,b=(x,y,w,h),col=col,P=kov(p,c),cf=cf))
        n+=1
    for L in R.values():
        for d in L:mn,yel=d['col'];d['sari']=yel>.4;d['r']=0. if d['sari'] else float(np.clip((mn-145)/25,-1,1))
    print('kamera',c,'kare başına',round(np.mean([len(R[k]) for k in range(N)]),1));return R
D1,D2=(tespit_hazir(1),tespit_hazir(2)) if v1=='tam' else (tespit(v1,t1,1,'analiz/insan1.csv'),tespit(v2,t2,2,'analiz/insan2.csv'))
F=np.eye(4);F[0,2]=F[1,3]=DT;G=np.array([[DT**2/2,0],[0,DT**2/2],[DT,0],[0,DT]]);Q=G@G.T*9;Hm=np.eye(2,4)
class Iz:pass
KADRO={'sari':OZEL[0],'sari2':OZEL[1],'beyaz':KISI-OZEL[0],'koyu':KISI-OZEL[1]};YON={'beyaz':1,'koyu':-1,'sari':0,'sari2':0}
def tk_of(t):return ('sari2' if t.sari==2 else 'sari') if t.sari else ('beyaz' if t.r>0 else 'koyu')
SLOT=[];ADAY=[]   # SLOT: kadrodaki sabit oyuncular, ADAY: henüz onaylanmamış izler
def filt(t,d):
    Sg=t.P[:2,:2]+d['P'];Kg=t.P[:,:2]@np.linalg.inv(Sg);t.x=t.x+Kg@(d['p']-t.x[:2]);t.P=t.P-Kg@t.P[:2]
def ayni_kamera(a,b,k0):  # aynı karede aynı kamera ikisini ayrı ayrı gördü mü
    A={(k,d['c']) for k,d in a.m[-120:] if k>=k0};return sum((k,d['c']) in A for k,d in b.m[-120:] if k>=k0)
kopya=collections.Counter();birak=0
for k in range(N):
    for t in SLOT+ADAY:
        t.x=F@t.x
        if t.miss>6:t.x[2:]*=.93
        t.P=F@t.P@F.T+Q
        for q in (0,1):
            if t.P[q,q]>36:t.P*=36/t.P[q,q]
        t.g=False
    for D in (D1,D2):
        dd=D[k];T=SLOT+ADAY;kul=set()
        for grup in (SLOT,ADAY):      # önce kadro, kalan tespitler adaylara
            idx=[q for q in range(len(dd)) if q not in kul]
            if not grup or not idx:continue
            C=np.full((len(grup),len(idx)),99.)
            for i,t in enumerate(grup):
                if t.miss>FPS:continue       # kayıp oyuncu ancak aday üzerinden döner
                for jj,q in enumerate(idx):
                    d=dd[q];e=d['p']-t.x[:2];m=e@np.linalg.solve(t.P[:2,:2]+d['P'],e);pen=0
                    rr=YON[t.tk] if hasattr(t,'tk') else t.r
                    if d['sari']!=t.sari:pen=99
                    elif d['r']*rr<0:pen=99 if abs(d['r'])>.5 and abs(rr)>.4 else 3
                    if m+pen<10 and np.hypot(*e)<1.5+.25*t.miss+2.5*np.sqrt(d['P'].trace()/2):C[i,jj]=m+pen+np.hypot(*e)*.5
            I,J=lsa(C)
            for i,jj in zip(I,J):
                if C[i,jj]<99:
                    t,d=grup[i],dd[idx[jj]];filt(t,d);t.r=.95*t.r+.05*d['r'];t.n+=1;t.g=True;t.m.append((k,d));kul.add(idx[jj])
        for q,d in enumerate(dd):
            if q in kul:continue
            t=Iz();t.x=np.r_[d['p'],0,0];t.P=np.zeros((4,4));t.P[:2,:2]=d['P'];t.P[2:,2:]=np.eye(2)*4;t.r=.6*d['r'];t.sari=d['sari'];t.n=1;t.g=True;t.m=[(k,d)];t.miss=0;ADAY.append(t)
    for t in SLOT+ADAY:t.miss=0 if t.g else t.miss+1
    ADAY=[t for t in ADAY if t.miss<=5]
    # kopya kadro izleri: uzun süre üst üste ve hiçbir kamera ikisini birden görmüyor
    for i in range(len(SLOT)):
        for q in range(i+1,len(SLOT)):
            a,b=SLOT[i],SLOT[q]
            if a.tk==b.tk and a.miss<FPS and b.miss<FPS and np.hypot(*(a.x[:2]-b.x[:2]))<1.8:
                kopya[i,q]+=1
                if kopya[i,q]>FPS*1.5 and ayni_kamera(a,b,k-int(FPS*1.5))<3:
                    z=min((a,b),key=lambda t:sum(kk>k-30 for kk,_ in t.m));z.m=[w for w in z.m if w[0]<k-FPS*1.5];z.miss=FPS+1;kopya[i,q]=0;birak+=1
                    if not z.m:SLOT.remove(z);break
            else:kopya[i,q]=0
        else:continue
        break
    for t in sorted(ADAY,key=lambda t:-t.n):
        if t.n<8 or t.miss>0 or (not t.sari and abs(t.r)<.25):continue
        tk=tk_of(t);gez=np.ptp(np.array([d['p'] for _,d in t.m]),0).max()
        if t.x[0]>LEN-.8 and gez<1:continue        # kale arkasında oturan kişi
        yakin=[s for s in SLOT if s.miss<FPS and np.hypot(*(s.x[:2]-t.x[:2]))<1.5 and s.tk==tk]
        if yakin and ayni_kamera(yakin[0],t,t.m[0][0])<4:continue   # mevcut oyuncunun kopyası
        kay=[s for s in SLOT if s.tk==tk and s.miss>=5 and s.m]
        def mal(s):
            k0,_=s.m[-1];son=np.mean([d['p'] for kk,d in s.m[-6:]],0);ilk=np.mean([d['p'] for _,d in t.m[:6]],0);g=max((t.m[0][0]-k0)*DT,0);return np.hypot(*(son-ilk))-5.5*g-2.5,np.hypot(*(son-ilk))+.3*g
        uz=[s for s in kay if s.miss>FPS*2 and t.n>=15];kay=[s for s in kay if mal(s)[0]<0] or uz
        if not kay and t.n>=30 and sum(s.tk==tk for s in SLOT)>=KADRO[tk]:   # güçlü aday, zayıf (sahte) kadro izinin yerini alır
            son=lambda s:len({kk for kk,_ in s.m[-90:] if kk>k-30});z=[s for s in SLOT if s.tk==tk and s.m and son(s)<10];kay=sorted(z,key=son)[:1]
        if kay:
            s=min(kay,key=lambda s:mal(s)[1]);k0=t.m[0][0];s.m=[w for w in s.m if w[0]<k0]+t.m;s.x,s.P,s.miss,s.n=t.x,t.P,0,s.n+t.n;s.r=.5*s.r+.5*t.r;ADAY.remove(t)
        elif sum(s.tk==tk for s in SLOT)<KADRO[tk]:
            t.tk=tk;SLOT.append(t);ADAY.remove(t)
B=[t for t in SLOT if t.m];print('kadro',collections.Counter(t.tk for t in B),'ayıklanan kopya',birak)
def duzlestir(t): # Kalman + geriye düzleştirme
    by=collections.defaultdict(list);[by[k].append(d) for k,d in t.m];a,b=min(by),max(by);x=np.r_[by[a][0]['p'],0,0];P=np.diag([4,4,4,4.]);Q2=Q*(2.2/3)**2;xs=[];Ps=[];xp=[];Pp=[]
    for k in range(a,b+1):
        if k>a:x=F@x;P=F@P@F.T+Q2
        xp.append(x.copy());Pp.append(P.copy())
        for d in by.get(k,[]):
            Rk=d['P']*4;e=d['p']-x[:2];Sg=P[:2,:2]+Rk;m=e@np.linalg.solve(Sg,e)
            if m>9:Rk=Rk*m/9;Sg=P[:2,:2]+Rk
            Kg=P[:,:2]@np.linalg.inv(Sg);x=x+Kg@e;P=P-Kg@P[:2]
        xs.append(x.copy());Ps.append(P.copy())
    for i in range(len(xs)-2,-1,-1):
        A=Ps[i]@F.T@np.linalg.inv(Pp[i+1]);xs[i]=xs[i]+A@(xs[i+1]-xp[i+1]);Ps[i]=Ps[i]+A@(Ps[i+1]-Pp[i+1])@A.T
    return a,np.array(xs)
R=[]
for t in B:
    a,x=duzlestir(t);gk=np.array(sorted({k for k,_ in t.m}));ks=np.arange(a,a+len(x));bos=np.array([np.abs(gk-q).min() for q in ks])
    R.append(dict(m=[(k,d['c'],d.get('n',-1),*[float(q) for q in d['b']],d['cf'],float(d['p'][0]),float(d['p'][1])) for k,d in t.m],a=a,x=x,gorunur=bos<=12,tk=t.tk,kam=[len({k for k,d in t.m if d['c']==c}) for c in (1,2)],gor=len({k for k,_ in t.m})))
R.sort(key=lambda r:({'sari':0,'beyaz':1,'sari2':2,'koyu':3}[r['tk']],-len(r['x'])))
for i,r in enumerate(R):
    r['no']=i+1;v=np.hypot(*r['x'][:,2:].T)*r['gorunur'];r['mes']=float(v.sum()*DT);r['vmax']=float(np.percentile(v,99)*3.6)
    print(r['no'],r['tk'],'süre',round(len(r['x'])*DT,1),'görülme',r['gor'],'kam1/kam2',r['kam'],'mesafe',round(r['mes'],1),'m  en hızlı',round(r['vmax'],1),'km/s  ort x',round(r['x'][:,0].mean(),1))
c=np.zeros(N,int)
for r in R:c[r['a']:r['a']+len(r['x'])]+=r['gorunur']
print('anlık oyuncu: ort',c.mean().round(1),'medyan',np.median(c),'min/max',c.min(),c.max())
# iki kameranın uyumu ve kalan zaman farkı
num=den=0;E=[]
for t,r in [(t,next(r for r in R if r['gor']==len({k for k,_ in t.m}) and r['tk']==t.tk)) for t in B]:
    by=collections.defaultdict(dict);[by[k].__setitem__(d['c'],d) for k,d in t.m]
    for k,z in by.items():
        if len(z)==2 and k>=r['a']:
            v=r['x'][k-r['a'],2:];e=z[1]['p']-z[2]['p'];Wt=np.linalg.inv(z[1]['P']+z[2]['P']);num+=v@Wt@e;den+=v@Wt@v;E.append(np.hypot(*e))
print('iki kameranın konum farkı medyan',round(float(np.median(E)),2),'m, n=',len(E),' kalan zaman farkı',round(num/den,3),'sn')
pickle.dump(dict(R=R,N=N,LEN=LEN,WID=WID,BD=BD,BW=BW,off={1:BAS+FARK-t1,2:BAS-t2},vid={1:v1,2:v2},FPS=FPS),open(OUT+'.pkl','wb'))
# denetim: net renkli her tespitin yakınında aynı takımdan bir oyuncu var mı
from collections import Counter
say=Counter();acik=Counter()
for c,DD in ((1,D1),(2,D2)):
    for k in range(N):
        kul=set();L=[d for d in DD[k] if abs(d['r'])>.6 and d['cf']>.5];tk=[r for r in R if 0<=k-r['a']<len(r['x'])]
        if not L:continue
        C=np.array([[ (lambda e:min(e@np.linalg.solve(d['P']+np.eye(2)*.15,e),50))(d['p']-r['x'][k-r['a'],:2]) if YON[r['tk']]*d['r']>0 else 99 for r in tk] for d in L]);i,j=lsa(C)
        ok={a for a,b in zip(i,j) if C[a,b]<9}
        for a,d in enumerate(L):
            t='beyaz' if d['r']>0 else 'koyu';say[c,t,a in ok]+=1
            if a not in ok:acik[c,t,int(d['p'][0]//6)*6,int(d['p'][1]//6)*6,k//(FPS*10)*10]+=1
for c in (1,2):
    for t in ('beyaz','koyu'):print('kamera',c,t,'karşılığı olan tespit %',round(100*say[c,t,True]/(say[c,t,True]+say[c,t,False]),1),'n',say[c,t,True]+say[c,t,False])
print('en çok açıkta kalan (kamera,takım,x,y,saniye):',acik.most_common(12))
