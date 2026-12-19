"""Top adaylarını eler: gerçekten top mu, yoksa ayakkabı, kafa, el mi.
  top_ele.py kes KLASOR kamera parca toplam      her adayın küçük görüntüsünü keser (o kare renkli, 2 kare öncesi ve sonrası gri)
  top_ele.py egit KLASOR cikti.pth               etiketi maçın kendisinden çıkarır: top kesin bir yerdeyken aynı karedeki öbür adaylar top değildir
  top_ele.py puanla KLASOR model.pth cikti_klasor   top1.npy/top2.npy'yi yeni skorla yazar"""
import sys,os,glob,collections,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,BILGI,video;from top_takip import yer,K,S,L,W
IS,D=sys.argv[1:3];B=32
def cap(c,uv):   # topun beklenen çapı (piksel)
    g=yer(c,uv);kc=K[c].c*S;k=np.array([L-kc[0],W-kc[1]]) if c==1 else kc[:2];d=np.hypot(*(g-k).T);return np.clip(K[c].f*.22/np.hypot(np.minimum(np.nan_to_num(d,nan=50),55),3.5),5,60)
def kes(c,pa,top):
    q=np.load(f'{MK}/top{c}.npy');pts=np.loadtxt(f'{MK}/pts{c}.txt');F=np.unique(q[:,0].astype(int));a,b=F[len(F)*pa//top],F[min(len(F)*(pa+1)//top,len(F)-1)]+(pa==top-1);ix=np.where((q[:,0]>=a)&(q[:,0]<b))[0];ix=ix[np.argsort(q[ix,0],kind='stable')];cp=cap(c,q[ix,1:3]);gr=collections.defaultdict(list)
    for j,i in enumerate(ix):gr[int(q[i,0])].append(j)
    X=np.zeros((len(ix),B,B,5),np.uint8);v=cv2.VideoCapture(video(c));g=-1
    if a>60:
        v.set(1,a-50);v.grab();g=int(np.argmin(np.abs(pts-pts[0]-v.get(0)/1000)))
        if g>a-3:v=cv2.VideoCapture(video(c));g=-1
    buf={}
    def isle(n):
        f=buf.get(n)
        if f is None:return
        for j in gr[n]:
            s=f.shape[1]/1920;w=max(cp[j]*5,24)*s;u,t=q[ix[j],1]*s,q[ix[j],2]*s;A=np.float32([[B/w,0,B/2-u*B/w],[0,B/w,B/2-t*B/w]]);fl=cv2.INTER_AREA if w>B*1.5 else cv2.INTER_LINEAR;al=lambda z:cv2.warpAffine(z,A,(B,B),flags=fl,borderMode=cv2.BORDER_REPLICATE);X[j,:,:,:3]=al(f)
            for e,d in((3,-2),(4,2)):X[j,:,:,e]=cv2.cvtColor(al(buf.get(n+d,f)),cv2.COLOR_BGR2GRAY)
    while g<b+2:
        if not v.grab():break
        g+=1
        if g<a-3:continue
        buf[g]=v.retrieve()[1];buf.pop(g-5,None)
        if g-2 in gr:isle(g-2)
    for n in(g-1,g):
        if n in gr and n in buf:isle(n)
    np.savez(f'{D}/t{c}_{pa}.npz',X=X,ix=ix,cp=cp);print(c,pa,len(ix),flush=True)
def etiket(c):
    """1: kesin top, 0: kesin değil, -1: bilinmiyor"""
    q=np.load(f'{MK}/top{c}.npy');cp=cap(c,q[:,1:3]);e=np.full(len(q),-1);gr=collections.defaultdict(list);[gr[int(n)].append(i) for i,n in enumerate(q[:,0])];F=sorted(gr);ank=[]
    for n in F:   # çapa: tek başına çok yüksek skor
        l=sorted(gr[n],key=lambda i:-q[i,3])
        if q[l[0],3]>.75 and (len(l)<2 or q[l[1],3]<.6 or np.hypot(*(q[l[1],1:3]-q[l[0],1:3]))<cp[l[0]]):ank.append((n,l[0]))
    iyi=[]   # çapa, yakın zamandaki başka çapalarla uyumlu ve yeri sabit değil
    for j,(n,i) in enumerate(ank):
        s=0;T=[]
        for z in range(max(0,j-8),min(len(ank),j+9)):
            m,k=ank[z]
            if z==j or abs(m-n)>18:continue
            T.append(np.hypot(*(q[k,1:3]-q[i,1:3]))/cp[i]);s+=T[-1]<abs(m-n)*4.5+.5
        if T and s>=.8*len(T) and s>=3:iyi.append((n,i))
    h=collections.Counter((int(q[i,1]//8),int(q[i,2]//8),n//1800) for n,i in iyi);sb=collections.Counter(a[:2] for a in h);iyi=[(n,i) for n,i in iyi if sb[int(q[i,1]//8),int(q[i,2]//8)]<6]
    for (n,i),(m,k) in zip(iyi[:-1],iyi[1:]):
        uz=np.hypot(*(q[k,1:3]-q[i,1:3]))/cp[i]
        for t in([n] if m-n>9 or uz>(m-n)*4.5+1 else [f for f in range(n,m) if f in gr]):
            p=q[i,1:3]+(q[k,1:3]-q[i,1:3])*(t-n)/(m-n) if t>n else q[i,1:3]
            for z in gr[t]:
                d=np.hypot(*(q[z,1:3]-p))/cp[i];e[z]=1 if d<(.6 if t==n else .9) else (0 if d>3+(t>n)*uz*.3 else -1)
    return q,e
def ag():
    import torch.nn as nn
    k=lambda a,b,s=1:nn.Sequential(nn.Conv2d(a,b,3,s,1,bias=False),nn.BatchNorm2d(b),nn.ReLU())
    return nn.Sequential(k(7,32),k(32,32),k(32,64,2),k(64,64),k(64,96,2),k(96,96),k(96,128,2),nn.AdaptiveAvgPool2d(1),nn.Flatten(),nn.Dropout(.3),nn.Linear(128,1))
def giris(x,q,cp):   # kanallar: renk, gri farklar, beklenen çap, aranan bulucunun skoru
    import torch
    x=torch.from_numpy(x).to('mps').float().div_(255).permute(0,3,1,2);g=x[:,:3].mean(1,keepdim=True);n=len(x);o=lambda v:torch.tensor(v,dtype=torch.float32,device='mps').view(n,1,1,1).expand(n,1,B,B);return torch.cat([x[:,:3]-.45,x[:,3:]-g,o(np.log(cp/12)),o(q[:,3]-.5)],1)
def oku(c):
    X=ix=None;Z=[np.load(f) for f in sorted(glob.glob(f'{D}/t{c}_*.npz'))];return np.concatenate([z['X'] for z in Z]),np.concatenate([z['ix'] for z in Z]),np.concatenate([z['cp'] for z in Z])
def egit(out):
    import torch,torch.nn.functional as F
    V=[]
    for c in(1,2):
        q,e=etiket(c);X,ix,cp=oku(c);y=e[ix];k=q[ix];s=y>=0;print('kamera',c,'top',(y==1).sum(),'değil',(y==0).sum(),'top olup skoru düşük (<.5)',((y==1)&(k[:,3]<.5)).sum(),flush=True);V.append((X[s],k[s],cp[s],y[s]))
    X,q,cp,y=[np.concatenate(v) for v in zip(*V)];te=(q[:,0]//3600).astype(int)%5==4;tr=np.where(~te)[0];po,ne=tr[y[tr]==1],tr[y[tr]==0];m=ag().to('mps');op=torch.optim.AdamW(m.parameters(),2e-3,weight_decay=1e-2);r=np.random.default_rng(0);AD=2600;sc=torch.optim.lr_scheduler.OneCycleLR(op,4e-3,AD)
    dus=po[q[po,3]<.5]
    for t in range(AD):
        i=np.r_[r.choice(po,96),r.choice(dus,32),r.choice(ne,128)];qq=q[i].copy();qq[r.random(len(i))<.5,3]=.5   # skor bazen gizlenir ki görüntüye baksın
        x=giris(X[i],qq,cp[i]);x=torch.where(torch.rand(len(i),1,1,1,device='mps')<.5,x.flip(3),x);x[:,:3]=x[:,:3]*(1+.4*(torch.rand(len(i),1,1,1,device='mps')-.5))+.15*(torch.rand(len(i),1,1,1,device='mps')-.5);x=torch.roll(x,tuple(r.integers(-2,3,2)),(2,3));Y=torch.tensor(y[i],dtype=torch.float32,device='mps');op.zero_grad();F.binary_cross_entropy_with_logits(m(x)[:,0],Y*.96+.02).backward();op.step();sc.step()
    m.eval();ii=np.where(te)[0];p=puan(m,X[ii],q[ii],cp[ii]);Y=y[ii];auc=lambda s,Y:(lambda o:((np.argsort(np.argsort(s))[Y==1]).mean()-(Y.sum()-1)/2)/(Y==0).sum())(0);dz=q[ii,3]<.5;print('görmediği dakikalar: doğruluk %',round(100*((p>.5)==Y).mean(),1),'AUC',auc(p,Y).round(4),'eski skor AUC',auc(q[ii,3],Y).round(4),'| düşük skorlularda',auc(p[dz],Y[dz]).round(4),'eski',auc(q[ii,3][dz],Y[dz]).round(4));torch.save(m.state_dict(),out)
def puan(m,X,q,cp):
    import torch
    with torch.no_grad():return np.concatenate([torch.sigmoid(m(giris(X[a:a+1024],q[a:a+1024],cp[a:a+1024]))[:,0]).cpu().numpy() for a in range(0,len(X),1024)])
def puanla(mod,out):
    import torch;m=ag().to('mps');m.load_state_dict(torch.load(mod));m.eval();os.makedirs(out,exist_ok=True)
    for c in(1,2):
        q=np.load(f'{MK}/top{c}.npy');X,ix,cp=oku(c);p=puan(m,X,q[ix],cp);z=q.copy();z[ix,3]=p;np.save(f'{out}/top{c}.npy',z);print('kamera',c,'p>.5 olan kare %',round(100*len(np.unique(z[z[:,3]>.5,0]))/(q[:,0].max()/2),1))
if IS=='kes':kes(*map(int,sys.argv[3:6]))
elif IS=='egit':egit(sys.argv[3])
elif IS=='puanla':puanla(*sys.argv[3:5])
