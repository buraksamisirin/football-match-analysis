"""Top parçalarını birleştirir -> tam/top_yol.npz (30 kare/sn, ortak saat): x,y,z,durum,skor,u,v,kam"""
import sys,os,pickle,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,SON;N=SON*30;A=np.full((N,8),np.nan);A[:,3]=0
for i in range(-(-(SON-2)//118)):
    b=2+i*118
    for k,a,o,y,z in pickle.load(open(f'{MK}/ty_{i:02d}.pkl','rb')):
        if not(b*30+(30 if i else 0)<=k<(b+119)*30) or k>=N:continue
        c=max(o,key=lambda c:o[c][3]);r=o[c]
        if y is None:y=(np.nan,np.nan)
        A[k]=(y[0],y[1],z,sum(o),r[3],r[1],r[2],c)
np.savez(f'{MK}/top_yol.npz',A=A);g=A[:,3]>0;print('topun bulunduğu süre %',round(100*g[75*30:].mean()))
