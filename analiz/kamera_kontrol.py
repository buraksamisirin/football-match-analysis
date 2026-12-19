"""Yeni maçın kameraları tanıdığımız saha mı? Boş saha görüntüsünü kayıtlı sahalarla eşleştirir, kamera biraz kaymışsa ayarı çizgilerden yeniler
-> bos{c}_{i}.png ile kalibrasyon.json. Kameralar ters verilmişse çıktı: 'ters'. Saha tanınmazsa çıkış kodu 3."""
import sys,os,json,glob,cv2,numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,'analiz');from saha import Kamera;from ortam import MK,yaz
def esle(a,b):   # a: kayıtlı boş saha, b: yeni; a'daki noktanın b'deki yeri
    g=[cv2.cvtColor(x,6) for x in(a,b)];o=cv2.SIFT_create(6000);(k1,d1),(k2,d2)=[o.detectAndCompute(x,None) for x in g]
    if d1 is None or d2 is None or len(k1)<50 or len(k2)<50:return 0,None,None
    m=[p for p,q in cv2.BFMatcher().knnMatch(d1,d2,2) if p.distance<.75*q.distance]
    if len(m)<20:return len(m),None,None
    A,B=[np.float32([k[getattr(p,i)].pt for p in m]) for k,i in((k1,'queryIdx'),(k2,'trainIdx'))];H,ic=cv2.findHomography(A,B,cv2.RANSAC,5)
    if H is None:return 0,None,None
    ic=ic.ravel()>0;return int(ic.sum()),A[ic],B[ic]
Y={c:cv2.imread(f'{MK}/bos{c}_1.png') for c in(1,2)};en=None
for s in sorted(glob.glob('sahalar/*/saha.json')):
    d=os.path.dirname(s);Z={c:cv2.imread(f'{d}/bos{c}.png') for c in(1,2)}
    for ters in(False,True):
        E={c:esle(Z[c],Y[3-c if ters else c]) for c in(1,2)};p=min(E[c][0] for c in E);print(d,'ters' if ters else 'düz',{c:E[c][0] for c in E},flush=True)
        if en is None or p>en[0]:en=(p,d,ters,E)
if en is None or en[0]<250:print('SAHA TANINMADI');sys.exit(3)
p,d,ters,E=en
if ters:print('ters');sys.exit(4)
j=json.load(open(f'{d}/kalibrasyon.json'));S=j['olcek']
for c in(1,2):
    q=np.array(j[f'kam{c}'],float);_,A,B=E[c];kay=float(np.median(np.hypot(*(B-A).T)));k=Kamera(q)
    if kay>1.2:   # kamera oynamış: aynı noktaların yeni yerine göre yalnızca yönünü ve yerini düzelt
        X=k.yer(A);m=np.isfinite(X).all(1)&(X[:,0]>-.3)&(X[:,0]<2*j['H']+.3)&(X[:,1]>-.3)&(X[:,1]<1.3);f=lambda v:np.nan_to_num((Kamera(np.r_[q[:3],v]).proj(np.c_[X[m],np.zeros(m.sum())])-B[m]).ravel(),nan=1e3)
        if m.sum()<25:print('SAHA TANINMADI');sys.exit(3)
        r=least_squares(f,q[3:],loss='soft_l1',x_scale='jac');q=np.r_[q[:3],r.x];h=float(np.median(np.hypot(*f(r.x).reshape(-1,2).T)));print('kamera',c,'kaymış',round(kay,1),'px, düzeltme sonrası hata',round(h,2))
        if h>4:print('SAHA TANINMADI');sys.exit(3)
    else:print('kamera',c,'yerinde, kayma',round(kay,2),'px')
    j[f'kam{c}']=q.tolist()
json.dump(j,open(f'{MK}/kalibrasyon.json','w'));yaz(saha=d,sahaAdi=json.load(open(f'{d}/saha.json'))['ad'])
