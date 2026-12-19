"""Oyuncu tanıma modeli: aynı güvenli parça = aynı kişi, aynı anda sahadakiler = farklı kişi."""
import sys,pickle,time,numpy as np,torch,torch.nn as nn,torch.nn.functional as F
sys.path.insert(0,'analiz');from ortam import MK,VERI,SON as SONSN,yaz
D=sys.argv[1];Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));R=Z['R'];N=Z['N'];X=np.load(D+'/kim/X.npy');M=np.load(D+'/kim/M.npy')
P=np.full((len(R),N,2),np.nan);G=np.zeros((len(R),N),bool)
for i,r in enumerate(R):P[i,r['a']:r['a']+len(r['x'])]=r['x'][:,:2];G[i,r['a']:r['a']+len(r['x'])]=r['gorunur']
tak=np.array([{'sari':0,'sari2':0,'beyaz':1,'koyu':2}[r['tk']] for r in R]);par=np.full((len(R),N),-1);s=0
for i in range(len(R)):
    c=~G[i]
    for j in range(len(R)):
        if i!=j and tak[i]==tak[j]:c|=np.nan_to_num(np.hypot(*(P[i]-P[j]).T),nan=99)<1.5
    h=np.r_[0,np.hypot(*np.diff(P[i],axis=0).T)]*15;c|=np.nan_to_num(h)>9.5
    for k in range(N):
        if c[k]:continue
        if k==0 or c[k-1]:s+=1
        par[i,k]=s
i=M[:,0].astype(int);k=np.minimum(M[:,1].astype(int),N-1);pid=par[i,k];ok=(pid>=0)&(tak[i]>0);np.save(D+'/kim/pid.npy',pid);np.save(D+'/kim/par.npy',par)
by={};[by.setdefault(p,[]).append(q) for q,p in zip(np.where(ok)[0],pid[ok])];by={p:np.array(v) for p,v in by.items() if len(v)>=6};print('parça',len(by),'görüntü',ok.sum(),flush=True)
class Ag(nn.Module):
    def __init__(s,d=64):
        super().__init__();L=[];a=3
        for b,st in ((32,2),(64,2),(128,2),(192,2)):L+=[nn.Conv2d(a,b,3,st,1,bias=False),nn.BatchNorm2d(b),nn.ReLU(),nn.Conv2d(b,b,3,1,1,bias=False),nn.BatchNorm2d(b),nn.ReLU()];a=b
        s.g=nn.Sequential(*L);s.dk=nn.Linear(192*4,d)    # boyu dört dilim: baş, gövde, şort, ayak
    def forward(s,x):z=s.g(x);z=z.reshape(z.shape[0],z.shape[1],4,2,z.shape[3]).mean((3,4)).flatten(1);return F.normalize(s.dk(F.dropout(z,.2,s.training)),dim=1)
def ver(q,tr=False):
    x=torch.from_numpy(X[q]).to('mps').float().div_(255).permute(0,3,1,2)-.45
    if tr:
        n=len(x);x=torch.where(torch.rand(n,1,1,1,device='mps')<.5,x.flip(3),x);x=x*(1+.3*(torch.rand(n,1,1,1,device='mps')-.5))+.12*(torch.rand(n,3,1,1,device='mps')-.5)*torch.tensor([1.,1,1],device='mps').view(1,3,1,1)
        if np.random.rand()<.5:x=F.interpolate(F.interpolate(x,scale_factor=float(np.random.uniform(.35,.8)),mode='bilinear'),size=(128,64),mode='bilinear')
        x=torch.roll(x,(int(np.random.randint(-5,6)),int(np.random.randint(-4,5))),(2,3))
    return x
if __name__=='__main__':
    rng=np.random.default_rng(0);m=Ag().to('mps');op=torch.optim.AdamW(m.parameters(),2e-3,weight_decay=1e-3);A=5000;sc=torch.optim.lr_scheduler.OneCycleLR(op,3e-3,total_steps=A);t0=time.time();dg=tp=0
    for a in range(A):
        q=[];g=[];w=[];z=0
        while z<8:
            t=rng.integers(N);tk=1+z%2;ps=[p for p in par[np.where(tak==tk)[0],t] if p in by]
            if len(ps)<4:continue
            for p in ps:b=by[p];q+=list(b[rng.integers(0,len(b),4)]);g+=[p]*4;w+=[z]*4
            z+=1
        e=m(ver(np.array(q),True));g=torch.tensor(g,device='mps');w=torch.tensor(w,device='mps');S=e@e.T/.1;ay=w[:,None]==w[None];ben=torch.eye(len(e),device='mps',dtype=torch.bool);poz=(g[:,None]==g[None])&ay&~ben
        S=S.masked_fill(~ay|ben,-1e4);lp=S-torch.logsumexp(S,1,keepdim=True);l=-(lp*poz).sum(1)/poz.sum(1).clamp(min=1);l=l.mean();op.zero_grad();l.backward();op.step();sc.step()
        if a%100==0:n=S.argmax(1);dg+=(g[n]==g).float().mean().item();tp+=1
        if a%500==499:print(a+1,f'kayıp {l.item():.2f} en yakın doğru {dg/tp:.3f} {time.time()-t0:.0f}sn',flush=True);dg=tp=0
    m.eval();E=[]
    with torch.no_grad():
        for a in range(0,len(X),512):E.append(m(ver(np.arange(a,min(a+512,len(X))))).cpu().numpy())
    np.save(D+'/kim/E.npy',np.concatenate(E));torch.save(m.state_dict(),'modeller/kimlik.pth' if MK=='tam' else MK+'/kimlik.pth');print('bitti',flush=True)
