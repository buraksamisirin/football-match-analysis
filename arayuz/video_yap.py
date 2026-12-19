"""Yakın çekim videosu: stdin'den iş (JSON), argüman çıktı.mp4. İş: {mac, parcalar:[[k0,k1],..] (kare), oyuncu: no|null, isaret: bool, isim}. İlerlemeyi yüzde olarak yazar."""
import json,os,subprocess,sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from takip import Mac,gs,kamera_sec
FF,cikti=sys.argv[1:3];I=json.load(sys.stdin);M=Mac(I['mac']);G,Y,FPS=1280,720,30;F=M.F
TK=np.fromfile(M.d+'/takip.bin',np.int16).reshape(M.N,8).astype(float);oy=I.get('oyuncu');i=M.no.index(oy) if oy is not None else None
pr=subprocess.Popen([FF,'-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{G}x{Y}','-r',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','fast','-crf','24','-maxrate','5M','-bufsize','10M','-pix_fmt','yuv420p','-movflags','+faststart',cikti],stdin=subprocess.PIPE)
def levha(metin):
    f=ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',30,index=2);w=int(f.getlength(metin))+36;im=Image.new('RGBA',(w,52),(29,74,58,235));ImageDraw.Draw(im).text((18,25),metin,font=f,fill='white',anchor='lm');return np.array(im)[:,:,[2,1,0,3]]
lv=levha(I['isim']) if I.get('isim') else None;toplam=sum(b-a for a,b in I['parcalar'])/F*FPS;yapilan=0;onceki=-1
def doldur(x):  # görünmediği anları aradan tamamla
    o=np.isfinite(x);return np.interp(np.arange(len(x)),np.where(o)[0],x[o]) if o.any() else np.full(len(x),np.nan)
for a,b in I['parcalar']:
    a,b=max(int(a),0),min(int(b),M.N-1);pa,pb=max(a-45,0),min(b+45,M.N);say=int(round((b-a)/F*FPS));iz=None
    if i is None:kam=TK[:,0].astype(int);yol={n:TK[:,s:s+3] for n,s in((1,1),(2,4))};bas=0
    else:
        x=np.stack([doldur(M.X[i,pa:pb,e]) for e in(0,1)],1)
        if not np.isfinite(x).all():x=np.tile([M.L/2,M.W/2],(pb-pa,1))
        t=M.T[pa:pb,:2];w=np.where((M.T[pa:pb,3]>0)&(TK[pa:pb,7]>=55)&(np.hypot(*(t-x).T)<9),.45,0);h=x+(t-x)*gs(w,.4*F)[:,None]
        n=2 if h[:,0].mean()<M.L/2 else 1;kam=np.full(pb-pa,n);yol={n:M.yol(h[:,0],h[:,1],n)};bas=pa;iz=x
    kk=a+np.arange(say)*F/FPS;kn=kam[np.clip(np.round(kk).astype(int)-bas,0,len(kam)-1)];sin=np.r_[0,np.where(np.diff(kn))[0]+1,say]
    for s0,s1 in zip(sin[:-1],sin[1:]):
        n=int(kn[s0]);dosya=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',M.m['video'][str(n)]))
        oku=subprocess.Popen([FF,'-v','error','-nostdin','-ss',f'{max(M.saat(n,kk[s0]),0):.3f}','-i',dosya,'-vf',f'fps={FPS},scale=1920:1080','-frames:v',str(s1-s0),'-f','rawvideo','-pix_fmt','bgr24','pipe:1'],stdout=subprocess.PIPE,bufsize=1920*1080*3);f=None
        for j in range(s0,s1):
            ham=oku.stdout.read(1920*1080*3)
            if len(ham)==1920*1080*3:f=np.frombuffer(ham,np.uint8).reshape(1080,1920,3)
            if f is None:f=np.zeros((1080,1920,3),np.uint8)
            q=kk[j]-bas;k0=int(np.clip(np.floor(q),0,len(yol[n])-2));u,v,w=yol[n][k0]+(yol[n][k0+1]-yol[n][k0])*(q-k0);z=G/w
            o=cv2.warpAffine(f,np.float32([[z,0,G/2-u*z],[0,z,Y/2-v*z]]),(G,Y),flags=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
            if i is not None and I.get('isaret'):
                g=iz[k0]+(iz[k0+1]-iz[k0])*(q-k0);bx,by=M.izdus(n,g[0],g[1],1.9);X,Yy=(bx-u)*z+G/2,(by-v)*z+Y/2;c=np.array([[X-13,Yy-20],[X+13,Yy-20],[X,Yy]])
                cv2.fillPoly(o,[np.round(c*16).astype(np.int32)],(31,50,216),cv2.LINE_AA,4);cv2.polylines(o,[np.round(c*16).astype(np.int32)],True,(255,255,255),2,cv2.LINE_AA,4)
                if lv is not None:H,B=lv.shape[:2];p=o[Y-H-24:Y-24,24:24+B];al=lv[:,:,3:]/255;p[:]=(p*(1-al)+lv[:,:,:3]*al).astype(np.uint8)
            pr.stdin.write(o.tobytes());yapilan+=1;y=int(100*yapilan/toplam)
            if y!=onceki:onceki=y;print(f'yuzde {min(y,99)}',flush=True)
        oku.stdout.close();oku.wait()
pr.stdin.close();sys.exit(pr.wait())
