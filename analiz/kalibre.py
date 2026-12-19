"""Saha çizgilerinden kamera kalibrasyonu (balıkgözü + konum). Ölçek: oyuncu boyu medyanı 1.75 m."""
import cv2,sys,json,numpy as np
from scipy.optimize import least_squares
bg=cv2.imread(sys.argv[1]); vis=np.loadtxt(sys.argv[2],delimiter=',')
g=cv2.GaussianBlur(bg,(3,3),0).min(2).astype(float)
def snap(a,b,n,r):
    P=[];a=np.array(a,float);b=np.array(b,float);d=(b-a)/np.linalg.norm(b-a);nrm=np.array([-d[1],d[0]])
    for t in np.linspace(.04,.96,n):
        p=a+t*(b-a);ks=np.arange(-r,r+1);v=[g[int(np.clip(p[1]+k*nrm[1],0,1079)),int(np.clip(p[0]+k*nrm[0],0,1919))] for k in ks]
        k=int(np.argmax(v)); 
        if v[k]-np.median(v)>35: P.append(p+ks[k]*nrm)
    return P
def poly(pts,n,r): return sum((snap(pts[i],pts[i+1],n,r) for i in range(len(pts)-1)),[])
L={ # çizgi adı: yaklaşık noktalar
 'ceza_on':poly([(470,300),(750,345),(1018,405)],8,7),
 'ceza_yakin':poly([(1018,405),(650,565),(300,737)],8,9),
 'ceza_uzak':poly([(470,300),(310,355),(165,418)],6,6),
 'orta':poly([(890,143),(1150,149),(1400,170),(1640,203),(1853,243)],6,6),
 'yan_yakin':poly([(1860,200),(1838,370),(1790,580),(1710,790),(1590,1060)],7,12),
 'kale':poly([(205,590),(300,737),(400,880),(530,1060)],7,12)}
for k,v in L.items(): print(k,len(v))
C={'A':(470,300),'B':(1018,405),'E':(300,737),'O1':(888,143),'O2':(1855,243)}
# dünya: x = kale çizgisinden uzaklık, y = uzak yan çizgiden uzaklık (W=1 birim ölçek)
def unpack(p): return dict(f=np.exp(p[0]),k1=p[1],k2=p[2],rv=p[3:6],t=p[6:9],H=p[9],bd=p[10],bw=p[11])
def proj(X,q):
    R,_=cv2.Rodrigues(q['rv']);c=(R@np.asarray(X,float).T).T+q['t']
    r=np.hypot(c[:,0],c[:,1])+1e-9;th=np.arctan2(r,c[:,2]);td=th*(1+q['k1']*th**2+q['k2']*th**4)
    return np.c_[960+q['f']*td*c[:,0]/r,540+q['f']*td*c[:,1]/r]
def line(a,b,q): 
    s=np.linspace(0,1,60)[:,None]; return proj(np.c_[np.array(a)*(1-s)+np.array(b)*s,np.zeros(60)],q)
def dseg(P,poly):
    P=np.asarray(P);a=poly[:-1];b=poly[1:];d=b-a;t=np.clip(((P[:,None]-a)*d).sum(2)/((d**2).sum(1)+1e-9),0,1)
    return np.sqrt((((a+t[...,None]*d)-P[:,None])**2).sum(2).min(1)+1e-9)
def res(p):
    q=unpack(p);y0,y1=.5-q['bw']/2,.5+q['bw']/2;H,b=q['H'],q['bd'];r=[]
    S={'ceza_on':((b,y0),(b,y1)),'ceza_yakin':((0,y1),(b,y1)),'ceza_uzak':((0,y0),(b,y0)),'orta':((H,0),(H,1)),'yan_yakin':((0,1),(2*H,1)),'kale':((0,0),(0,1))}
    for k,(u,v) in S.items(): r+=list(dseg(L[k],line(u,v,q))/np.sqrt(len(L[k]))*3)
    W=[(b,y0,0),(b,y1,0),(0,y1,0),(H,0,0),(H,1,0)]
    r+=list(((proj(W,q)-np.array(list(C.values())))*.6).ravel())
    r+=list(((proj([(2*H,.5,0)],q)-[[1558,104]])*.3).ravel())   # karşı kale ortası
    r+=[q['k1']*3,q['k2']*3]
    return np.nan_to_num(np.array(r),nan=1e3,posinf=1e3,neginf=-1e3)
best=None
for H in (.7,.85,1.0):
  for f in (900,1200):
    for cam in ((-.05,1.1,-.25),(.0,1.15,-.35),(-.1,1.05,-.2)):
        cam=np.array(cam);tgt=np.array([H*.75,.45,0]);z=tgt-cam;z/=np.linalg.norm(z)
        for up in ((0,0,1.),):   # z aşağı doğru artı: kamera z<0
            x=np.cross(np.array(up),z);x/=np.linalg.norm(x);y=np.cross(z,x);R=np.array([x,y,z]);rv=cv2.Rodrigues(R)[0].ravel()
            p0=np.r_[np.log(f),0,0,rv,-R@cam,H,.2,.6]
            try:s=least_squares(res,p0,loss='soft_l1',max_nfev=400,x_scale='jac')
            except Exception as e: continue
            if best is None or s.cost<best.cost: best=s
q=unpack(best.x);R,_=cv2.Rodrigues(q['rv']);cam=-R.T@q['t']
print('maliyet',best.cost,{k:np.round(v,3).tolist() for k,v in q.items()},'kamera',cam)
def ground(uv):
    uv=np.atleast_2d(uv).astype(float);d=(uv-[960,540])/q['f'];td=np.hypot(d[:,0],d[:,1]);th=td.copy()
    for _ in range(20): th=td/(1+q['k1']*th**2+q['k2']*th**4)
    v=np.c_[np.sin(th)*d[:,0]/(td+1e-9),np.sin(th)*d[:,1]/(td+1e-9),np.cos(th)]@R
    s=-cam[2]/v[:,2];return cam[:2]+s[:,None]*v[:,:2]
# ölçek: ayakta duran kutuların boyu
h=[]
for _,x,y,w,hh,c in vis:
    if c<.6 or hh/w<2.2 or hh<35: continue
    X=ground([[x+w/2,y+hh]])[0]
    if not(.05<X[0]<2*q['H']-.05 and .05<X[1]<.95): continue
    z=np.linspace(0,-.12,60);t=proj(np.c_[np.tile(X,(60,1)),z],q);h.append(-np.interp(-y,-t[:,1][::1],z) if t[0,1]<t[-1,1] else -np.interp(y,t[::-1,1],z[::-1]))
hm=np.median(h);S=1.75/hm
print('boy örneği',len(h),'saha genişliği m',S,'uzunluk m',2*q['H']*S,'ceza',q['bd']*S,q['bw']*S,'kamera yüksekliği',-cam[2]*S)
e={k:round(float(np.median(dseg(L[k],line(*s,q)))),2) for k,s in {'ceza_on':((q['bd'],.5-q['bw']/2),(q['bd'],.5+q['bw']/2)),'orta':((q['H'],0),(q['H'],1)),'yan_yakin':((0,1),(2*q['H'],1)),'kale':((0,0),(0,1))}.items()};print('çizgi hatası px',e)
json.dump({**{k:np.asarray(v).tolist() for k,v in q.items()},'olcek':S},open('analiz/kalibrasyon.json','w'))
o=bg.copy();H=q['H'];b=q['bd'];y0,y1=.5-q['bw']/2,.5+q['bw']/2
for s in [((0,0),(0,1)),((0,0),(2*H,0)),((0,1),(2*H,1)),((2*H,0),(2*H,1)),((H,0),(H,1)),((b,y0),(b,y1)),((0,y0),(b,y0)),((0,y1),(b,y1)),((2*H-b,y0),(2*H-b,y1)),((2*H,y0),(2*H-b,y0)),((2*H,y1),(2*H-b,y1))]:
    cv2.polylines(o,[np.clip(line(*s,q),-5000,5000).astype(int)],False,(0,0,255),2)
for P in L.values():
    for p in P: cv2.circle(o,tuple(np.int32(p)),4,(255,0,0),1)
cv2.imwrite(sys.argv[3],o)
