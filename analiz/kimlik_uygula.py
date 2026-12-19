"""Yeni kimlikleri izlere uygular -> tam/oyuncu3.pkl, fotoğraflar ve kontrol edilecek anlar"""
import sys,pickle,json,os,cv2,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,VERI,SON as SONSN,yaz
D=sys.argv[1];Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));R=Z['R'];N=Z['N'];S=pickle.load(open(D+'/kim/ata.pkl','rb'));E=np.load(D+'/kim/E.npy');M=np.load(D+'/kim/M.npy');X=np.load(D+'/kim/X.npy',mmap_mode='r');W=30
A=np.full((len(R),N,4),np.nan);G=np.zeros((len(R),N),bool)
for i,r in enumerate(R):A[i,r['a']:r['a']+len(r['x'])]=r['x'];G[i,r['a']:r['a']+len(r['x'])]=r['gorunur']
Y2=[];foto=[];sup=[];no=1;sahip=np.full((len(R),N),-1);adlar={}
for t in ('beyaz','koyu'):
    for i0 in [i for i,r in enumerate(R) if r['tk']==('sari' if t=='beyaz' else 'sari2')]:   # formasının rengi ayrı olan kaleci
        sahip[i0]=no;q0=np.where(M[:,0]==i0)[0];q0=q0[np.argsort(-(M[q0,3]+100*M[q0,4]))][:400];foto.append((no,[q0[0],q0[len(q0)//2],q0[-1]] if len(q0) else []));Y2.append(dict(a=0,x=A[i0],gorunur=G[i0],tk=t,no=no,ozel=True));no+=1
    ss,q,id_,Y,c=S[t];n=len(ss);kim=np.zeros((N,n),int);son=0;p=Y[0]
    for w in range(1,len(Y)+1):
        if w==len(Y):kim[son:]=p;break
        if (Y[w]==p).all():continue
        d=np.where(Y[w]!=p)[0];a,b=max((w-1)*W,son),min((w+1)*W,N);m=np.zeros(b-a)
        for i in d:
            j=d[np.where(Y[w][d]==p[i])[0][0]];z=np.nan_to_num(np.hypot(*(A[ss[i],a:b,:2]-A[ss[j],a:b,:2]).T),nan=4.);m+=z
        f=a+int(np.argmin(m+np.abs(np.arange(a,b)-w*W)*.002));kim[son:f]=p;son=f;p=Y[w]
    sn=M[:,1].astype(int)//15
    for h in range(n):
        x=np.full((N,4),np.nan);g=np.zeros(N,bool)
        for i in range(n):m=kim[:,i]==h;x[m]=A[ss[i]][m];g[m]=G[ss[i]][m];sahip[ss[i],m]=no
        Y2.append(dict(a=0,x=x,gorunur=g&np.isfinite(x[:,0]),tk=t,no=no));adlar[t,h]=no
        z=q[id_==h];bz=E[z]@c.T;dig=np.max(np.delete(bz,h,1),1);sk=np.minimum(M[z,3],190)/140+(bz[:,h]-dig)*2.5+M[z,4]*.5;sk[(M[z,3]<110)|(M[z,1]>(SONSN-185)*15)|(M[z,1]<100*15)|(bz[:,h]<.75)]=-9;sec=[]
        for a in np.argsort(-sk):
            if all(abs(M[z[a],1]-M[b,1])>4000 for b in sec):sec.append(z[a])
            if len(sec)==3:break
        foto.append((no,sec));no+=1
    # atandığı kişiye benzemeyen anlar
    L=(E[q]@c.T)/.12;L=L-np.log(np.exp(L-L.max(1,keepdims=True)).sum(1,keepdims=True))-L.max(1,keepdims=True)
    for h in range(n):
        z=np.where(id_==h)[0];z=z[np.argsort(M[q[z],1])];k=M[q[z],1];g=np.clip(L[z]-L[z,h][:,None],-3,3)*np.clip(M[q[z],3]/110,.4,1)[:,None]
        for o in range(n):
            if o==h:continue
            cs=np.r_[0,np.cumsum(g[:,o])];i=0
            while i<len(z):
                j=np.searchsorted(k,k[i]+15*10)
                if j-i>=6 and cs[j]-cs[i]>6:sup.append((int(k[i]),adlar[t,h],adlar[t,o],float(cs[j]-cs[i])));i=np.searchsorted(k,k[i]+15*40)
                else:i+=1
SON=min((SONSN-2)*15,N);sup=[q for q in sup if 70*15<q[0]<SON-20*15];sup.sort();t_=[]
for q in sup:   # aynı oyuncunun yakın anlarından en güçlüsü
    e=[z for z in t_ if z[1]==q[1] and q[0]-z[0]<15*30]
    if e:
        if q[3]>e[0][3]:t_[t_.index(e[0])]=q
    else:t_.append(q)
sup=t_;Z['N']=SON
for r in Y2:r['x'],r['gorunur']=r['x'][:SON],r['gorunur'][:SON]
Z['R']=Y2;Z['supheli']=[dict(k=a,a=b,b=c) for a,b,c,_ in sup];
for r in Y2:r['ort']=float(np.nanmedian(np.abs(r['x'][r['gorunur'],0]-(0 if r['tk']=='beyaz' else Z['LEN'])))) if r['gorunur'].any() else 99
KLC=[]
for t in ('beyaz','koyu'):   # kaleci: rengi ayrı olan, yoksa kendi kalesine belirgin yakın duran
    T=[r for r in Y2 if r['tk']==t];o=[r for r in T if r.get('ozel')] or sorted(T,key=lambda r:r['ort'])[:1];KLC.append(o[0]['no'] if o and (o[0].get('ozel') or o[0]['ort']<8) else None)
yaz(kaleci=KLC);pickle.dump(Z,open(f'{MK}/oyuncu3.pkl','wb'));np.save(f'{MK}/sahip.npy',sahip)
d=VERI;os.makedirs(d,exist_ok=True)
for no,sec in foto:
  sec=(list(sec)*3)[:3]
  if sec:cv2.imwrite(f'{d}/foto_{no}.jpg',np.hstack([cv2.resize(X[a],(96,192),interpolation=cv2.INTER_CUBIC) for a in sec]),[1,88])
for r in Y2:
    v=np.hypot(*np.nan_to_num(r['x'][:,2:]).T)*r['gorunur'];print(r['no'],r['tk'],'görülme sn',int(r['gorunur'].sum()/15),'mesafe',round(v[v<9.5].sum()/15),'m, en hızlı',round(np.percentile(v[r['gorunur']],99)*3.6,1),'ort x',round(np.nanmean(r['x'][:,0]),1))
print('şüpheli an',len(sup))
