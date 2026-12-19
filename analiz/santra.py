"""Santra dizilişi: iki takım kendi yarısında. Çıktı: aday anlar"""
import pickle,numpy as np
Z=pickle.load(open('tam/oyuncu.pkl','rb'));R=Z['R'];N=Z['N'];L=Z['LEN'];F=Z['FPS'];X=np.full((len(R),N,2),np.nan);V=X.copy()
for i,r in enumerate(R):a=r['a'];X[i,a:a+len(r['x'])]=np.where(r['gorunur'][:,None],r['x'][:,:2],np.nan);V[i,a:a+len(r['x'])]=r['x'][:,2:]
tk=np.array([0 if r['tk']=='koyu' else 1 for r in R]);gk=[i for i,r in enumerate(R) if r['tk']=='sari'][0]
m=lambda q:np.nanmean(X[q][:,:,0],0);b,k=m(tk==1),m(tk==0);d=b-k
s=lambda q:np.convolve(q,np.ones(F*60)/(F*60),'same');dk=np.arange(0,N,F*120);g=X[gk,:,0]
print('2 dk arayla kaleci x / beyaz-koyu ort. x farkı');print(' '.join(f'{int(t/F/60)}:{np.nanmedian(g[t:t+F*120]):.0f}/{np.nanmean(d[t:t+F*120]):.0f}' for t in dk))
# yön: kaleci tarafı
yon=np.where(np.nan_to_num(np.interp(np.arange(N),np.arange(0,N,F*10),[np.nanmedian(np.r_[g[t:t+F*60],L/2]) for t in range(0,N,F*10)]))<L/2,1,-1)
xb=np.where(yon>0,X[:,:,0],L-X[:,:,0])   # beyazın kalesi solda
with np.errstate(all='ignore'):
    b=xb[tk==1];k_=xb[tk==0];kendi=(np.nansum(b<L/2+1.2,0)+np.nansum(k_>L/2-1.2,0))/np.maximum(np.isfinite(xb).sum(0),1);gor=np.isfinite(xb).sum(0);hiz=np.nanmean(np.hypot(V[...,0],V[...,1]),0)
    mer=np.nanmin(np.hypot(X[:,:,0]-L/2,X[:,:,1]-Z['WID']/2),0)
P=np.convolve(kendi,np.ones(F)/F,'same');iyi=(P>.97)&(gor>=11);O=[];i=0
while i<N:
    if iyi[i]:
        j=i
        while j<N and iyi[max(j-F,0):j+F].any():j+=1
        O.append((i,j));i=j
    i+=1
print('aday sayısı',len(O))
for a,b_ in O:print(f'{int((a/F+2)//60)}:{int((a/F+2)%60):02d} süre {(b_-a)/F:.1f} ort hız {hiz[a:b_].mean():.1f} orta noktaya en yakın {mer[a:b_].min():.1f}')
np.savez('tam/santra.npz',kendi=P,gor=gor,hiz=hiz,mer=mer,yon=yon)
