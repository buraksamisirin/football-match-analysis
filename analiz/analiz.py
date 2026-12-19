"""Takip + takım ayırma + kuşbakışı. Kullanım: analiz.py video insanlar.csv bos_saha.png cikti.mp4"""
import cv2,sys,json,collections,subprocess,numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.signal import savgol_filter
vid,csv,bgp,out=sys.argv[1:5]
q=json.load(open('analiz/kalibrasyon.json'));S=q['olcek'];R,_=cv2.Rodrigues(np.array(q['rv']));cam=-R.T@np.array(q['t']);LEN,WID=2*q['H']*S,S
def ground(u,v):
    d=np.array([u-960,v-540])/q['f'];td=np.hypot(*d);th=td
    for _ in range(20): th=td/(1+q['k1']*th**2+q['k2']*th**4)
    r=np.array([np.sin(th)*d[0]/td,np.sin(th)*d[1]/td,np.cos(th)])@R
    return (cam[:2]-cam[2]/r[2]*r[:2])*S if r[2]>1e-4 else np.array([999,999.])
bg=cv2.imread(bgp).astype(np.int16)
by=collections.defaultdict(list)
for l in np.loadtxt(csv,delimiter=','): by[int(l[0])].append(l[1:])
def merge(B):
    B=sorted(B,key=lambda b:-b[4]);K=[]
    for b in B:
        ok=True
        for k in K:
            iw=min(b[0]+b[2],k[0]+k[2])-max(b[0],k[0]);ih=min(b[1]+b[3],k[1]+k[3])-max(b[1],k[1])
            if iw>0 and ih>0 and (iw*ih/min(b[2]*b[3],k[2]*k[3])>.65 or iw*ih/(b[2]*b[3]+k[2]*k[3]-iw*ih)>.4): ok=False;break
        if ok:K.append(b)
    return K
cap=cv2.VideoCapture(vid);fps=cap.get(5);frames={};n=0;T=[];done=[];nid=0;STEP=2;dt=STEP/fps;cnt=[]
class Tr: pass
while 1:
    ok,f=cap.read()
    if not ok: break
    if n%STEP==0:
        fg=(np.abs(f.astype(np.int16)-bg).max(2)>30).astype(np.uint8)
        det=[]
        for x,y,w,h,c in merge([b for b in by[n] if b[4]>.35]):
            # kutunun ayak ucunu hareket maskesiyle düzelt
            X0,X1,Y0,Y1=int(max(x,0)),int(min(x+w,1919)),int(max(y,0)),int(min(y+h,1079))
            m=fg[Y0:Y1,X0:X1]
            if m.size==0 or m.mean()<.12: continue   # duran eşya / yanlış alarm
            rows=np.where(m.sum(1)>=2)[0];foot=Y0+rows[-1]+1 if len(rows) else Y1
            if Y1-foot>.25*h: foot=Y1
            p=ground(x+w/2,foot)
            if not(-.6<p[0]<LEN+.6 and -.6<p[1]<WID+.6): continue
            t0,t1=int(Y0+.18*h),int(Y0+.48*h);tm=fg[t0:t1,X0:X1]>0;px=f[t0:t1,X0:X1][tm]
            hsv=cv2.cvtColor(px.reshape(-1,1,3),cv2.COLOR_BGR2HSV).reshape(-1,3) if len(px)>8 else None
            # renk oyu: +1 beyaz, -1 koyu, 0 belirsiz
            wf=np.mean((hsv[:,1]<75)&(hsv[:,2]>150)) if hsv is not None else .3
            det.append((p,(x,y,w,h),hsv,1 if wf>.45 else (-1 if wf<.2 else 0)))
        cnt.append(len(det))
        P=[t.p+t.v*dt for t in T]
        if T and det:
            C=np.zeros((len(T),len(det)))
            for i,t in enumerate(T):
                tb=t.b;tc=np.array([tb[0]+tb[2]/2,tb[1]+tb[3]])
                for j,(p,b,_,cv) in enumerate(det):
                    e=p-P[i];dist=np.hypot(e[0]/(1+p[0]/18),e[1])   # uzakta derinlik gürültüsü büyük
                    pd=np.hypot(b[0]+b[2]/2-tc[0],b[1]+b[3]-tc[1])/b[3]
                    pen=0 if cv*t.col>=0 else 1.6*min(1,abs(t.col)*1.5)
                    C[i,j]=dist+pd+pen if pen<1.2 and dist<1.6+.12*t.miss and pd<1.2+.1*t.miss else 99
            I,J=linear_sum_assignment(C);M=[(i,j) for i,j in zip(I,J) if C[i,j]<99]
        else: M=[]
        mi={i for i,_ in M};mj={j for _,j in M}
        for i,j in M:
            t=T[i];p,b,h,cv=det[j];t.col=.93*t.col+.07*cv;new=P[i]+.45*(p-P[i]);t.v=np.clip(.85*t.v+.15*(new-t.p)/dt,-8,8);t.p=new;t.b=b;t.miss=0;t.cv.append(cv);t.h.append((n,*p,*b));
            if h is not None:t.c.append((np.median(h[:,1]),np.percentile(h[:,2],60),np.mean((h[:,0]>18)&(h[:,0]<34)&(h[:,1]>140))))
        for i,t in enumerate(T):
            if i not in mi:t.miss+=1;t.p=P[i];t.v*=.9
        done+=[t for t in T if t.miss>22];T=[t for t in T if t.miss<=22]
        for j,(p,b,h,cv) in enumerate(det):
            if j not in mj:
                t=Tr();t.id=nid;nid+=1;t.p=p.copy();t.v=np.zeros(2);t.b=b;t.miss=0;t.col=.6*cv;t.cv=[];t.h=[(n,*p,*b)];t.c=[];T.append(t)
    n+=1
done=[t for t in done+T if len(t.h)>=20 and len(t.c)>=6]
for t in done:
    s,v,yel=np.median(np.array(t.c),0);t.team='kaleci' if yel>.45 else ('beyaz' if np.mean(t.cv)>0 else 'koyu');t.sv=(s,v,yel)
done.sort(key=lambda t:-len(t.h));stat=[]
for k,t in enumerate(done):
    t.no=k+1;h=np.array(t.h);fr=np.arange(h[0,0],h[-1,0]+1,STEP);t.fr=fr
    xy=np.c_[[np.interp(fr,h[:,0],h[:,c]) for c in (1,2)]].T;w=min(31,len(fr)//2*2-1)
    t.xy=savgol_filter(xy,w,2,axis=0) if w>=5 else xy
    t.bx=np.c_[[np.interp(fr,h[:,0],h[:,c]) for c in range(3,7)]].T
    t.dist=float(np.hypot(*np.diff(t.xy[::8],axis=0).T).sum()) if len(fr)>16 else 0
    stat.append(dict(no=t.no,renk_tutarlilik=round(float(np.mean(np.array(t.cv)==(1 if t.team=='beyaz' else -1))),2),takim=t.team,sure_sn=round(len(fr)*dt,1),mesafe_m=round(t.dist,1),ort_kaleden_uzaklik_m=round(float(t.xy[:,0].mean()),1),renk=[round(float(z),2) for z in t.sv]))
json.dump(stat,open(out.replace('.mp4','.json'),'w'),ensure_ascii=False,indent=1)
print('kare',len(cnt),'kare başına oyuncu ort/med/min/max',np.mean(cnt).round(1),np.median(cnt),min(cnt),max(cnt),'iz sayısı',len(done));[print(s) for s in stat]
COL={'beyaz':(255,255,255),'koyu':(255,120,30),'kaleci':(0,215,255)}
rw=760;sc=rw/LEN;rh=int(WID*sc);pad=14
def pitch():
    o=np.full((rh+2*pad,rw+2*pad,3),(45,90,35),np.uint8);f=lambda x,y:(int(pad+x*sc),int(pad+y*sc));w=(220,220,220);b=q['bd']*S;y0,y1=WID/2-q['bw']*S/2,WID/2+q['bw']*S/2
    cv2.rectangle(o,f(0,0),f(LEN,WID),w,2);cv2.line(o,f(LEN/2,0),f(LEN/2,WID),w,2);cv2.rectangle(o,f(0,y0),f(b,y1),w,2);cv2.rectangle(o,f(LEN-b,y0),f(LEN,y1),w,2);return o,f
idx=collections.defaultdict(list)
for t in done:
    for k,fr in enumerate(t.fr): idx[int(fr)].append((t,k))
pr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r',str(fps/STEP),'-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
cap=cv2.VideoCapture(vid);n=0
while 1:
    ok,f=cap.read()
    if not ok: break
    if n%STEP==0:
        rd,m=pitch()
        for t,k in idx[n]:
            x,y,w,h=t.bx[k];c=COL[t.team];ft=(int(x+w/2),int(y+h))
            cv2.ellipse(f,ft,(int(max(w*.6,10)),int(max(w*.2,4))),0,-45,235,c,2,cv2.LINE_AA)
            s=str(t.no);cv2.putText(f,s,(ft[0]-8,int(y)-5),0,.5,(0,0,0),3,cv2.LINE_AA);cv2.putText(f,s,(ft[0]-8,int(y)-5),0,.5,c,1,cv2.LINE_AA)
            tr=t.xy[max(0,k-22):k+1]
            for a,b in zip(tr[:-1],tr[1:]): cv2.line(rd,m(*a),m(*b),c,1,cv2.LINE_AA)
            cv2.circle(rd,m(*t.xy[k]),11,c,-1,cv2.LINE_AA);cv2.circle(rd,m(*t.xy[k]),11,(0,0,0),1,cv2.LINE_AA);cv2.putText(rd,s,(m(*t.xy[k])[0]-(5 if len(s)<2 else 9),m(*t.xy[k])[1]+5),0,.45,(0,0,0),1,cv2.LINE_AA)
        H,W=rd.shape[:2];y0,x0=1080-H-20,960-W//2;f[y0:y0+H,x0:x0+W]=(f[y0:y0+H,x0:x0+W]*.12+rd*.88).astype(np.uint8)
        pr.stdin.write(f.tobytes())
    n+=1
pr.stdin.close();pr.wait()
