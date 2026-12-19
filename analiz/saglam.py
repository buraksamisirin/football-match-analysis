"""Hangi karede oyuncu gerçekten görüldü (tahminle doldurulmadı) -> arayuz/veri/tam/saglam.bin
1: o karede ya da bir yanında tespit var, çizilen yol tespite yakın ve izin sahibi yeni değişmemiş."""
import sys,pickle,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,VERI
Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));s=np.load(f'{MK}/sahip.npy');Y=pickle.load(open(f'{MK}/oyuncu3.pkl','rb'));N=Y['N'];P=len(Y['R'])
X=np.array([r['x'][:N,:2] for r in Y['R']]);U=np.full((P,N),99.)
for i,r in enumerate(Z['R']):
    for q in r['m']:
        k=q[0]
        if k>=N:continue
        no=int(s[i,k])
        if no<1:continue
        d=float(np.hypot(*(X[no-1,k]-q[-2:])))
        if d<U[no-1,k]:U[no-1,k]=d
iyi=U<1.5;S=iyi.copy();S[:,1:]|=iyi[:,:-1];S[:,:-1]|=iyi[:,1:]
for no in range(1,P+1):   # izin el değiştirdiği yer
    w=np.where((s[:,:N]==no).any(0),(s[:,:N]==no).argmax(0),-1);c=np.where(np.diff(w)!=0)[0]
    for k in c:S[no-1,max(0,k-4):k+6]=False
S&=(X[...,0]>-.1)&(X[...,0]<Z['LEN']+.1)   # kale arkasında duran kişi oyuncu sayılmasın
S.astype(np.uint8).tofile(VERI+'/saglam.bin');np.save(f'{MK}/uzak.npy',U);print('sağlam %',np.round(100*S.mean(1)).astype(int))
