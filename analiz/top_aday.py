"""Top adayları: çimene göre beyazlaşan küçük lekeler. top_aday.py video kamera(1|2) bos_saha.png cikti.npy [bas_kare son_kare]"""
import cv2,sys,json,numpy as np
sys.path.insert(0,'analiz');from saha import Kamera
vid,c,bgp,out=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4];a,b=(int(sys.argv[5]),int(sys.argv[6])) if len(sys.argv)>6 else (0,10**9)
j=json.load(open('analiz/kalibrasyon2.json'));S=j['olcek'];k=Kamera(j[f'kam{c}']);bg=cv2.imread(bgp);bm=bg.min(2).astype(np.int16);gz=cv2.imread(f'analiz/gurultu{c}.png',0).astype(np.int16);ES=np.maximum(34,2*gz+16)
# her 8 pikselde yere uzaklık -> beklenen top çapı
yy,xx=np.mgrid[4:1080:8,4:1920:8];g=k.yer(np.c_[xx.ravel(),yy.ravel()])*S;kc=k.c[:2]*S;d=np.hypot(*(g-kc).T);d=np.where(np.isfinite(d),d,60).clip(4,60).reshape(xx.shape);cap_=np.sqrt(d**2+3.5**2);cap_=k.f*.22/cap_
m=np.zeros((1080,1920),np.uint8);L,W=2*j['H'],1.
pts=[k.proj([(x,y,0)])[0] for x,y in [(0,0),(L,0)]+[(L,1),(0,1)]]
poly=np.array([[60,250],[420,0],[1920,0],[1920,1080],[420,1080],[60,620]]);cv2.fillPoly(m,[poly],1)
v=cv2.VideoCapture(vid);v.set(1,a) if a else None;n=a;O=[]
while n<b:
    ok,f=v.read()
    if not ok:break
    if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
    e=f.min(2).astype(np.int16)-bm;q=((e>ES)&(m>0)).astype(np.uint8);N,lb,st,ce=cv2.connectedComponentsWithStats(q,connectivity=8);R=[]
    for i in range(1,N):
        x,y,w,h,A=st[i]
        if A<5 or A>900:continue
        u,vv=ce[i];D=cap_[int(vv)//8,int(u)//8];al=A/(np.pi/4*D*D)
        if not .25<al<4.5 or max(w,h)>3.6*D+4 or min(w,h)>2.2*D+3 or A/(w*h)<.35:continue
        R.append((float(e[y:y+h,x:x+w][lb[y:y+h,x:x+w]==i].max()),u,vv,w,h,A,D))
    R.sort(reverse=True);O+=[(n,u,vv,w,h,A,D,s) for s,u,vv,w,h,A,D in R[:30]];n+=1
O=np.array(O,np.float32);np.save(out,O);print('kamera',c,'kare',n-a,'aday/kare',round(len(O)/(n-a),1))
