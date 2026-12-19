"""WASB'yi bu sahadaki gerçek top örnekleriyle eğitir.
top_egit.py hazirla cikti.npz kamera video bos.png E.npy [en_fazla]   |   top_egit.py egit cikti.pth a.npz b.npz ..."""
import sys,cv2,numpy as np,time
sys.path.insert(0,'analiz')
OL=(1.,1.5,2.,2.5)
def pencere(rng,u,v,s):  # topu içeren rastgele pencere
    w,h=512*s,288*s;x=np.clip(u-rng.uniform(.08,.92)*w,0,1920-w);y=np.clip(v-rng.uniform(.08,.92)*h,0,1080-h);return int(x),int(y)
def hazirla(out,c,vid,bgp,ef,mx=1400):
    E=np.load(ef);rng=np.random.default_rng(c);bg=cv2.imread(bgp).astype(np.int16)
    yer={(int(r[0]),int(r[1])):r for r in E};mer=[k for k in yer if (k[0]-1,k[1]) in yer and (k[0]+1,k[1]) in yer]
    say=np.unique(E[:,0],return_counts=True);tek=set(say[0][say[1]==1].astype(int));mer=[k for k in mer if all(k[0]+d in tek for d in (-1,0,1))]
    mer=[mer[i] for i in np.sort(rng.permutation(len(mer))[:mx])];X=[];U=[];P=[];KN=[];v=cv2.VideoCapture(vid);son=-99;buf={}
    for n,k in mer:
        if n-1-son>90 or n-1<son-3:v.set(1,n-1);son=n-2
        while son<n+1:
            ok,f=v.read();son+=1
            if not ok:break
            buf[son]=f if f.shape[1]==1920 else cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
        buf={q:g for q,g in buf.items() if q>=n-3}
        if not all(n+d in buf for d in (-1,0,1)):continue
        r=[yer[(n+d,k)] for d in (-1,0,1)];D=r[1][7]
        s=min(OL,key=lambda o:abs(np.log(o/np.clip(D/6.5*rng.uniform(.75,1.35),1,2.5))));x,y=pencere(rng,r[1][2],r[1][3],s);w,h=int(512*s),int(288*s)
        G=np.stack([cv2.resize(buf[n+d][y:y+h,x:x+w],(512,288),interpolation=cv2.INTER_AREA) for d in (-1,0,1)]);X.append(G)
        U.append([((q[2]-x)/s,(q[3]-y)/s) for q in r]);KN.append((c,n,k,s,D))
        # yapıştırmak için topun kendisi: boş sahadan farkı saydamlık olur
        m=int(np.ceil(D*.9))+3;u,w_=int(round(r[1][2])),int(round(r[1][3]));a=buf[n][w_-m:w_+m,u-m:u+m].astype(np.int16);b=bg[w_-m:w_+m,u-m:u+m];fr=np.abs(a-b).max(2).astype(np.float32);al=np.clip((fr-10)/35,0,1)
        yy,xx=np.mgrid[-m:m,-m:m];al*=np.clip(1.5-np.hypot(xx,yy)/(D*.62+1.5)*1.0,0,1)>0.35;al=cv2.GaussianBlur(al,(3,3),0);P.append(cv2.resize(np.dstack([a.astype(np.float32),al*255]),(32,32),interpolation=cv2.INTER_AREA).astype(np.uint8))
    np.savez(out,X=np.array(X),U=np.array(U,np.float32),P=np.array(P),m=np.array(KN,np.float32));print(out,np.array(X).shape)
def egit(out,dos,epok=14,bas='modeller/wasb_soccer.pth.tar'):
    import torch,torch.nn.functional as F;from top_wasb import yukle,MN,SD
    V=[np.load(d) for d in dos];X=np.concatenate([v['X'] for v in V]);U=np.concatenate([v['U'] for v in V]);P=np.concatenate([v['P'] for v in V]);M=np.concatenate([v['m'] for v in V])
    # yapıştırılacak toplar: yalnız net ve beyaz olanlar, yeşil yansıması alınmış
    K=P[:,12:20,12:20].astype(np.float32);net=np.where((K[...,3].mean((1,2))>225)&(K[...,:3].min(3).mean((1,2))>125))[0];P=P.copy();g=(P[...,0].astype(np.int16)+P[...,2])//2+6;P[...,1]=np.minimum(P[...,1],g);print('yapıştırılacak net top',len(net))
    blok=(M[:,1]//1800).astype(int)+1000*M[:,0].astype(int);te=blok%6==5;tr=np.where(~te)[0];te=np.where(te)[0];print('eğitim',len(tr),'sınama',len(te))
    m=yukle(bas).train();mn,sd=MN.to('mps'),SD.to('mps');rng=np.random.default_rng(0);adim=150;op=torch.optim.AdamW(m.parameters(),1e-3,weight_decay=1e-4);sc=torch.optim.lr_scheduler.OneCycleLR(op,2e-3,total_steps=epok*adim)
    yy,xx=np.mgrid[:288,:512]
    def ornek(i,art=True):
        G=X[i].copy();u=U[i].copy();olc=M[i,3]
        if art and rng.random()<.6:  # gerçek topu yeni bir yere yapıştır (oyuncuların önüne, tribüne, havaya)
            p=P[rng.choice(net)];D=float(np.clip(rng.uniform(4.2,15),4,16));b=int(round(32*D/(2*(D*.9+3))))
            b=max(int(D*2.1),9);t=cv2.resize(p,(b,b),interpolation=cv2.INTER_AREA).astype(np.float32);t[...,:3]=np.clip(t[...,:3]*rng.uniform(.65,1.15)+rng.uniform(-15,10),0,255);hz=rng.uniform(0,14)*(rng.random()<.7);ac=rng.uniform(0,2*np.pi);d=np.array([np.cos(ac),np.sin(ac)])*hz
            bul=int(hz*.5)
            if bul>=2:
                k=np.zeros((bul|1,bul|1),np.float32);cv2.line(k,tuple(int(q) for q in ((bul|1)/2-d/hz*bul/2)),tuple(int(q) for q in ((bul|1)/2+d/hz*bul/2)),1);k/=k.sum();t=cv2.copyMakeBorder(t,bul,bul,bul,bul,cv2.BORDER_REPLICATE);t[:bul,:,3]=t[-bul:,:,3]=0;t[:,:bul,3]=t[:,-bul:,3]=0;t=cv2.filter2D(t,-1,k)
            # yarısında hareketli bölgeye (oyuncu) yakın
            fr=np.abs(G[2].astype(np.int16)-G[0]).max(2)>28;pt=np.argwhere(fr);c=(pt[rng.integers(len(pt))][::-1]+rng.normal(0,7,2)) if len(pt)>20 and rng.random()<.65 else rng.uniform([12,12],[500,276])
            # asıl topu sil: aynı yerin başka andaki hali yoksa örneği olduğu gibi bırak, iki top olmasın
            for z in range(3):
                x0,y0=u[z];R=int(M[i,4]/olc*1.1+3);x0,y0=int(x0),int(y0);dx=R*2+4 if x0<256 else -R*2-4
                if R<y0<288-R and R<x0<512-R and R<x0+dx<512-R:G[z][y0-R:y0+R,x0-R:x0+R]=G[z][y0-R:y0+R,x0+dx-R:x0+dx+R]
            for z in range(3):
                e=c+d*(z-1);h,w=t.shape[:2];A=np.float32([[1,0,e[0]-w/2+.5],[0,1,e[1]-h/2+.5]]);q=cv2.warpAffine(t,A,(512,288));al=q[...,3:]/255;G[z]=(G[z]*(1-al)+q[...,:3]*al).astype(np.uint8);u[z]=e
        if art:
            if rng.random()<.5:G=G[:,:,::-1];u[:,0]=511-u[:,0]
            if rng.random()<.5:G=G[::-1];u=u[::-1]
            if rng.random()<.35:G=np.stack([cv2.GaussianBlur(g,(3,3),rng.uniform(.4,1.1)) for g in G])
            if rng.random()<.35:G=np.stack([cv2.imdecode(cv2.imencode('.jpg',g,[1,int(rng.uniform(25,70))])[1],1) for g in G])
            G=np.clip(G*rng.uniform(.75,1.25)+rng.uniform(-15,15),0,255).astype(np.uint8)
        H=np.stack([np.hypot(xx-a,yy-b)<2.6 for a,b in u]).astype(np.float32);return G,H,u
    def ver(G):x=torch.from_numpy(np.ascontiguousarray(np.stack(G)[...,::-1])).to('mps').float()/255;B=len(G);x=x.reshape(-1,288,512,3).permute(0,3,1,2);return ((x-mn)/sd).reshape(B,9,288,512)
    def sina():
        m.eval();dog=n=yan=0
        with torch.no_grad():
            for a in range(0,len(te),8):
                O=[ornek(i,False) for i in te[a:a+8]];y=torch.sigmoid(m(ver([o[0] for o in O]))[0]).cpu().numpy()
                for q,o in enumerate(O):
                    h=y[q,1];b,a_=np.unravel_index(h.argmax(),h.shape);n+=1;ok=np.hypot(a_-o[2][1][0],b-o[2][1][1])<4;dog+=ok and h.max()>.5
                    h=h.copy();cv2.circle(h,(int(o[2][1][0]),int(o[2][1][1])),8,0,-1);yan+=h.max()>.5
        m.train();return dog/max(n,1),yan/max(n,1)
    print('başlangıç: doğru %.2f yanlış alarm %.2f'%sina(),flush=True);t=time.time()
    from concurrent.futures import ThreadPoolExecutor
    for e in range(epok):
        top=0
        for s in range(adim):
            O=[ornek(i) for i in rng.choice(tr,8,replace=len(tr)<8)];y=m(ver([o[0] for o in O]))[0];h=torch.from_numpy(np.stack([o[1] for o in O])).to('mps');p=torch.sigmoid(y);ce=F.binary_cross_entropy_with_logits(y,h,reduction='none');pt=p*h+(1-p)*(1-h);l=(ce*(1-pt)**2*(h*3+(1-h))).sum()/h.sum().clamp(min=1)
            op.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),5);op.step();sc.step();top+=l.item()
        d,y_=sina();print(f'tur {e+1} kayıp {top/adim:.3f} doğru {d:.3f} yanlış alarm {y_:.3f} {time.time()-t:.0f}sn',flush=True);torch.save({'model_state_dict':m.state_dict()},out)
if __name__=='__main__':
    if sys.argv[1]=='hazirla':hazirla(sys.argv[2],int(sys.argv[3]),*sys.argv[4:7],*(int(q) for q in sys.argv[7:8]))
    else:egit(sys.argv[2],[a for a in sys.argv[3:] if a.endswith('.npz')],12,*[a for a in sys.argv[3:] if a.endswith('.pth')])
