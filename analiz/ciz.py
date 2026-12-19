"""Birleştirilmiş sonucu çizer: iki kamera + kuşbakışı + tablo. ciz.py onek cikti.mp4 [bas] [sure]"""
import sys,cv2,pickle,subprocess,numpy as np
sys.path.insert(0,'analiz');from saha import yukle
from PIL import Image,ImageDraw,ImageFont
Z=pickle.load(open(sys.argv[1]+'.pkl','rb'));K,LEN,WID,BD,BW=yukle();R=Z['R'];N=Z['N'];FPS=Z['FPS'];k0=int(float(sys.argv[3])*FPS) if len(sys.argv)>3 else 0;k1=min(N,k0+int(float(sys.argv[4])*FPS)) if len(sys.argv)>4 else N
COL={'beyaz':(245,245,245),'koyu':(255,140,40),'sari':(0,205,255)}
fn=lambda s:ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',s)
def yaz(im,L):
    p=Image.fromarray(im[:,:,::-1]);d=ImageDraw.Draw(p)
    for xy,t,s,c,an in L:d.text(xy,t,font=fn(s),fill=c[::-1],anchor=an)
    return np.array(p)[:,:,::-1].copy()
sc=930/LEN;ox,oy=(1920-930)//2,540+(540-int(WID*sc))//2;m=lambda p:(int(ox+p[0]*sc),int(oy+p[1]*sc))
base=np.full((1080,1920,3),(38,30,24),np.uint8);cv2.rectangle(base,(ox-14,540),(ox+944,1080),(52,98,40),-1);w=(215,225,215);y0,y1=WID/2-BW/2,WID/2+BW/2
for a,b in (((0,0),(LEN,WID)),((0,y0),(BD,y1)),((LEN-BD,y0),(LEN,y1))):cv2.rectangle(base,m(a),m(b),w,2,cv2.LINE_AA)
cv2.line(base,m((LEN/2,0)),m((LEN/2,WID)),w,2)
g=(170,170,170);T=[]
for x,bas,tk in ((30,'Beyaz takım',('sari','beyaz')),(1470,'Koyu takım',('koyu',))):
    T+=[((x,566),bas,26,COL[tk[-1]],'lm'),((x+20,606),'No',16,g,'mm'),((x+200,606),'Mesafe',16,g,'rm'),((x+340,606),'Anlık hız',16,g,'rm')]
    for i,r in enumerate([r for r in R if r['tk'] in tk]):r['yer']=(x,648+i*52)
base=yaz(base,T)
cap={c:cv2.VideoCapture(Z['vid'][c]) for c in (1,2)};pos={};son={}
for c in (1,2):pos[c]=int(round((Z['off'][c]+k0/FPS)*30));cap[c].set(cv2.CAP_PROP_POS_FRAMES,pos[c])
pr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r',str(FPS),'-i','-','-c:v','libx264','-crf','20','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE)
for k in range(k0,k1):
    o=base.copy();Y=[]
    for c,x0 in ((2,0),(1,960)):
        h=int(round((Z['off'][c]+k/FPS)*30))
        while pos[c]<=h:
            ok,f=cap[c].read();pos[c]+=1
            if ok:son[c]=f
        f=son[c].copy()
        for r in R:
            i=k-r['a']
            if 0<=i<len(r['x']) and r['gorunur'][i]:
                p=r['x'][i,:2];e=K[c][1](p)[0];dr=np.hypot(*(p-(np.array([0,WID]) if c==2 else np.array([LEN,0]))));s=1200/max(dr,4)
                if 0<e[0]<1920 and 0<e[1]<1100:
                    q=(int(e[0]),int(e[1]));cv2.ellipse(f,q,(int(.55*s),max(int(.18*s),4)),0,-45,235,COL[r['tk']],3,cv2.LINE_AA)
                    n=str(r['no']);u=(q[0]-9*len(n),int(e[1]-1.95*s));cv2.putText(f,n,u,0,.9,(0,0,0),6,cv2.LINE_AA);cv2.putText(f,n,u,0,.9,COL[r['tk']],2,cv2.LINE_AA)
        o[:540,x0:x0+960]=cv2.resize(f,(960,540),interpolation=cv2.INTER_AREA)
    for r in R:
        i=k-r['a'];gor=0<=i<len(r['x']) and r['gorunur'][i];C=COL[r['tk']];x,y=r['yer'];cv2.circle(o,(x+20,y),17,C,-1 if gor else 2,cv2.LINE_AA);Y.append(((x+20,y),str(r['no']),17,(20,20,20) if gor else C,'mm'))
        if 0<=i:
            j=min(i,len(r['x'])-1);v=np.hypot(*r['x'][:j+1,2:].T)*r['gorunur'][:j+1];Y+=[((x+200,y),f'{v.sum()/FPS:.0f} m',22,(235,235,235),'rm'),((x+340,y),f'{v[-1]*3.6:.0f} km/s' if gor else '–',22,(235,235,235) if gor else g,'rm')]
        if 0<=i<len(r['x']):
            t=r['x'][max(0,i-20):i+1,:2]
            if gor:
                for a,b in zip(t[:-1],t[1:]):cv2.line(o,m(a),m(b),C,2,cv2.LINE_AA)
            P=m(r['x'][i]);cv2.circle(o,P,14,C,-1 if gor else 2,cv2.LINE_AA)
            if gor:cv2.circle(o,P,14,(30,30,30),1,cv2.LINE_AA)
            Y.append((P,str(r['no']),15,(20,20,20) if gor else C,'mm'))
    o=yaz(o,Y);pr.stdin.write(o.tobytes())
pr.stdin.close();pr.wait()
