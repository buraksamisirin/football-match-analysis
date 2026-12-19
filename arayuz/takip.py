"""Topu ya da bir oyuncuyu izleyen yakın çekimin yolu. `python takip.py tam` -> veri/tam/takip.bin
takip.bin: kare başına 8 Int16: seçilen kamera, kamera 1 için u,v,genişlik, kamera 2 için u,v,genişlik (1920x1080 ölçeğinde), top güveni %"""
import json,os,sys,numpy as np
from scipy.ndimage import gaussian_filter1d as gs
KOK=os.path.dirname(os.path.abspath(__file__))
class Mac:
    def __init__(s,kim):
        d=f'{KOK}/veri/{kim}';s.d=d;m=s.m=json.load(open(d+'/mac.json'));s.N=m['kare'];s.F=m['fps'];s.L=m['saha']['L'];s.W=m['saha']['W'];P=len(m['oyuncu'])
        x=np.fromfile(d+'/konum.bin',np.int16).reshape(P,s.N,2)/100.;g=np.fromfile(d+'/gorunur.bin',np.uint8).reshape(P,s.N);x[g==0]=np.nan
        no=[o['no'] for o in m['oyuncu']];p=list(range(P))
        try:J=json.load(open(d+'/duzeltme.json'))
        except OSError:J={}
        D=[q for q in J.get('degisim',[]) if q['a'] in no and q['b'] in no]
        for q in J.get('sil',[]):                                     # elle yapılan oyuncu düzeltmeleri burada da geçerli
            if q['a'] in no:x[no.index(q['a']),max(int(q['k']),0):int(q['e'])+1]=np.nan
        s.X=x.copy();S=sorted([q for q in D if 'e' not in q],key=lambda q:q['k']);A=[q for q in D if 'e' in q];T=sorted({0,*[max(int(q['k']),0) for q in D],*[int(q['e'])+1 for q in A]})
        for n,k in enumerate(T):                                      # uygulama.js haritaKur ile aynı kural
            if k>=s.N:break
            for q in [q for q in S if max(int(q['k']),0)==k]:a,b=no.index(q['a']),no.index(q['b']);p[a],p[b]=p[b],p[a]
            r=p[:];U=[q for q in A if q['k']<=k<=q['e']];kul={no.index(q['a']) for q in U};giz=set();e=T[n+1] if n+1<len(T) else s.N
            for q in U:
                t,b=no.index(q['a']),no.index(q['b']);w=r.index(t)
                if w!=b:eski=r[b];r[w]=eski;r[b]=t;giz|={eski}-kul
            for i in range(P):s.X[i,k:e]=np.nan if r[i] in giz else x[r[i],k:e]
        s.no=no;s.T=np.fromfile(d+'/top.bin',np.int16).reshape(s.N,4)/np.array([100,100,100,1.])
    def izdus(s,n,x,y,z=0):
        q=s.m['kam'][str(n)];S=s.m['olcek'];x,y=(s.L-x,s.W-y) if n==1 else (x,y);R=np.array(q['R']);c=[R[i,0]*x/S+R[i,1]*y/S-R[i,2]*np.asarray(z)/S+q['t'][i] for i in range(3)]
        r=np.hypot(c[0],c[1])+1e-9;t=np.arctan2(r,c[2]);e=t*(1+q['k1']*t*t+q['k2']*t**4);return 960+q['f']*e*c[0]/r,540+q['f']*e*c[1]/r
    def uzak(s,n,x,y):return np.hypot(x-(s.L if n==1 else 0),y-(0 if n==1 else s.W))
    def saat(s,n,k):
        x=k/s.F;a=s.m.get('atlama');return x+s.m['ofset'][str(n)]+(a['fark'] if n==1 and a and x>=a['sn'] else 0)
    def yol(s,hx,hy,n):
        """hedefi kadrajda tutan, ani hareket etmeyen kırpım: u,v,genişlik"""
        F=s.F;u,v=s.izdus(n,hx,hy,.7);w=np.clip(15000/np.maximum(s.uzak(n,hx,hy),5),680,1600);w=gs(w,1.6*F);c=[]
        for q,b in((u,w*.30),(v,w*.5625*.28)):
            y=gs(q,.9*F);f=q-y;y=y+np.sign(f)*np.maximum(np.abs(f)-b,0);c.append(gs(y,.35*F))
        w=np.minimum(w,1920);h=w*.5625;return np.stack([np.clip(c[0],w/2,1920-w/2),np.clip(c[1],h/2,1080-h/2),w],1)
def agir(x,w,s):
    g=gs(np.where(w[:,None]>0,np.nan_to_num(x),0)*w[:,None],s,axis=0);return g/np.maximum(gs(w,s),1e-9)[:,None]
def top_hedef(M):
    g=np.zeros(M.N)
    yol=os.environ.get('MAC','tam')+'/top_yol.npz'
    if M.m.get('top') and os.path.exists(yol) and os.path.basename(M.d)==yol.split('/')[-2]:
        A=np.load(yol)['A'];q=A[np.arange(M.N)*2+60,4];o=np.isfinite(q).astype(float);b=np.ones(15);g=np.convolve(np.nan_to_num(q),b,'same')/np.maximum(np.convolve(o,b,'same'),1);g[np.convolve(o,b,'same')<3]=0
    sa=[i for i,o in enumerate(M.m['oyuncu']) if not(o.get('eldiven') or o['kaleci'])];o=np.nanmean(M.X[sa],0)   # top bilinmiyorsa oyuncuların ortası
    w=np.where(M.T[:,3]>0,np.clip((g-.35)/.3,0,1)**2,0);x=np.where(w[:,None]>0,M.T[:,:2],0)
    x=(gs(x*w[:,None],.3*M.F,axis=0)+gs(np.nan_to_num(o),1.5*M.F,axis=0)*.01)/(gs(w,.3*M.F)+.01)[:,None]
    return np.clip(x,[0,0],[M.L,M.W]),g
def kamera_sec(M,x):
    y=gs(x,.5*M.F);o=M.L/2;k=2 if y[0]<o else 1;r=np.zeros(M.N,int);son=-99
    for i,a in enumerate(y):
        z=2 if a<o else 1
        if z!=k and abs(a-o)>2.5 and i-son>2*M.F:k=z;son=i
        r[i]=k
    return r
if __name__=='__main__':
    M=Mac(sys.argv[1]);x,g=top_hedef(M);O=np.zeros((M.N,8));O[:,0]=kamera_sec(M,x[:,0]);O[:,1:4]=M.yol(x[:,0],x[:,1],1);O[:,4:7]=M.yol(x[:,0],x[:,1],2);O[:,7]=g*100
    np.round(O).astype(np.int16).tofile(M.d+'/takip.bin')
    ic=[]
    for n,s in((1,1),(2,4)):
        q=(M.T[:,3]>0)&(g>.6)&(O[:,0]==n);u,v=M.izdus(n,M.T[:,0],M.T[:,1],M.T[:,2]);ic.append((np.abs(u-O[:,s])[q]<O[q,s+2]/2)&(np.abs(v-O[:,s+1])[q]<O[q,s+2]*.28125))
    print('top kadrajda %',round(100*np.concatenate(ic).mean(),1),'kamera değişimi',int((np.diff(O[:,0])!=0).sum()),'güvenli top %',round(100*(g>=.55).mean()),'genişlik',np.percentile(O[:,6],[5,50,95]).round())
