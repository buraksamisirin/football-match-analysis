"""Her oyuncudan saniyede bir temiz görüntü: kirp_oyuncu.py kamera parca toplam cikti"""
import sys,cv2,pickle,collections,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,video
c,pa,top,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4];Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));R=Z['R'];pts=np.loadtxt(f'{MK}/pts{c}.txt')
kare=collections.defaultdict(list)
for i,r in enumerate(R):
    for m in r['m']:
        if m[1]==c:kare[m[2]].append((i,m[0],*m[3:8]))   # slot,k,x,y,w,h,cf
sec=collections.defaultdict(lambda:None)
for n,L in kare.items():
    for q in L:
        i,k,x,y,w,h,cf=q;ort=0
        for z in L:
            if z[0]!=i:ort=max(ort,max(0,min(x+w,z[2]+z[4])-max(x,z[2]))*max(0,min(y+h,z[3]+z[5])-max(y,z[3]))/(w*h))
        if ort>.12 or x<2 or x+w>1918 or y<2 or h<34 or w/h>.95:continue
        p=cf+.15*min(h/200,1)-ort;a=(i,k//15)
        if sec[a] is None or p>sec[a][0]:sec[a]=(p,n,q)
al=collections.defaultdict(list);ns=sorted({v[1] for v in sec.values()});lo,hi=int(len(pts)*pa/top),int(len(pts)*(pa+1)/top)
for v in sec.values():
    if lo<=v[1]<hi:al[v[1]].append(v[2])
v=cv2.VideoCapture(video(c));g=-1
if lo:
    v.set(1,max(int(round((pts[lo]-pts[0])*30))-12,0));v.grab();g=int(np.argmin(np.abs(pts-v.get(0)/1000)));assert g<lo
X=[];M=[]
while g<hi-1:
    if not v.grab():break
    g+=1
    if g not in al:continue
    _,f=v.retrieve();s=f.shape[1]/1920
    for i,k,x,y,w,h,cf in al[g]:
        W=max(w,h*.5)*1.08;cx=x+w/2;x0,x1,y0,y1=[int(round(q*s)) for q in (cx-W/2,cx+W/2,y-.02*h,y+1.02*h)];x0,y0=max(x0,0),max(y0,0);p=f[y0:y1,x0:x1]
        if p.size:X.append(cv2.resize(p,(64,128),interpolation=cv2.INTER_AREA if p.shape[0]>128 else cv2.INTER_LINEAR));M.append((i,k,c,h,cf,g))
np.savez(out,X=np.array(X,np.uint8),M=np.array(M,np.float32));print(c,pa,len(X))
