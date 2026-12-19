"""Tam maçta kişi tespitlerinin ayak noktası, forma rengi ve yeri. tespit_tam.py video kamera insan.csv cikti.pkl bas_kare son_kare"""
import sys,cv2,pickle,collections,numpy as np
sys.path.insert(0,'analiz');from saha import yukle;from ortam import MK
vid,c,csv,out,a,b=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]),int(sys.argv[6]);K,LEN,WID,BD,BW=yukle()
BG=[cv2.imread(f'{MK}/bos{c}_{i}.png').astype(np.int16) for i in range(4)];by=collections.defaultdict(list)
for l in open(csv):
    q=l.split(',')
    if len(q)==6 and a<=int(q[0])<b:by[int(q[0])].append([float(z) for z in q[1:]])
def merge(B):
    B=sorted(B,key=lambda b:-b[4]);O=[]
    for b in B:
        ok=True
        for k in O:
            iw=min(b[0]+b[2],k[0]+k[2])-max(b[0],k[0]);ih=min(b[1]+b[3],k[1]+k[3])-max(b[1],k[1])
            if iw>0 and ih>0 and (iw*ih/min(b[2]*b[3],k[2]*k[3])>.65 or iw*ih/(b[2]*b[3]+k[2]*k[3]-iw*ih)>.4):ok=False;break
        if ok:O.append(b)
    return O
cap=cv2.VideoCapture(vid);R=[];pts=np.loadtxt(f'{MK}/pts{c}.txt');CEY=len(pts)/4
if a:  # değişken kare aralığı: gerçek zaman damgasıyla doğru kareye git
    cap.set(1,max(int(round((pts[a]-pts[0])*30))-12,0));cap.grab();z=cap.get(0)/1000;g=int(np.argmin(np.abs(pts-z)));assert abs(pts[g]-z)<.012 and g<a,(g,a,z,pts[g])
    while g<a-1:cap.grab();g+=1
    z=cap.get(0)/1000;assert abs(pts[a-1]-z)<.012,(z,pts[a-1])
for n in range(a,b):
    if n%2:cap.grab();continue
    ok,f=cap.read()
    if not ok:break
    if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
    bg=BG[min(int(n//CEY),3)]
    for x,y,w,h,cf in merge([q for q in by[n] if q[4]>.35]):
        X0,X1,Y0,Y1=int(max(x,0)),int(min(x+w,1919)),int(max(y,0)),int(min(y+h,1079));F=f[Y0:Y1,X0:X1]
        if F.size==0:continue
        m=np.abs(F.astype(np.int16)-bg[Y0:Y1,X0:X1]).max(2)>30
        if m.mean()<.15:continue
        rows=np.where(m.sum(1)>=2)[0];ft=Y0+rows[-1]+1 if len(rows) else Y1
        if Y1-ft>.25*h:ft=Y1
        p=K[c][0]([[x+w/2,ft]])[0]
        if not(np.isfinite(p).all() and -.5<p[0]<LEN+.5 and -.5<p[1]<WID+.5):continue
        s0,s1=int(Y0+.18*h)-Y0,int(Y0+.45*h)-Y0;e0,e1=int(.2*(X1-X0)),int(.8*(X1-X0))+1;mm=m[s0:s1,e0:e1];px=F[s0:s1,e0:e1][mm]
        if len(px)<10 or mm.mean()<.35:col=(140.,0.,np.nan,np.nan,np.nan)
        else:
            q=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_BGR2HSV).reshape(-1,3);col=(float(np.median(px.min(1))),float(np.mean((q[:,0]>18)&(q[:,0]<34)&(q[:,1]>140))),*np.median(cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_BGR2LAB).reshape(-1,3),0).astype(float))
        R.append((n,float(p[0]),float(p[1]),x,y,w,h,col[0],col[1],cf,*col[2:]))
np.save(out,np.array(R,np.float32));print(c,a,len(R))
