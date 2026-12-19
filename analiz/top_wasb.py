"""WASB ile top bulma. top_wasb.py video kamera cikti.npy [bas son]  -> kare,u,v,skor,ölçek (1920x1080)"""
import sys,cv2,yaml,time,numpy as np,torch,importlib.util,threading,queue
sp=importlib.util.spec_from_file_location('hrnet','hazir/wasb/src/models/hrnet.py');hr=importlib.util.module_from_spec(sp);sp.loader.exec_module(hr)
class C(dict):
    __getattr__=dict.__getitem__
def sar(x):return C({k:sar(v) for k,v in x.items()}) if isinstance(x,dict) else ([sar(v) for v in x] if isinstance(x,list) else x)
def yukle(yol='modeller/wasb_soccer.pth.tar',dev='mps'):
    cfg=sar(yaml.safe_load(open('hazir/wasb/src/configs/model/wasb.yaml')));cfg['MODEL']['INIT_WEIGHTS']=False;m=hr.HRNet(cfg);s=torch.load(yol,map_location='cpu',weights_only=True)['model_state_dict'];m.load_state_dict({k.replace('module.',''):v for k,v in s.items()});return m.eval().to(dev)
# (x,y,ölçek): 512x288'lik pencere, görüntüde 512*ölçek x 288*ölçek
PAR=[(380,60,1.),(760,10,1.),(1130,10,1.),(1408,40,1.),(300,110,2.),(896,110,2.),(0,200,2.5),(640,360,2.5)]
MN=torch.tensor([.485,.456,.406]).view(1,3,1,1);SD=torch.tensor([.229,.224,.225]).view(1,3,1,1)
def kirp(f,x,y,s):
    w,h=int(512*s),int(288*s);p=f[y:y+h,x:x+w]
    if p.shape[:2]!=(h,w):p=cv2.copyMakeBorder(p,0,h-p.shape[0],0,w-p.shape[1],cv2.BORDER_CONSTANT)
    return p if s==1 else cv2.resize(p,(512,288),interpolation=cv2.INTER_AREA)
def tepeler(h,es=.3):
    o=[];N,lb,st,_=cv2.connectedComponentsWithStats((h>es).astype(np.uint8))
    for i in range(1,N):
        x,y,w,hh,_a=st[i];b=h[y:y+hh,x:x+w]*(lb[y:y+hh,x:x+w]==i);t=b.sum();yy,xx=np.mgrid[:hh,:w];o.append((x+(b*xx).sum()/t,y+(b*yy).sum()/t,float(b.max()),float(t)))
    return o
if __name__=='__main__':
    vid,c,out=sys.argv[1:4];a,b=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,10**9)
    yol=sys.argv[6] if len(sys.argv)>6 else 'modeller/wasb_soccer.pth.tar';AT=int(sys.argv[7]) if len(sys.argv)>7 else 0;m=yukle(yol).half().to(memory_format=torch.channels_last);mn,sd=MN.to('mps').half(),SD.to('mps').half()
    Q=queue.Queue(6)
    def oku():
        v=cv2.VideoCapture(vid);v.set(1,a) if a else None;n=a;G=[]
        while n<b:
            ok,f=v.read()
            if not ok:break
            if f.shape[1]!=1920:f=cv2.resize(f,(1920,1080),interpolation=cv2.INTER_LINEAR)
            G.append(np.stack([kirp(f,*p) for p in PAR]));n+=1
            if len(G)==3:
                Q.put((n-3,np.stack(G,1)));G=[]
                for _ in range(AT):v.grab();n+=1   # aradaki kareleri atla
        Q.put(None)
    threading.Thread(target=oku,daemon=True).start();O=[];t=time.time();top=0
    while (z:=Q.get()) is not None:
        n,G=z;P,T=G.shape[:2];x=torch.from_numpy(G[...,::-1].copy()).to('mps').half().div_(255).reshape(P*T,288,512,3).permute(0,3,1,2);x=((x-mn)/sd).reshape(P,9,288,512).to(memory_format=torch.channels_last)
        with torch.no_grad():y=torch.sigmoid(m(x)[0]).float().cpu().numpy()
        for i,(px,py,s) in enumerate(PAR):
            for k in range(3):
                if y[i,k].max()>.3:O+=[(n+k,px+(u+.5)*s,py+(v+.5)*s,sk,ag,s) for u,v,sk,ag in tepeler(y[i,k])]
        top+=3
        if top%1500==0:print(n,f'{time.time()-t:.0f}sn',flush=True)
    O=np.array(O,np.float32).reshape(-1,6);np.save(out,O);print('kamera',c,'kare',top,f'{time.time()-t:.0f}sn','tespit/kare',round(len(O)/max(top,1),2),'topu olan kare %',round(100*len(np.unique(O[:,0]))/max(top,1)))
