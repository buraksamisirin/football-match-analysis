import cv2,sys,json,numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,'analiz');from saha import Kamera
def noktalar(bg,T):
    g=cv2.GaussianBlur(cv2.imread(bg),(3,3),0).min(2).astype(float)
    def snap(a,b,n,r):
        P=[];a=np.array(a,float);b=np.array(b,float);d=(b-a)/np.linalg.norm(b-a);m=np.array([-d[1],d[0]]);ks=np.arange(-r,r+1)
        for t in np.linspace(.04,.96,n):
            p=a+t*(b-a);v=[g[int(np.clip(p[1]+k*m[1],0,1079)),int(np.clip(p[0]+k*m[0],0,1919))] for k in ks];k=int(np.argmax(v))
            if v[k]-np.median(v)>30:P.append(p+ks[k]*m)
        return P
    return {k:np.array(sum((snap(p[i],p[i+1],n,r) for i in range(len(p)-1)),[])) for k,(p,n,r) in T.items()}
s=lambda P:[(1.5*x,1.5*y) for x,y in P]
L2=noktalar('analiz/bos_saha2.png',{'on':([(470,300),(750,345),(1018,405)],8,7),'yakin':([(1018,405),(650,565),(300,737)],8,9),'uzak':([(470,300),(310,355),(165,418)],6,6),'orta':([(890,143),(1150,149),(1400,170),(1640,203),(1853,243)],6,6),'yan':([(1860,200),(1838,370),(1790,580),(1710,790),(1590,1060)],7,12),'kale':([(205,590),(300,737),(400,880),(530,1060)],7,12)})
L1=noktalar('analiz/bos_saha1.png',{'on':(s([(352,137),(530,177),(706,232)]),8,8),'yakin':(s([(706,232),(460,318),(217,411)]),8,9),'uzak':(s([(352,137),(250,166),(140,200)]),6,7),'orta':(s([(645,52),(742,62),(878,81),(960,98),(1042,114.5),(1119,131),(1196,154),(1262,178)]),4,6),'yan':(s([(1276,140),(1240,290),(1195,420),(1130,560),(1035,715)]),7,14),'kale':(s([(163,325),(217,411),(300,545),(405,712)]),7,14)})
C2=[(470,300),(1018,405),(300,737),(888,143),(1855,243)];C1=s([(352,137),(706,232),(217,411),(640,51.5),(1266,179)])
def ds(P,q):
    a=q[:-1];d=q[1:]-a;t=np.clip(((P[:,None]-a)*d).sum(2)/((d**2).sum(1)+1e-9),0,1);return np.sqrt(((a+t[...,None]*d-P[:,None])**2).sum(2).min(1)+1e-9)
u=np.linspace(0,1,60)[:,None];hat=lambda a,b:np.c_[np.array(a)*(1-u)+np.array(b)*u,np.zeros(60)]
def seg(H,b,w):
    y0,y1=.5-w/2,.5+w/2;return {'on':((b,y0),(b,y1)),'yakin':((0,y1),(b,y1)),'uzak':((0,y0),(b,y0)),'orta':((H,0),(H,1)),'yan':((0,1),(2*H,1)),'kale':((0,0),(0,1))}
def res(p,ayr=False):
    H,b,w=p[18:21];y0,y1=.5-w/2,.5+w/2;o=[];E={}
    for q,L,C,g,nm in ((p[:9],L1,C1,s([(1082,62)])[0],'1'),(p[9:18],L2,C2,(1558,104),'2')):
        k=Kamera(q)
        for n,(a,c) in seg(H,b,w).items():
            if len(L[n])==0: continue
            e=ds(L[n],k.proj(hat(a,c)));o+=list(e/np.sqrt(len(e))*3);E[nm+n]=round(float(np.median(e)),2)
        o+=list(((k.proj([(b,y0,0),(b,y1,0),(0,y1,0),(H,0,0),(H,1,0)])-np.array(C))*.4).ravel())+list(((k.proj([(2*H,.5,0)])-[g])*.25).ravel())+[q[1]*3,q[2]*3]
    return E if ayr else np.nan_to_num(np.array(o),nan=1e3,posinf=1e3,neginf=-1e3)
j=json.load(open('analiz/kalibrasyon.json'));p2=[np.log(j['f']),j['k1'],j['k2'],*j['rv'],*j['t']];best=None
for df in (-.25,-.1,0,.1):
    p1=list(p2);p1[0]+=df
    r=least_squares(res,np.r_[p1,p2,j['H'],j['bd'],j['bw']],loss='soft_l1',x_scale='jac',max_nfev=500);print('deneme',df,round(r.cost,1))
    if best is None or r.cost<best.cost:best=r
p=best.x;print('çizgi hatası (px)',res(p,True));H=p[18];S=[]
# ölçek: her iki kamerada boy medyanı
for q,f in ((p[:9],'analiz/insan1.csv'),(p[9:18],'analiz/insan2.csv')):
    k=Kamera(q);v=np.loadtxt(f,delimiter=',');v=v[(v[:,5]>.6)&(v[:,4]/v[:,3]>2.2)&(v[:,4]>60)][::3];X=k.yer(np.c_[v[:,1]+v[:,3]/2,v[:,2]+v[:,4]]);h=[]
    for x,b in zip(X,v):
        if not(.05<x[0]<2*H-.05 and .05<x[1]<.95):continue
        z=np.linspace(0,-.12,40);t=k.proj(np.c_[np.tile(x,(40,1)),z])[:,1];h.append(np.interp(-b[2],-t,-z))
    S.append(1.75/np.median(h));print('ölçek',S[-1],len(h),'kamera',(k.c*S[-1]).round(2))
sc=float(np.mean(S));print('saha',round(2*H*sc,1),'x',round(sc,1),'m  ceza',round(p[19]*sc,1),'x',round(p[20]*sc,1))
json.dump(dict(kam1=p[:9].tolist(),kam2=p[9:18].tolist(),H=H,bd=p[19],bw=p[20],olcek=sc),open('analiz/kalibrasyon2.json','w'))
im=[]
for q,f in ((p[:9],'1'),(p[9:18],'2')):
    k=Kamera(q);o=cv2.imread(f'analiz/bos_saha{f}.png');b,w=p[19:21];A=list(seg(H,b,w).values())+[((0,0),(2*H,0)),((2*H,0),(2*H,1)),((2*H-b,.5-w/2),(2*H-b,.5+w/2)),((2*H,.5-w/2),(2*H-b,.5-w/2)),((2*H,.5+w/2),(2*H-b,.5+w/2))]
    for a,c in A:cv2.polylines(o,[np.clip(k.proj(hat(a,c)),-5000,5000).astype(int)],False,(0,0,255),2)
    im.append(o)
cv2.imwrite(sys.argv[1],cv2.resize(np.vstack(im),None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA))
