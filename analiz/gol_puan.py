"""Gol işaretlerini birleştirir. Aday anlar + her aday için ölçümler -> tam/gol_aday.json
t: görüntüde yazan saniye (kamera 2 zamanı); k=(t-2)*15"""
import sys,json,pickle,collections,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,SON,KALECI;from top_iz import K,S,L,W
Z=pickle.load(open(f'{MK}/oyuncu3.pkl','rb'));R=Z['R'];N=Z['N'];F=15
X=np.array([r['x'] for r in R]);G=np.array([r['gorunur'] for r in R]);X[~G]=np.nan;NO=[r['no'] for r in R];BY=np.array([r['tk'] in('beyaz','sari') for r in R])
A=np.load(f'{MK}/top_yol.npz')['A'];ax,ay,az,ad=A[:,0],A[:,1],np.nan_to_num(A[:,2]),(A[:,3]>0)&np.isfinite(A[:,0]);sn=lambda t:f'{int(t//60)}:{int(t%60):02d}'
fa,fb,kir=np.loadtxt(f'{MK}/fark.txt');pts={c:np.loadtxt(f'{MK}/pts{c}.txt') for c in(1,2)}
def pr(c,P):
    P=np.atleast_2d(P).astype(float);P=np.c_[L-P[:,0],W-P[:,1],P[:,2]] if c==1 else P;return K[c].proj(np.c_[P[:,:2]/S,-P[:,2]/S])
def hacim(c,kx,yon,a0,a1):return cv2.convexHull(pr(c,[(kx+yon*a,W/2+b,z) for a in(a0,a1) for b in(-2.1,2.1) for z in(0,1.9)]).astype(np.float32))
KL={'sol':(2,0.,-1),'sag':(1,L,1)};ic_={}
for ad_,(c,kx,yon) in KL.items():
    q=np.load(f'{MK}/top{c}.npy');h=hacim(c,kx,yon,.2,1.3);m=np.array([cv2.pointPolygonTest(h,(float(u),float(v)),False)>=0 for u,v in q[:,1:3]]);q=q[m]
    t=pts[c][np.minimum(q[:,0].astype(int),len(pts[c])-1)];t=t-np.where(t-fa<kir,fa,fb) if c==1 else t
    hh=collections.defaultdict(set)
    for r,z in zip(q,t):hh[int(r[1]//6),int(r[2]//6)].add(int(z//60))
    sab=np.array([max(len(hh.get((int(r[1]//6)+a,int(r[2]//6)+b),())) for a in(-1,0,1) for b in(-1,0,1))>=max(3,min(7,round(7*SON/3435))) for r in q]);q,t=q[~sab],t[~sab];o=np.argsort(t);ic_[ad_]=(t[o],q[o])
def aday():
    C=[]
    for ad_,(c,kx,yon) in KL.items():
        E=[];t,q=ic_[ad_];i=0
        while i<len(t):
            j=i
            while j+1<len(t) and t[j+1]-t[j]<1.5:j+=1
            if j-i>=1 and q[i:j+1,3].max()>.4:E.append(t[i])
            i=j+1
        g=ad&((ax-kx)*-yon<.8)&(np.abs(ay-W/2)<2.7)&(az<2.8);E+=list(np.where(g)[0]/30)
        E.sort();s=-99
        for e in E:
            if e-s>5:C.append([e,ad_])
            s=e
    # santra: top ortada duruyor ve takımlar yarılarında -> önceki 35 sn'de topun en çok yaklaştığı kale
    return sorted([c for c in C if 72<c[0]<SON+1])
al=np.array([n not in KALECI for n in NO]);x=X[al,:,0];by=BY[al];v=np.hypot(X[al,:,2],X[al,:,3]);v[v>9]=np.nan
with np.errstate(all='ignore'):
    ken=(np.nansum((x<L/2+1)&by[:,None],0)+np.nansum((x>L/2-1)&~by[:,None],0))/np.maximum(np.isfinite(x).sum(0),1);hz=np.nanmean(v,0)
sm=lambda q,n:np.convolve(np.nan_to_num(q,nan=np.nanmean(q)),np.ones(n)/n,'same');K5=sm(ken,F*4);H5=sm(hz,F*5)
mer=(ad&(np.hypot(np.nan_to_num(ax,nan=99)-L/2,np.nan_to_num(ay,nan=99)-W/2)<2.2)).astype(float)
def olc(t,ad_):
    c,kx,yon=KL[ad_];k=int((t-2)*F);o={}
    tt,q=ic_[ad_];m=(tt>t-1)&(tt<t+4);o['fn']=int(m.sum());o['fg']=round(float(q[m,3].max()),2) if m.any() else 0
    o['fs']=round(float(tt[m].max()-tt[m].min()),1) if m.any() else 0
    a,b=int((t-1)*30),int((t+1.5)*30);d=ad[a:b];u=(ax[a:b]-kx)*-yon;yy=np.abs(ay[a:b]-W/2);g=d&(yy<2.4)&(az[a:b]<2.3);o['cizgi']=round(float(u[g].min()),1) if g.any() else 9
    # sonra top oyuna ne zaman döndü: kaleden >7 m, en az 4 kare
    a,b=int((t+.5)*30),min(int((t+25)*30),len(ax));u=np.where(ad[a:b],np.abs(ax[a:b]-kx),0);w=np.convolve(u>7,np.ones(8),'same')>=4;o['don']=round(float(np.argmax(w)/30+.5),1) if w.any() else 25
    # kaleci veya biri kalenin içine girdi mi (topu almaya)
    P=X[:,max(k,0):min(k+F*12,N)];u=(P[:,:,0]-kx)*-yon;gi=(u<.35)&(np.abs(P[:,:,1]-W/2)<2.3);o['gir']=round(float(gi.sum(1).max()/F),1)
    s=slice(min(k+F*4,N-1),min(k+F*28,N));o['dizi']=round(float(K5[s].max()),2);o['yavas']=round(float(H5[slice(min(k+F,N-1),min(k+F*15,N))].min()),2)
    a=int((t+5)*30);o['orta']=round(float(mer[a:a+30*35].sum()/30),1)
    # gol öncesi topun hızı
    a,b=int((t-.8)*30),int((t+.1)*30);i=np.where(ad[a:b])[0]+a;hv=[np.hypot(ax[j]-ax[i_],ay[j]-ay[i_])/((j-i_)/30) for i_,j in zip(i,i[3:]) if j-i_<8] if len(i)>3 else [];o['hiz']=round(float(np.percentile(hv,80)),0) if hv else 0
    return o
if __name__=='__main__':
    C=aday();E=json.load(open('tam/gol_eski.json'));ET=[(g['k']/15+2,'sol' if g['takim']=='koyu' else 'sag',g['kesin']) for g in E];J=[]
    for t,a in C:
        e=[q for q in ET if q[1]==a and abs(q[0]-t)<4];J.append(dict(t=round(float(t),2),kale=a,eski=('K' if e[0][2] else 'o') if e else '-',**olc(t,a)));print(sn(t),a,J[-1]['eski'],{p:r for p,r in J[-1].items() if p not in('t','kale','eski')})
    print(len(C),'aday; kaçan:',[(sn(q[0]),q[1],q[2]) for q in ET if not any(a==q[1] and abs(q[0]-t)<4 for t,a in C)])
    json.dump(J,open('tam/gol_aday.json','w'))
