"""File içinde kısa süre görünen, parlak, top boyunda cisim: iki kale kamerasını baştan sona tarar -> tam/file_hareket{1,2}.npy (zaman, x, y, alan, toplam hareket)"""
import sys,subprocess,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,video;from gol_puan import hacim,pts,fa,fb,kir,KL
def tara(ad):
    c,kx,yon=KL[ad];G=(0,200,300,320) if c==1 else (0,330,300,320);s=1280/1920 if c==1 else 1
    g=[int(round(v*s/2)*2) for v in G];vf=f'crop={g[2]}:{g[3]}:{g[0]}:{g[1]},scale=300:320,format=gray'
    P=subprocess.Popen(['/opt/homebrew/bin/ffmpeg','-v','error','-i',video(c),'-fps_mode','passthrough','-vf',vf,'-f','rawvideo','-'],stdout=subprocess.PIPE)
    h=hacim(c,kx,yon,.05,1.3).reshape(-1,2)-[G[0],G[1]];M=np.zeros((320,300),np.uint8);cv2.fillConvexPoly(M,h.astype(np.int32),1);O=[];B=[];i=0;D=15   # ±0.5 sn
    def isle(T,T0,b,e):
        for j in range(b,e):
            bg=np.median(T[max(0,j-D*2):j+D*2+1:5],0);d=T[j].astype(np.int16)-bg;d[M==0]=0;ust=(d>22).astype(np.uint8);top=int((np.abs(d)>22).sum())
            if top<25:continue
            ust=cv2.morphologyEx(ust,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));n,_,st,ce=cv2.connectedComponentsWithStats(ust)
            for a in range(1,n):
                if 70<=st[a,4]<=1100 and max(st[a,2],st[a,3])<60:O.append((T0+j,ce[a][0]+G[0],ce[a][1]+G[1],st[a,4],top,d[_==a].mean()))
    K=900;buf=np.zeros((0,320,300),np.uint8);t0=0
    while True:
        r=P.stdout.read(K*96000);n=len(r)//96000;A=np.frombuffer(r[:n*96000],np.uint8).reshape(n,320,300);son=n<K;buf=np.concatenate([buf,A]);b=0 if t0==0 else D*2;e=len(buf) if son else len(buf)-D*2;isle(buf,t0,b,e)
        if son:break
        t0+=e-D*2;buf=buf[e-D*2:]
    O=np.array(O,np.float32);t=pts[c][np.minimum(O[:,0].astype(int),len(pts[c])-1)];t=t-np.where(t-fa<kir,fa,fb) if c==1 else t;np.save(f'{MK}/file_hareket{c}.npy',np.c_[t,O[:,1:]]);print(ad,len(O))
tara(sys.argv[1])
