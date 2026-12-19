"""Maç özeti: bütün goller arka arkaya, üstte skor, golden sonra atan ve asist. stdin'den iş (JSON), argüman ffmpeg ve çıktı.mp4.
İş: {mac, goller:[{k,takim,atan,asist,kk,cizim}], isim:{no:ad}, tek, skor}. tek: yalnız bir gol, açılış ve kapanış yok, skor o golden önceki skor. cizim: cizim.py. Her gol, atılan kalenin kamerasından gösterilir. İlerlemeyi yüzde olarak yazar."""
import json,os,subprocess,sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from takip import Mac
from cizim import Cizim,denetle
FF,cikti=sys.argv[1:3];I=json.load(sys.stdin);M=Mac(I['mac']);G,Y,FPS=1280,720,30;F=M.F;KOK=os.path.dirname(os.path.abspath(__file__))
TEK=bool(I.get('tek'));DON=2.6   # DON: boştaki rakip okunsun diye görüntünün donduğu süre
ONCE,SONRA,YAVAS=7,2.6,(-.8,.7)   # gol anına göre saniye; arada görüntü yarı hızda
TK=np.fromfile(M.d+'/takip.bin',np.int16).reshape(M.N,8).astype(float);O={o['no']:o for o in M.m['oyuncu']};isim=I.get('isim') or {}
BRANDA,BEYAZ,KOYU,YAZI,SARI=(29,74,58),(251,252,250),(38,48,58),(23,35,30),(242,192,20)
yz=lambda b,i=2:ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',b,index=i)   # 2: yarı kalın, 5: orta
din=lambda b:ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf',b)
ad=lambda n:isim.get(str(n)) or f'{n} numara'
TR={'Beyaz':(BEYAZ,YAZI),'Açık':(BEYAZ,YAZI),'Koyu':(KOYU,(255,255,255)),'Gri':((154,166,160),YAZI),'Kırmızı':((143,29,44),(255,255,255)),'Turuncu':((232,116,28),YAZI),'Sarı':((243,217,91),YAZI),'Yeşil':((35,128,61),(255,255,255)),'Mavi':((31,95,176),(255,255,255)),'Lacivert':((29,42,85),(255,255,255)),'Karışık':((138,122,100),(255,255,255)),'Mor':((122,61,148),(255,255,255))}
TAD=[t['ad'] for t in M.m.get('takim') or [{'ad':'Beyaz'},{'ad':'Koyu'}]]
zem=lambda t:TR[TAD[t!='beyaz']]
def sigdir(m,w,b,i=2):
    while yz(b,i).getlength(m)>w and b>14:b-=1
    return yz(b,i)
def tabela(s,dk,yeni=None):   # skor; yeni gol atan takımın sayısı sarı zeminde
    im=Image.new('RGBA',(430,64));d=ImageDraw.Draw(im);x=0
    for t,a,u in(('beyaz',TAD[0],0),('koyu',TAD[1],1)):
        z,y=zem(t);d.rectangle((x,0,x+169,63),fill=z+(255,));n=str(s[u]);sx=x+136 if u==0 else x+33
        if yeni==t:d.rectangle((x+102 if u==0 else x,0,x+169 if u==0 else x+67,63),fill=SARI+(255,))
        d.text((sx,36),n,font=din(58),fill=YAZI if yeni==t else y,anchor='mm');d.text((x+16,32) if u==0 else (x+154,32),a,font=yz(23),fill=y,anchor='lm' if u==0 else 'rm');x+=170
    d.rectangle((340,0,429,63),fill=BRANDA+(255,));d.text((385,36),dk,font=din(34),fill='white',anchor='mm');return np.array(im)
def serit(g):   # golü atan ve asist
    z,y=zem(g['takim']);T=TAD[g['takim']!='beyaz'];a=g.get('atan');ust=ad(a) if a else 'Kendi kalesine' if g.get('kk') else f'{T} takım';alt=f"asist {ad(g['asist'])}" if g.get('asist') else ''
    f=sigdir(ust,560,44);f2=sigdir(alt,560,26,5);w=int(max(f.getlength(ust),f2.getlength(alt)))+60+(104 if a else 0);im=Image.new('RGBA',(w,104),z+(255,));d=ImageDraw.Draw(im);x=28
    if a:d.rectangle((0,0,103,103),fill=BRANDA+(255,));d.text((52,58),str(a),font=din(82),fill='white',anchor='mm');x=128
    d.text((x,36 if alt else 52),ust,font=f,fill=y,anchor='lm');d.text((x,77),alt,font=f2,fill=y,anchor='lm');return np.array(im)
def koy(o,im,x,y,s=1.):
    im=im[:,:max(0,G-x)];h,w=im.shape[:2];al=im[:,:,3:]/255*s;p=o[y:y+h,x:x+w];p[:]=(p*(1-al)+im[:,:,[2,1,0]]*al).astype(np.uint8)
def bgr(im):return np.array(im.convert('RGB'))[:,:,::-1].copy()
def acilis(n):
    im=Image.new('RGB',(G,Y),BRANDA);d=ImageDraw.Draw(im);b=M.m['baslik'];d.text((G/2,300),b,font=sigdir(b,1100,66),fill='white',anchor='mm');d.text((G/2,380),M.m['altbaslik'].split(',')[0],font=yz(32,5),fill=(201,218,210),anchor='mm');d.text((G/2,470),f'Maçın {n} golü' if n>1 else 'Maçın golü',font=yz(32),fill=SARI,anchor='mm');return bgr(im)
def kapanis(s):
    im=Image.new('RGB',(G,Y),zem('beyaz')[0]);d=ImageDraw.Draw(im);d.rectangle((G//2,0,G,Y),fill=zem('koyu')[0])
    for u,(t,a) in enumerate((('beyaz',TAD[0]),('koyu',TAD[1]))):
        y=zem(t)[1];x,an=(G//2-40,'r') if u==0 else (G//2+40,'l');d.text((x,96),a,font=yz(34),fill=y,anchor=an+'m');d.text((x,240),str(s[u]),font=din(230),fill=y,anchor=an+'m');S={}
        for g in I['goller']:
            if g['takim']==t and g.get('atan'):S[g['atan']]=S.get(g['atan'],0)+1
        L=sorted(S.items(),key=lambda q:-q[1])[:9];ara=min(42,340//max(len(L),1))
        for j,(n,c) in enumerate(L):
            yy=372+j*ara;nx=x-58 if u==0 else x+58;d.text((x,yy+3),str(c),font=din(36),fill=y,anchor=an+'m');d.text((nx,yy),ad(n),font=sigdir(ad(n),480,27,5),fill=y,anchor=an+'m')
    return bgr(im)
pr=subprocess.Popen([FF,'-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{G}x{Y}','-r',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','fast','-crf','25','-maxrate','3M','-bufsize','6M','-pix_fmt','yuv420p','-movflags','+faststart',cikti],stdin=subprocess.PIPE)
son=None;gecis=None;sayac=0;yapilan=0;onceki=-1
def bolum():
    global gecis,sayac
    gecis=son;sayac=0
def yaz(o):   # bölümler arası kısa erime
    global son,sayac,yapilan,onceki
    if gecis is not None and sayac<9:a=(sayac+1)/10;o=cv2.addWeighted(o,a,gecis,1-a,0)
    sayac+=1;son=o;pr.stdin.write(o.tobytes());yapilan+=1;y=min(99,int(100*yapilan/toplam))
    if y!=onceki:onceki=y;print(f'yuzde {y}',flush=True)
GL=sorted(I['goller'],key=lambda g:g['k'])
def kareler(k):   # çıktı karelerinin maçtaki yeri (kare no) ve ham videodaki sırası
    u=np.concatenate([np.arange(-ONCE,YAVAS[0],1/FPS),np.arange(*YAVAS,.5/FPS),np.arange(YAVAS[1],SONRA,1/FPS)]);u=u[(k+u*F>=0)&(k+u*F<=M.N-2)];return u
U=[kareler(g['k']) for g in GL];CZ=[denetle(g.get('cizim'),M.N-1) for g in GL];toplam=sum(map(len,U))+(0 if TEK else int(2.4*FPS)+int(4.5*FPS))+sum(int(DON*FPS) for c in CZ if c and c['bos'])
for _ in range(0 if TEK else int(2.4*FPS)):yaz(acilis(len(GL)) if son is None else son)
skor=list(I.get('skor') or [0,0]) if TEK else [0,0];yum=lambda x:x*x*(3-2*x)
for g,u,cz in zip(GL,U,CZ):
    bolum();k=g['k'];n=2 if g['takim']=='koyu' else 1;s=M.m['t0']+k/F;dk=f'{int(s//60)}:{int(s%60):02d}';t0=tabela(skor,dk);skor[g['takim']=='koyu']+=1;t1=tabela(skor,dk,g['takim']);t2=tabela(skor,dk);ser=serit(g)
    _,kv=M.izdus(n,0 if n==2 else M.L,M.W/2,1);kw=1120.;hedef=np.array([kw/2,np.clip(kv-10,kw*.28125,1080-kw*.28125),kw])   # gol anında kaleyi mutlaka gösteren kadraj; iki kamerada da kale sol kenarda
    gir,sur=-3.6,2.4;don=None
    if cz and cz['kam']==n:hedef=np.array(cz['kadraj'],float);don=(cz['an']-k)/F if cz['bos'] else None;gir,sur=(cz['an']-k)/F-1.8,1.4   # çizim başlamadan kadraj genişler
    cizer=Cizim(M,cz,n,zem(g['takim'])[0][::-1]) if cz and cz['kam']==n else None
    bas=k+u[0]*F;dosya=os.path.normpath(os.path.join(KOK,'..',M.m['video'][str(n)]));sira=np.round((u-u[0])*FPS).astype(int)
    oku=subprocess.Popen([FF,'-v','error','-nostdin','-ss',f'{max(M.saat(n,bas),0):.3f}','-i',dosya,'-vf',f'fps={FPS},scale=1920:1080','-frames:v',str(sira[-1]+1),'-f','rawvideo','-pix_fmt','bgr24','pipe:1'],stdout=subprocess.PIPE,bufsize=1920*1080*3);f=np.zeros((1080,1920,3),np.uint8);okunan=-1
    for j,(x,r) in enumerate(zip(u,sira)):
        while okunan<r:
            ham=oku.stdout.read(1920*1080*3);okunan+=1
            if len(ham)==1920*1080*3:f=np.frombuffer(ham,np.uint8).reshape(1080,1920,3)
        q=k+x*F;k0=int(np.clip(np.floor(q),0,M.N-2));S=1 if n==1 else 4;c=TK[k0,S:S+3]+(TK[k0+1,S:S+3]-TK[k0,S:S+3])*(q-k0);a=yum(np.clip((x-gir)/sur,0,1));c=c*(1-a)+hedef*a;z=G/c[2]
        o=cv2.warpAffine(f,np.float32([[z,0,G/2-c[0]*z],[0,z,Y/2-c[1]*z]]),(G,Y),flags=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
        if cizer:cizer.ciz(o,q,c)
        koy(o,t0 if x<0 else t1 if x<1.2 else t2,28,28)
        if x>=0:
            b=yum(min(1.,(j-np.searchsorted(u,0)+1)/10));koy(o,ser[:,int(ser.shape[1]*(1-b)):],28,Y-132)
        yaz(o)
        if don is not None and x>=don:
            don=None
            for _ in range(int(DON*FPS)):yaz(o)
    oku.stdout.close();oku.wait()
if not TEK:
    bolum();kp=kapanis(skor)
    for _ in range(int(4.5*FPS)):yaz(kp)
pr.stdin.close();sys.exit(pr.wait())
