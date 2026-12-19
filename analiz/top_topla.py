"""Tek başına çimde giden topları toplar: top_topla.py video kamera bos.png cikti.npz bas_kare adet"""
import cv2,sys,os,collections,numpy as np,subprocess
sys.path.insert(0,'analiz');from top_etiket import zincir,yalniz
vid,c,bgp,out,a,n=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]),int(sys.argv[6])
tmp=out+'.aday.npy';env=sys.argv[0].replace('top_topla','top_aday')
subprocess.run([sys.executable,env,vid,str(c),bgp,tmp,str(a),str(a+n)],check=True,stdout=subprocess.DEVNULL)
A=np.load(tmp);os.remove(tmp);Z=[t for t in zincir(A,{}) if len(t)>=10 and np.hypot(*np.ptp(t[:,1:3],0))>2.5*np.median(t[:,6]) and len(t)/(t[-1,0]-t[0,0]+1)>.75]
def duz(t):
    x=t[:,0]-t[0,0];q=np.polyfit(x,t[:,1:3],min(3,len(t)//4));e=t[:,1:3]-np.stack([np.polyval(q[:,i],x) for i in (0,1)],1);return np.median(np.hypot(*e.T))/np.median(t[:,6])
Z=[t for t in Z if duz(t)<.8];I=collections.defaultdict(list);[I[int(r[0])].append((k,r)) for k,t in enumerate(Z) for r in t]
bg=cv2.imread(bgp).astype(np.int16);v=cv2.VideoCapture(vid);v.set(1,a);E=[];i=a
while i<a+n:
    ok,f=v.read()
    if not ok:break
    if i in I:
        if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
        for k,r in I[i]:
            hf,cim=yalniz(f,bg,r)
            if hf<=.04 and cim:E.append((i,k,*r[1:8]))
    i+=1
E=np.array(E,np.float32).reshape(-1,9)
if len(E):  # en az 5 temiz karesi olan izler
    u,s=np.unique(E[:,1],return_counts=True);E=E[np.isin(E[:,1],u[s>=5])]
np.save(out,E);print(c,a,len(E),len(np.unique(E[:,1])) if len(E) else 0)
