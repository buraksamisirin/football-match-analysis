"""Numaranın yanlış kişiye geçtiği anları bulur -> mac.json'daki `supheli` listesi.
  karisan.py kes KLASOR kamera parca toplam   işaretlerin gösterdiği kişileri yarım saniyede bir keser
  karisan.py bul KLASOR [cikti.json]          herkesin görünüşünü maçın kendisinden öğrenir, işaretin altındaki kişi başkasına benziyorsa yazar
Kayıt: k,e karelerinde a numarası b'nin üstünde. c=1: b'nin kendi işareti de doğru yerde, yani a fazladan. y=1: alttaki kişi b'ye benziyor ama b başka yerde. emin=1: sormadan düzeltilebilir."""
import sys,os,json,glob,collections,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,VERI,BILGI,video
IS,D=sys.argv[1:3];m=json.load(open(VERI+'/mac.json'));N=m['kare'];FPS=m['fps'];NO=[o['no'] for o in m['oyuncu']];P=len(NO);L,W,SC=m['saha']['L'],m['saha']['W'],m['olcek'];ADIM=7
XY=np.fromfile(VERI+'/konum.bin',np.int16).reshape(P,N,2)/100.;XY[XY<-300]=np.nan
def iz(p,c):   # saha (m) -> görüntü (1920x1080)
    q=m['kam'][str(c)];x=(L-p[:,0] if c==1 else p[:,0])/SC;y=(W-p[:,1] if c==1 else p[:,1])/SC;C=np.c_[x,y,0*x]@np.array(q['R']).T+np.array(q['t']);r=np.hypot(C[:,0],C[:,1])+1e-9;t=np.arctan2(r,C[:,2]);d=t*(1+q['k1']*t*t+q['k2']*t**4);return np.c_[960+q['f']*d*C[:,0]/r,540+q['f']*d*C[:,1]/r]
def kes(c,pa,top):
    from scipy.optimize import linear_sum_assignment as lsa
    pts=np.loadtxt(f'{MK}/pts{c}.txt');B=np.concatenate([np.loadtxt(f,delimiter=',') for f in sorted(glob.glob(f'{MK}/kisi{c}*.csv'))]);by=collections.defaultdict(list)
    for b in B[B[:,5]>.35]:by[int(b[0])].append(b[1:])
    K=np.arange(0,N,ADIM);K=K[len(K)*pa//top:len(K)*(pa+1)//top];at=m.get('atlama');t=K/FPS+m['ofset'][str(c)]-BILGI.get('pts0',[0,0])[c-1]+((K/FPS>=at['sn'])*at['fark'] if c==1 and at else 0);n=np.searchsorted(pts,t);var=np.array(sorted(by));IS_={}
    for k,a in zip(K,n):
        j=np.searchsorted(var,a);z=[v for v in var[max(0,j-1):j+1] if abs(v-a)<=2]
        if z:IS_[min(z,key=lambda v:abs(v-a))]=k
    v=cv2.VideoCapture(video(c));ns=sorted(IS_);g=-1;X=[];M=[]
    if ns and ns[0]>50:
        v.set(1,ns[0]-40);v.grab();g=int(np.argmin(np.abs(pts-pts[0]-v.get(0)/1000)))
        if g>=ns[0]:v=cv2.VideoCapture(video(c));g=-1
    while ns and g<ns[-1]:
        if not v.grab():break
        g+=1
        if g not in IS_:continue
        f=v.retrieve()[1];s=f.shape[1]/1920;k=IS_[g];b=np.array(by[g]);q=iz(XY[:,k],c);He=1975/np.maximum(np.hypot(XY[:,k,0]-(L if c==1 else 0),XY[:,k,1]-(0 if c==1 else W)),8);C=np.full((P,len(b)),99.)   # He: o uzaklıktaki kişinin boyu
        for i in range(P):
            if not np.isfinite(q[i,0]):continue
            dx,dy,h=np.abs(b[:,0]+b[:,2]/2-q[i,0])/He[i],np.abs(b[:,1]+b[:,3]-q[i,1])/He[i],b[:,3]/He[i];o=(h>.7)&(h<1.3)&(dx<.45)&(dy<.45);C[i,o]=(dx+dy+.5*np.abs(h-1)-.3*b[:,4])[o]
        for i,j in zip(*lsa(C)):
            if C[i,j]>=99:continue
            x,y,w,h=b[j,:4];a=np.clip(np.minimum(x+w,b[:,0]+b[:,2])-np.maximum(x,b[:,0]),0,None)*np.clip(np.minimum(y+h,b[:,1]+b[:,3])-np.maximum(y,b[:,1]),0,None);a[j]=0;a[a>.75*b[:,2]*b[:,3]]=0   # içindeki yarım kutular sayılmaz
            Wd=max(w,h*.5)*1.08;cx=x+w/2;x0,x1,y0,y1=[int(round(z*s)) for z in(cx-Wd/2,cx+Wd/2,y-.02*h,y+1.02*h)];p=f[max(y0,0):y1,max(x0,0):x1]
            if p.size and x>2 and x+w<1918:X.append(cv2.resize(p,(64,128),interpolation=cv2.INTER_AREA if p.shape[0]>128 else cv2.INTER_LINEAR));M.append((i,k,c,x,y,w,h,a.max()/(w*h)))
    np.savez(f'{D}/p{c}_{pa}.npz',X=np.array(X,np.uint8).reshape(-1,128,64,3),M=np.array(M,np.float32).reshape(-1,8));print(c,pa,len(X),flush=True)
def bul(cikti):
    import torch,torch.nn as nn,torch.nn.functional as F
    k_=open('analiz/kimlik_egit.py').read();o=dict(torch=torch,nn=nn,F=F);exec(k_[k_.index('class Ag'):k_.index('def ver(')],o);ag=o['Ag']().to('mps');ag.load_state_dict(torch.load('modeller/kimlik.pth' if MK=='tam' else MK+'/kimlik.pth'));ag.eval();M=[];E=[];R=[]
    for p in sorted(glob.glob(D+'/p*.npz')):
        z=np.load(p);X=z['X'];M.append(z['M'])
        if not len(X):continue
        with torch.no_grad():E+=[ag(torch.from_numpy(X[b:b+512]).to('mps').float().div_(255).permute(0,3,1,2)-.45).cpu().numpy() for b in range(0,len(X),512)]
        Y=np.array([cv2.cvtColor(x,cv2.COLOR_BGR2LAB) for x in X]);R.append(np.concatenate([np.median(Y[:,a:b,20:44].reshape(len(X),-1,3),1) for a,b in((24,42),(42,58),(66,80),(96,112))],1))   # göğüs, karın, şort, çorap rengi
    M,E,R=np.concatenate(M),np.concatenate(E),np.concatenate(R);s=np.lexsort((M[:,2],M[:,0],M[:,1]));M,E,R=M[s],E[s],R[s];no=M[:,0].astype(int);k=M[:,1].astype(int);c=M[:,2].astype(int);h=M[:,6];ort=M[:,7]
    # işaretle kutunun ayağı arasındaki uzaklık (m)
    p0=XY[no,k];G=p0.copy();T=np.c_[M[:,3]+M[:,5]/2,M[:,4]+h]
    for cc in(1,2):
        q=c==cc;g=G[q].copy()
        for _ in range(8):f=iz(g,cc);J=np.stack([(iz(g+[.05,0],cc)-f)/.05,(iz(g+[0,.05],cc)-f)/.05],2);g+=np.clip(np.linalg.solve(J,(T[q]-f)[:,:,None])[:,:,0],-2,2)
        G[q]=g
    of=np.hypot(*(G-p0).T)
    # görünüş: işaretlerin ezici çoğunluğu doğru olduğu için etiket olarak kullanılabilir; her dakika, o dakikayı görmemiş modelle puanlanır
    V=np.c_[E*4,(R-R.mean(0))/R.std(0)];V=torch.tensor(V,dtype=torch.float32);y=torch.tensor(no);iyi=(h>60)&(ort<.3)&(of<1);kat=k//(FPS*60)%5;LP=np.zeros((len(no),P));torch.manual_seed(0)
    ag_=1/np.maximum(np.bincount(no[iyi],minlength=P),1);ag_=torch.tensor(ag_/ag_.mean(),dtype=torch.float32)
    for f in range(5):
        tr=torch.tensor(np.where(iyi&(kat!=f))[0]);A=nn.Linear(V.shape[1],P);op=torch.optim.Adam(A.parameters(),3e-3,weight_decay=1e-3)
        for _ in range(8):
            for b in tr[torch.randperm(len(tr))].split(1024):op.zero_grad();F.cross_entropy(A(V[b]),y[b],ag_,label_smoothing=.03).backward();op.step()
        with torch.no_grad():LP[kat==f]=F.log_softmax(A(V),1).numpy()[kat==f]
    en=LP.argmax(1);print('tek karede işaretle aynı %',np.round(100*np.array([(en==i)[iyi&(no==i)].mean() for i in range(P)])).astype(int))
    LL=np.maximum(LP-LP.max(1,keepdims=True),-6);w=np.clip(h/120,.25,1)*np.clip(1-ort*1.6,.1,1)*np.clip(1.7-of,0,1)*.6;O=[]
    for i in range(P):   # bu işaretin altında kim var: değişmesi pahalı bir yol
        q=np.where((no==i)&(w>0))[0]
        if len(q)<9:continue
        Q=LL[q]*w[q,None];PR=np.full(P,-.02);PR[i]=0;S=np.full(P,-6.);S[i]=0;Bk=[]
        for t in range(len(q)):
            dt=(k[q[t]]-k[q[t-1]])/FPS if t else 0;g=max(4-.15*min(dt,10),2.5);e=S.max();Bk.append(np.where(S>=e-g,np.arange(P),S.argmax()));S=np.maximum(S,e-g)+Q[t]+PR
        s=[int(S.argmax())]
        for t in range(len(q)-1,0,-1):s.append(int(Bk[t][s[-1]]))
        s=s[::-1];a=0
        for t in range(1,len(q)+1):
            if t<len(q) and s[t]==s[a]:continue
            j=s[a];z=q[a:t];a0,a=a,t
            if j==i:continue
            A=max((k[z[0]]+(k[q[a0-1]] if a0 else k[z[0]]))//2,k[z[0]]-ADIM);B=min((k[z[-1]]+(k[q[t]] if t<len(q) else k[z[-1]]))//2,k[z[-1]]+ADIM);u=w[z];pay=(u*(en[z]==j)).sum()/u.sum();guc=(Q[a0:t,j]-Q[a0:t,i]).sum()
            r=(no==j)&(k>=A)&(k<=B)&(of<1.2);v=np.bincount(en[r],weights=w[r],minlength=P);d=float(np.nanmedian(np.hypot(*(XY[i,A:B+1]-XY[j,A:B+1]).T)));kendi=v.sum()>.5 and v.argmax()==j
            O.append(dict(k=int(A),e=int(min(B,N-1)),a=NO[i],b=NO[j],c=int(kendi or d<1.2),y=int(kendi and d>5),emin=int(pay>=.7 and guc>=(20 if kendi and d>5 else 7)),guc=round(float(guc),1),pay=round(float(pay),2),n=len(z),d=round(d,1)))
    O=sorted([o for o in O if o['e']-o['k']>=1.4*FPS and o['guc']>=5],key=lambda o:(o['k'],o['a']));json.dump(O,open(cikti,'w'));print('karışan an',len(O),'emin',sum(o['emin'] for o in O),'toplam sn',round(sum(o['e']-o['k'] for o in O)/FPS))
    if cikti.startswith(D):np.savez(D+'/ara.npz',M=M,of=of,en=en,w=w)
if IS=='kes':kes(*map(int,sys.argv[3:6]))
else:
    y=sys.argv[3] if len(sys.argv)>3 else D+'/karisan.json';bul(y)
    if MK!='tam':   # yeni maçta listeyi siteye de yazar; ilk maçın mac.json'u elle düzeltildi
        m['supheli']=json.load(open(y));t=VERI+'/mac.json.gecici';json.dump(m,open(t,'w'),ensure_ascii=False);os.replace(t,VERI+'/mac.json')
