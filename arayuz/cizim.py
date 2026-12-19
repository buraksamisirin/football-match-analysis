"""Golün video üstü çizimi: savunma çizgisi, boştaki rakip, koşu, pas ve vuruş uzaklığı. Veriyi site hesaplar (uygulama.js, golCizim), burada yalnızca çizilir.
Yerler sahada metre, kareler maçın kare numarasıdır."""
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
SARI,KIRMIZI,ACIK=(20,192,242),(31,50,216),(68,90,255)   # BGR
kis=lambda v,a=0.,b=1.:max(a,min(b,v))
def denetle(c,en):
    """Tarayıcıdan gelen veriyi doğrular; beklenmeyen bir şey varsa ValueError"""
    if c is None:return None
    def s(v,a=-200.,b=200.):
        v=float(v)
        if not a<=v<=b:raise ValueError
        return v
    k=lambda v:int(s(v,0,en));a,an,son_s,son=k(c['a']),k(c['an']),k(c['s']),k(min(c['son'],en))
    if not a<=an<=son_s<=son or son-a>400 or str(c['kam']) not in('1','2') or len(c['hat'])!=son_s-a+1 or len(c['bos'])>2 or len(c['kosu'])>200:raise ValueError
    bos=[dict(ad=str(b['ad'])[:40],y=[None if q is None else [s(v) for v in q[:5]] for q in b['y']]) for b in c['bos']]
    if any(len(b['y'])!=son_s-a+1 or any(q is not None and len(q)!=5 for q in b['y']) for b in bos):raise ValueError
    u,v,w=(s(x,0,1920) for x in c['kadraj'])
    if not 600<=w<=1920:raise ValueError
    return dict(a=a,an=an,s=son_s,son=son,kam=int(c['kam']),kadraj=[u,v,w],hat=[None if x is None else s(x) for x in c['hat']],bos=bos,kosu=[[s(q[0],0,en),s(q[1]),s(q[2])] for q in c['kosu']],
        pas=[s(v,0,en) for v in c['pas'][:2]]+[s(v) for v in c['pas'][2:6]] if c.get('pas') else None,vur=[s(v) for v in c['vur'][:4]]+[str(c['vur'][4])[:20]] if c.get('vur') else None)
def yazi(m,b):return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',b,index=2)
LEVHA={}
def levha(m,zem,yz,b):
    y=(m,zem,yz,b)
    if y not in LEVHA:
        f=yazi(m,b);w,h=int(f.getlength(m)+b*.9),int(b*1.5);im=Image.new('RGBA',(w*3,h*3));ImageDraw.Draw(im).rounded_rectangle((0,0,w*3-1,h*3-1),b*.9,fill=zem+(255,));im=im.resize((w,h),Image.LANCZOS);ImageDraw.Draw(im).text((w/2,h/2),m,font=f,fill=yz,anchor='mm');LEVHA[y]=np.array(im)
    return LEVHA[y]
class Cizim:
    def __init__(s,M,c,n,takim_bgr):s.M,s.c,s.n,s.tr=M,c,n,takim_bgr
    def don(s,x,y,kam,G,Y):   # saha -> çıktı pikseli
        u,v=s.M.izdus(s.n,np.asarray(x,float),np.asarray(y,float),0);z=G/kam[2];return np.stack([(u-kam[0])*z+G/2,(v-kam[1])*z+Y/2],-1)
    def ciz(s,o,f,kam):
        c=s.c;G,Y=o.shape[1],o.shape[0]
        if not c or not c['a']<=f<=c['son']:return
        B=lambda x,y:s.don(x,y,kam,G,Y);duz=lambda x,y,X,W,m=14:B(np.linspace(x,X,m+1),np.linspace(y,W,m+1));u=G/900
        def bas(A,fn):   # fn(tuval) çizer, A saydamlıkla görüntüye karışır
            if A<=0:return
            t=o.copy();fn(t);o[:]=t if A>=1 else cv2.addWeighted(t,A,o,1-A,0)
        def cizgi(t,P,r,k,kesik=None,ok=False):
            P=P[np.all(np.abs(P)<4*G,1)]
            if len(P)<2:return
            parca=[P]
            if kesik:
                d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];parca=[];q=0.
                while q<d[-1]:
                    w=np.linspace(q,min(q+kesik[0],d[-1]),5);parca.append(np.stack([np.interp(w,d,P[:,0]),np.interp(w,d,P[:,1])],1));q+=sum(kesik)
            for renk,kal in(((20,24,20),k+2.4),(r,k)):
                for p in parca:cv2.polylines(t,[np.round(p*16).astype(np.int32)],False,renk,max(1,int(round(kal*u))),cv2.LINE_AA,4)
                if ok:
                    a=np.arctan2(*(P[-1]-P[-2])[::-1]);b=15*u+(2 if renk!=r else 0);T=np.array([P[-1]+b*q*np.array([np.cos(a+e),np.sin(a+e)]) for q,e in((.5,0),(1,2.6),(1,-2.6))]);cv2.fillPoly(t,[np.round(T*16).astype(np.int32)],renk,cv2.LINE_AA,4)
        L=[];A=kis((f-c['a'])/6)*kis((c['s']+8-f)/8);Z=kis((c['son']-f)/8);m=c['s']-c['a'];i=kis(f-c['a'],0,m);i0=int(i);i1=min(i0+1,m);w=i-i0
        if A>0:
            if c['hat'][i0] is not None and c['hat'][i1] is not None:x=c['hat'][i0]*(1-w)+c['hat'][i1]*w;bas(A,lambda t:cizgi(t,duz(x,0,x,s.M.W,60),SARI,3,(14*u,10*u)))
            for b in c['bos']:
                p=b['y'][i0];q=b['y'][i1] or p
                if not p:continue
                p,q=np.array(p),np.array(q)
                for e in(0,2):
                    if np.hypot(*(q[e:e+2]-p[e:e+2]))<1.5:p[e:e+2]+=(q[e:e+2]-p[e:e+2])*w
                g=A*kis(p[4]-3.5)
                if g<=0:continue
                a=np.linspace(0,2*np.pi,41);C=B(p[0]+1.5*np.cos(a),p[1]+1.5*np.sin(a))
                bas(g*.4,lambda t:cv2.fillPoly(t,[np.round(C*16).astype(np.int32)],KIRMIZI,cv2.LINE_AA,4));bas(g,lambda t:(cizgi(t,C,ACIK,3),cizgi(t,duz(*p[:4]),ACIK,3)))
                L+=[(f'{p[4]:.1f} m'.replace('.',','),B((p[0]+p[2])/2,(p[1]+p[3])/2),(255,255,255),(163,35,20),g),(f"{b['ad']} boşta",B(p[0],p[1])+[0,26*u],(216,50,31),(255,255,255),g)]
        if Z>0:
            K=np.array([q[1:] for q in c['kosu'] if q[0]<=f])
            if len(K)>1:bas(Z,lambda t:cizgi(t,B(K[:,0],K[:,1]),s.tr,4))
            if c['pas'] and f>c['pas'][0]:
                a,b,x,y,X,W=c['pas'];e=kis((f-a)/(b-a))
                if e>.08:bas(Z,lambda t:cizgi(t,duz(x,y,x+(X-x)*e,y+(W-y)*e),SARI,4,ok=True))
            if c['vur'] and f>=c['s']:
                x,y,X,W,t_=c['vur'];g=Z*kis((f-c['s']+1)/4);bas(g,lambda t:cizgi(t,duz(x,y,X,W),(255,255,255),3,(3*u,9*u)));L.append((t_,B((x+X)/2,(y+W)/2),(23,35,30),(255,255,255),g))
        L.sort(key=lambda q:q[2]==(216,50,31));kon=[]   # önce uzaklıklar, sonra isimler; üst üste binen aşağı kayar
        for m_,q,zem,yz,g in L:
            im=levha(m_,zem,yz,int(15*u));h,w_=im.shape[:2];x,y=kis(q[0]-w_/2,3,G-w_-3),q[1]-h/2
            for _ in range(4):
                e=next((k for k in kon if x<k[0]+k[2]+2 and k[0]<x+w_+2 and y<k[1]+k[3]+2 and k[1]<y+h+2),None)
                if e is None:break
                y=e[1]+e[3]+3
            x,y=int(x),int(kis(y,3,Y-h-3));kon.append((x,y,w_,h));al=im[:,:,3:]/255*g;p=o[y:y+h,x:x+w_];p[:]=(p*(1-al)+im[:,:,[2,1,0]]*al).astype(np.uint8)
