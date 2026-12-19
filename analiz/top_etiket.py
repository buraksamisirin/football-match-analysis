"""Kendi kendine etiketleme: oyuncu kutusu dışında düzgün giden lekeler = top, oyuncu üstündekiler = değil."""
import cv2,sys,numpy as np,collections
def kutular(csv):
    B=collections.defaultdict(list)
    for l in np.loadtxt(csv,delimiter=','):
        if l[5]>.4:B[int(l[0])].append(l[1:5])
    return {k:np.array(v) for k,v in B.items()}
def kutuda(B,n,u,v,ic=0.):  # kutunun içinde mi; ic>0 kutuyu daraltır, <0 genişletir
    b=B.get(n-n%2)
    if b is None:return False
    x,y,w,h=b.T;return bool(((u>x+ic*w)&(u<x+w-ic*w)&(v>y+ic*h*.3)&(v<y+h-ic*h*.3)).any())
def zincir(A,B):
    F=collections.defaultdict(list)
    for r in A:
        if not kutuda(B,int(r[0]),r[1],r[2],-.08):F[int(r[0])].append(r)
    T=[];bit=[]
    for n in range(int(A[0,0]),int(A[-1,0])+1):
        kul=set()
        for t in sorted(T,key=lambda t:-len(t)):
            s=t[-1];g=n-s[0];v=((s[1:3]-t[-4][1:3])/(s[0]-t[-4][0]) if len(t)>3 else np.zeros(2));p=s[1:3]+v*g;m=None
            for i,r in enumerate(F[n]):
                if i in kul:continue
                d=np.hypot(*(r[1:3]-p));lim=(3.5*r[6] if len(t)<4 else 1.5*r[6]+.35*np.hypot(*v))
                if d<lim and (m is None or d<m[0]):m=(d,i)
            if m:t.append(F[n][m[1]]);kul.add(m[1])
        T+=[[r] for i,r in enumerate(F[n]) if i not in kul]
        bit+=[t for t in T if n-t[-1][0]>3];T=[t for t in T if n-t[-1][0]<=3]
    return [np.array(t) for t in bit+T]
def yalniz(f,bg,r):  # lekenin çevresindeki halkada hareketli piksel oranı ve zeminin çimen olması
    u,v,w,h,D=r[1],r[2],r[3],r[4],r[6];a=max(w,h)/2+2;R=int(a+1.6*D+3);x0,y0=int(u)-R,int(v)-R
    if x0<0 or y0<0 or x0+2*R>=1920 or y0+2*R>=1080:return 1.,False
    F=f[y0:y0+2*R,x0:x0+2*R].astype(np.int16);G=bg[y0:y0+2*R,x0:x0+2*R];yy,xx=np.mgrid[:2*R,:2*R];hal=np.hypot(xx-(u-x0),yy-(v-y0))>a
    fg=np.abs(F-G).max(2)>30;g=G[hal].reshape(-1,3);return float(fg[hal].mean()),bool(((g[:,1]-g[:,0]>18)&(g[:,1]>60)).mean()>.8)
def kes(f,u,v,D):  # topun 4 katı genişlikte pencere, 32x32
    h=2.2*D;return cv2.warpAffine(f,np.float32([[16/h,0,16-u*16/h],[0,16/h,16-v*16/h]]),(32,32),flags=cv2.INTER_AREA if h>16 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
if __name__=='__main__':
    cikti=sys.argv[1];X=[];Y=[];KN=[]
    for c,vid,ad,csv in (a.split(',') for a in sys.argv[2:]):
        A=np.load(ad);B=kutular(csv);Z=[t for t in zincir(A,B) if len(t)>=10 and np.hypot(*np.ptp(t[:,1:3],0))>2.5*np.median(t[:,6]) and len(t)/(t[-1,0]-t[0,0]+1)>.75]
        # pürüzsüzlük
        def duz(t):
            q=np.polyfit(t[:,0]-t[0,0],t[:,1:3],min(3,len(t)//4));e=t[:,1:3]-np.stack([np.polyval(q[:,i],t[:,0]-t[0,0]) for i in (0,1)],1);return np.median(np.hypot(*e.T))/np.median(t[:,6])
        Z=[t for t in Z if duz(t)<.8];P=np.concatenate(Z) if Z else np.zeros((0,8));print('kamera',c,'zincir',len(Z),'top örneği',len(P))
        rng=np.random.default_rng(0);Neg=A[[kutuda(B,int(r[0]),r[1],r[2],.12) for r in A]];Neg=Neg[rng.permutation(len(Neg))[:max(6*len(P),3000)]]
        I=collections.defaultdict(list);[I[int(r[0])].append((r,1)) for r in P];[I[int(r[0])].append((r,0)) for r in Neg]
        V=cv2.VideoCapture(vid);n=0;bg=cv2.imread(f'analiz/bos_saha{c}.png').astype(np.int16);say=0
        while 1:
            ok,f=V.read()
            if not ok:break
            if n in I:
                if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
                for r,y in I[n]:
                    if y:
                        hf,cim=yalniz(f,bg,r)
                        if hf>.04 or not cim:continue
                        say+=1
                    X.append(kes(f,r[1],r[2],r[6]));Y.append(y);KN.append((int(c),n))
            n+=1
        print('temiz top örneği',say)
    X=np.array(X);Y=np.array(Y);np.savez(cikti,X=X,Y=Y,KN=np.array(KN));print(X.shape,Y.mean())
    i=np.random.default_rng(1);P=X[Y==1];Q=X[Y==0];o=[np.hstack(list(G[i.permutation(len(G))[:30]])) for G in (P,P,P,P,P,Q,Q,Q) if len(G)>=30];cv2.imwrite(cikti.replace('.npz','.png'),cv2.resize(np.vstack(o),None,fx=1.6,fy=1.6,interpolation=cv2.INTER_NEAREST))
