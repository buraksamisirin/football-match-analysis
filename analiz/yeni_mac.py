"""Yeni bir maçı baştan sona işler: venv/bin/python analiz/yeni_mac.py maclar/<kimlik>
Klasörde kamera1.mp4, kamera2.mp4 ve istek.json (baslik, altbaslik, kisi, linkler) bulunur. Durum durum.json'a yazılır; yarıda kalırsa yeniden çalıştırınca kaldığı adımdan sürer."""
import sys,os,json,time,subprocess,glob,shutil,re,signal
from concurrent.futures import ThreadPoolExecutor
MK=sys.argv[1].rstrip('/');KIM=os.path.basename(MK);assert re.fullmatch(r'maclar/[\w-]+',MK) and os.path.isdir(MK)
IST=json.load(open(f'{MK}/istek.json'));VERI=f'arayuz/veri/{KIM}';PY=sys.executable;OR={**os.environ,'MAC':MK,'PYTHONDONTWRITEBYTECODE':'1'};FF=shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg';FP=os.path.join(os.path.dirname(FF),'ffprobe')
LOG=open(f'{MK}/kayit.log','a');DUR=dict(pid=os.getpid(),adim='',no=0,toplam=0,yuzde=0,bitti=False,hata=None,bas=time.time(),sure={});CAN=[];IZ=f'{MK}/tamam';os.makedirs(IZ,exist_ok=True);os.makedirs(VERI,exist_ok=True)
class Dur(Exception):pass
class Bekle(Exception):pass
def yaz(**q):DUR.update(q,an=time.time());t=f'{MK}/durum.json.gecici';json.dump(DUR,open(t,'w'),ensure_ascii=False);os.replace(t,f'{MK}/durum.json')
def kos(a,ck=None,hatalar={}):
    """Bir betiği çalıştırır; ck verilirse çıktısı önce geçici dosyaya, bitince asıl yerine yazılır."""
    if ck and os.path.exists(ck):return
    o=open(ck+'.gecici','w') if ck else LOG;p=subprocess.Popen([str(v) for v in a],stdout=o,stderr=LOG,env=OR);CAN.append(p);k=p.wait();CAN.remove(p)
    if ck:o.close()
    if k in hatalar:raise Dur(hatalar[k])
    if k:raise RuntimeError(f'{os.path.basename(str(a[1]) if str(a[0])==PY else str(a[0]))} {k}')
    if ck:os.replace(ck+'.gecici',ck)
def py(b,*a,**k):kos([PY,'-W','ignore',b,*a],**k)
def havuz(n,isler,olc=None):
    with ThreadPoolExecutor(n) as H:
        S=[H.submit(*q) for q in isler]
        while not all(s.done() for s in S):
            time.sleep(1)
            if any(s.done() and s.exception() for s in S):
                for s in S:s.cancel()
                break
            if olc:ic(olc())
            else:ic(sum(s.done() for s in S)/len(S))
        for s in S:
            if not s.cancelled():s.result()
def satir(p):
    try:return sum(1 for _ in open(p))
    except OSError:return 0
pts=lambda c:[float(v) for v in open(f'{MK}/pts{c}.txt')]
def indir():   # videoları dosya yerine linkten alan isteğe bağlı yerel eklenti; eklenti yoksa bu adım hiç çalışmaz
    sys.path.insert(0,os.getcwd());from yerel import ekle;ekle.indir(globals())
def zaman(v):   # videodaki karelerin saniyeleri ve kesilebilecek (anahtar) kareler
    r=subprocess.run([FP,'-v','error','-select_streams','v:0','-show_entries','packet=pts_time,flags','-of','csv=p=0',v],capture_output=True,text=True).stdout;S=[q.split(',') for q in r.split()];S=[(float(q[0]),'K' in q[1]) for q in S if q[0] not in('','N/A')];return sorted(q[0] for q in S),sorted(q[0] for q in S if q[1])
def hazirla():
    P0=[]
    for c in(1,2):
        v=f'{MK}/kamera{c}.mp4'
        if not os.path.exists(v):raise Dur(f'{c}. kameranın videosu yok.')
        r=subprocess.run([FP,'-v','error','-select_streams','v:0','-show_entries','stream=codec_name,r_frame_rate,avg_frame_rate,width','-of','json',v],capture_output=True,text=True)
        try:s=json.loads(r.stdout)['streams'][0];a,b=s['avg_frame_rate'].split('/');f=int(a)/int(b)
        except (ValueError,KeyError,IndexError,ZeroDivisionError):raise Dur(f'{c}. kameranın dosyası video olarak açılamadı.')
        if s['codec_name']!='h264' or not 28.5<f<31.5:
            kos([FF,'-v','error','-nostdin','-y','-i',v,'-r','30','-c:v','h264_videotoolbox','-b:v','8M','-an','-movflags','+faststart',f'{MK}/cevrilen.mp4']);os.replace(f'{MK}/cevrilen.mp4',v)
        T=zaman(v)[0]
        if not T or T[-1]-T[0]<300:raise Dur(f'{c}. kameranın videosu 5 dakikadan kısa. Maçın tamamını ver.')
        P0.append(T[0]);open(f'{MK}/pts{c}.txt','w').write('\n'.join(f'{t-T[0]:.6f}' for t in T)+'\n')
    n=[pts(c)[-1] for c in(1,2)]
    if abs(n[0]-n[1])>.35*max(n):raise Dur('İki videonun uzunluğu çok farklı. Aynı maçın iki kamerası olduğundan emin ol.')
    b=dict(kisi=int(IST['kisi']),pts0=P0,son=int(min(n)));json.dump(b,open(f'{MK}/bilgi.json','w'))
def kirp():   # maçın başını ve sonunu kullanıcı sitede seçer; seçene kadar iş kapanır, seçince sunucu yeniden başlatır
    if 'kirp' not in IST:raise Bekle
def kes():
    """Seçilen aralığı iki videodan da keser. Yeniden sıkıştırmaz, o yüzden en yakın önceki anahtar kareden başlar; videoların tamamı tumu1/tumu2.mp4 olarak kalır."""
    q=IST.get('kirp') or {}
    if q.get('bas') is None and q.get('son') is None:return
    P0=[];n=[];g=json.load(open(f'{MK}/bilgi.json'));k2=None
    for c in(2,1):   # takip 2. kameranın saatiyle ve 2. saniyeden başlar; 1. kamera saat farkı için biraz daha geniş kesilir
        v,t=f'{MK}/kamera{c}.mp4',f'{MK}/tumu{c}.mp4'
        if not os.path.exists(t):os.replace(v,t)
        T,K=zaman(t);son=T[-1]-T[0] if q.get('son') is None else min(q['son']+6,T[-1]-T[0]);b=max((q.get('bas') or 0)-2 if c==2 else k2-5,0);k=max([x-T[0] for x in K if x-T[0]<=b+.001] or [0])
        if c==2:k2=k
        kos([FF,'-v','error','-nostdin','-y',*(['-ss',f'{T[0]+k+.02:.3f}'] if k else []),'-i',t,'-t',f'{son-k+.05:.3f}','-map','0:v:0','-c','copy','-avoid_negative_ts','make_zero','-movflags','+faststart',f'{MK}/kesilen.mp4']);Z=zaman(f'{MK}/kesilen.mp4')[0]
        if not Z or abs(Z[-1]-Z[0]-(son-k))>1.5:raise RuntimeError(f'kesme tutmadı kamera{c} {Z[-1]-Z[0] if Z else 0:.1f} {son-k:.1f}')
        os.replace(f'{MK}/kesilen.mp4',v);open(f'{MK}/pts{c}.txt','w').write('\n'.join(f'{x-Z[0]:.6f}' for x in Z)+'\n');P0.insert(0,Z[0]);n.append(Z[-1]-Z[0]);LOG.write(f'kesildi kamera{c}: {k:.2f} - {son:.2f} sn\n')
    g.update(pts0=P0,son=int(min(n)));g.pop('elleSon',None)
    if q.get('son') is not None:g['elleSon']=q['son']-k2
    json.dump(g,open(f'{MK}/bilgi.json','w'))
def saha():
    def bos():
        I=[]
        for c in(1,2):
            s=pts(c)[-1]/4;I+=[(py_,'analiz/bos_tam.py',f'{MK}/kamera{c}.mp4',f'{MK}/bos{c}_{i}.png',i*s,(i+1)*s) for i in range(4)]
        havuz(4,I)
    def py_(*a):py(*a)
    kes();bos();yok='Bu sahayı ya da kameraların yerini tanımıyorum. Şimdilik yalnızca Cennet Barbaros’taki iki köşe kamerasıyla çekilen maçlar işlenebiliyor. Yeni saha için bir kez ölçü çıkarmak gerekiyor (analiz/kalibre2.py).'
    try:py('analiz/kamera_kontrol.py',hatalar={3:yok,4:'TERS'})
    except Dur as e:
        if str(e)!='TERS':raise
        for a in('kamera{}.mp4','pts{}.txt','tumu{}.mp4'):
            x,y=[f'{MK}/'+a.format(c) for c in(1,2)]
            if os.path.exists(x):os.replace(x,x+'.tut');os.replace(y,x);os.replace(x+'.tut',y)
        g=json.load(open(f'{MK}/bilgi.json'));g['pts0']=g['pts0'][::-1];json.dump(g,open(f'{MK}/bilgi.json','w'));kes();bos();py('analiz/kamera_kontrol.py',hatalar={3:yok,4:yok})
def bul():
    I=[];KB=9000;N={c:len(pts(c)) for c in(1,2)};os.makedirs(f'{MK}/parca',exist_ok=True)
    for c in(1,2):
        for i,a in enumerate(range(0,N[c],KB)):I.append((kos,['analiz/insan_bul3',f'{MK}/kamera{c}.mp4',2,f'{MK}/pts{c}.txt',a,min(a+KB,N[c])],f'{MK}/parca/insan{c}_{i:02d}.csv'))
    def top(c):
        if not os.path.exists(f'{MK}/top{c}.npy'):py('analiz/top_wasb.py',f'{MK}/kamera{c}.mp4',c,f'{MK}/top{c}_g.npy',0,999999,'modeller/top_saha_c.pth',3,ck=f'{MK}/top{c}.log');os.replace(f'{MK}/top{c}_g.npy',f'{MK}/top{c}.npy')
    def son(p):
        try:
            with open(p,'rb') as f:f.seek(max(0,os.path.getsize(p)-400));L=f.read().decode(errors='ignore').strip().split('\n');return int(float(L[-1 if len(L)<2 else -2].split(',')[0].split()[0]))
        except (OSError,ValueError,IndexError):return None
    def olc():
        x=0
        for _,a,p in I:
            if os.path.exists(p):x+=a[5]-a[4]
            else:s=son(p+'.gecici');x+=max(0,s-a[4]) if s is not None else 0
        y=sum(N[c] if os.path.exists(f'{MK}/top{c}.npy') else (son(f'{MK}/top{c}.log.gecici') or 0) for c in(1,2));t=N[1]+N[2];return min(x/t,y/t)*.5+(x+y)/t/4
    havuz(8,[(top,1),(top,2),*I],olc)
    for c in(1,2):
        with open(f'{MK}/kisi{c}.csv','w') as f:
            for p in sorted(glob.glob(f'{MK}/parca/insan{c}_*.csv')):f.write(open(p).read())
def konum():
    I=[]
    for c in(1,2):
        n=len(pts(c))
        for f in glob.glob(f'{MK}/ham{c}_*.npy'):os.remove(f)
        I+=[(py,'analiz/tespit_tam.py',f'{MK}/kamera{c}.mp4',c,f'{MK}/kisi{c}.csv',f'{MK}/ham{c}_{i:02d}.npy',a,min(a+7100,n)) for i,a in enumerate(range(0,n,7100))]
    havuz(7,I);py('analiz/renk.py',hatalar={3:'İki takımın formasını birbirinden ayıramadım. Renkler çok yakın olabilir.'})
    g=json.load(open(f'{MK}/bilgi.json'))
    py('analiz/saat_farki.py',hatalar={3:'İki videodaki oyuncular birbirini tutmuyor. Videolar farklı maçlardan olabilir.'})
def takip():
    g=json.load(open(f'{MK}/bilgi.json'));py('analiz/birlestir.py','tam',0,'tam',0,0,2,min(g['ortak']-3,g.get('elleSon',1e9)-2),f'{MK}/oyuncu2',ck=f'{MK}/birlestir.log');py('analiz/mac_sonu.py')
def kimlik():
    K=f'{MK}/kim';os.makedirs(K,exist_ok=True);havuz(6,[(py,'analiz/kirp_oyuncu.py',c,i,6,f'{K}/k{c}_{i}.npz') for c in(1,2) for i in range(6)],lambda:.2*len(glob.glob(f'{K}/k*.npz'))/12)
    py('analiz/kirp_birlestir.py',MK);havuz(1,[(egit_,)],lambda:.25+.6*min(satir(f'{K}/egit.log.gecici')/11,1));py('analiz/kimlik_ata.py',MK);ic(.95);py('analiz/kimlik_uygula.py',MK);py('analiz/saglam.py')
def egit_():kos([PY,'-u','analiz/kimlik_egit.py',MK],ck=f'{MK}/kim/egit.log')
def top_yol():
    s=json.load(open(f'{MK}/bilgi.json'))['son'];n=-(-(s-2)//118);havuz(7,[(py,'analiz/top_takip.py',2+i*118,2+i*118+120,f'{MK}/ty_{i:02d}.pkl') for i in range(n)]);py('analiz/top_birlestir.py')
def goller():
    havuz(2,[(py,'analiz/file_hareket.py',a) for a in('sol','sag')]);py('analiz/gol_bul.py')
def yayinla():
    g=json.load(open(f'{MK}/bilgi.json'));u=[]
    if g.get('kaleDegisti'):u.append('Takımlar maç içinde kale değiştirmiş görünüyor. Bunu henüz desteklemiyorum: goller yanlış takıma yazılabilir, taktik sayfaları yanıltıcı olur.')
    if g.get('formaBelirsiz'):u.append('Formalardan bazı oyuncuların hangi takımda olduğu kesin anlaşılamadı. Oyuncular bölümünde iki takımın kadrosuna bak, biri yanlış takımda olabilir.')
    if g.get('farkSapma',0)>.25:u.append('İki kameranın saati maç boyunca tam oturmadı, oyuncu yerleri biraz kayabilir.')
    g['uyari']=u;json.dump(g,open(f'{MK}/bilgi.json','w'));py('arayuz/veri_yaz.py',f'{MK}/oyuncu3.pkl',KIM,IST.get('baslik') or g.get('sahaAdi') or 'Yeni maç',IST['altbaslik'],f'{MK}/kamera1.mp4',f'{MK}/kamera2.mp4',2);ic(.05);karisan();ic(.15);paslar();ic(.4);py('arayuz/takip.py',KIM);ic(.45)
    D=f'{MK}/kart';shutil.rmtree(D,ignore_errors=True);os.makedirs(D);py('analiz/kart_foto.py','aday',D,120);ic(.8);L='\n'.join(os.path.abspath(p) for p in sorted(glob.glob(D+'/*.png')));r=subprocess.run(['analiz/yuz_bul'],input=L+'\n',capture_output=True,text=True);open(f'{D}/yuz.txt','w').write(r.stdout);py('analiz/kart_sec.py')
def karisan():   # numaranın yanlış kişiye geçtiği anlar; olmazsa maç yine açılır, eski kaba liste kalır
    K=f'{MK}/kim/karisan';os.makedirs(K,exist_ok=True)
    try:havuz(6,[(py,'analiz/karisan.py','kes',K,c,i,4) for c in(1,2) for i in range(4)],lambda:.05);py('analiz/karisan.py','bul',K)
    except RuntimeError as e:LOG.write(f'karisan atlandı: {e}\n')
def paslar():   # pas ağı için topun yolu, top olmayan adaylar (ayakkabı, kafa, el) elenerek yeniden çıkarılır; olmazsa site pas sekmesiz açılır
    K=f'{MK}/pas';os.makedirs(K,exist_ok=True)
    try:
        havuz(8,[(py,'analiz/top_ele.py','kes',K,c,i,4) for c in(1,2) for i in range(4)],lambda:.15);py('analiz/top_ele.py','puanla',K,'modeller/top_ele.pth',K)
        for f in('pts1.txt','pts2.txt','fark.txt','kisi1.csv','kisi2.csv','bilgi.json','kalibrasyon.json'):
            if os.path.exists(f'{MK}/{f}') and not os.path.lexists(f'{K}/{f}'):os.symlink(os.path.abspath(f'{MK}/{f}'),f'{K}/{f}')
        s=json.load(open(f'{MK}/bilgi.json'))['son'];OR['MAC']=K
        try:havuz(7,[(py,'analiz/top_takip.py',2+i*118,2+i*118+120,f'{K}/ty_{i:02d}.pkl') for i in range(-(-(s-2)//118))],lambda:.25);py('analiz/top_birlestir.py')
        finally:OR['MAC']=MK
        py('analiz/pas_bul.py',K)
    except RuntimeError as e:LOG.write(f'pas atlandı: {e}\n')
    if os.path.exists(f'{K}/top_yol.npz'):   # kaçan goller; olmazsa site o sekme olmadan açılır
        try:py('analiz/sut_bul.py',K)
        except RuntimeError as e:LOG.write(f'şut atlandı: {e}\n')
def temizle():
    for p in('kim','kart','parca','pas'):shutil.rmtree(f'{MK}/{p}',ignore_errors=True)
    for p in glob.glob(f'{MK}/ham*.npy'):os.remove(p)
    try:os.remove(f'{VERI}/hazir_degil')
    except OSError:pass
ADIM=[('indir','Videolar indiriliyor',indir,200 if IST.get('linkler') else 0),('hazirla','Videolar hazırlanıyor',hazirla,20),('kirp','Maçın başı ve sonu bekleniyor',kirp,1),('saha','Saha ve kameralar kontrol ediliyor',saha,60),('bul','Oyuncular ve top aranıyor',bul,2400),('konum','Takımlar ayrılıyor',konum,240),('takip','Oyuncular takip ediliyor',takip,120),('kimlik','Kimin kim olduğu bulunuyor',kimlik,900),('top','Topun yolu çıkarılıyor',top_yol,120),('gol','Goller aranıyor',goller,120),('yayin','Fotoğraflar ve site hazırlanıyor',yayinla,460),('temizle','Son düzenleme',temizle,2)]
TOP=sum(a[3] for a in ADIM);gecen=0;son_y=-1
def ic(p):
    global son_y
    y=min(99,int(100*(gecen+AG*min(max(p,0),1))/TOP))
    if y!=son_y:son_y=y;yaz(yuzde=y)
def bitir(*_):
    for p in list(CAN):
        try:p.terminate()
        except OSError:pass
    yaz(hata='Durduruldu.');os._exit(1)
signal.signal(signal.SIGTERM,bitir)
if not os.path.exists(f'{VERI}/mac.json'):open(f'{VERI}/hazir_degil','w').close()
DUR['basYuzde']=int(100*sum(a[3] for a in ADIM if os.path.exists(f'{IZ}/{a[0]}'))/TOP)
try:
    for i,(k,ad,fn,AG) in enumerate(ADIM):
        if AG and not os.path.exists(f'{IZ}/{k}'):
            yaz(adim=ad,no=i+1,toplam=len(ADIM));ic(0);t=time.time();LOG.write(f'\n=== {k} {time.strftime("%H:%M:%S")}\n');LOG.flush();fn();open(f'{IZ}/{k}','w').write(f'{time.time()-t:.0f}');DUR['sure'][k]=round(time.time()-t);LOG.write(f'--- {k} {time.time()-t:.0f} sn\n');LOG.flush()
        gecen+=AG
    yaz(adim='Maç hazır',yuzde=100,bitti=True)
except Bekle:yaz(bekliyor=True)
except Dur as e:yaz(hata=str(e));sys.exit(2)
except Exception as e:
    import traceback;traceback.print_exc(file=LOG);LOG.flush();yaz(hata=f'"{DUR["adim"]}" adımında beklenmeyen bir hata oldu. Devam et’e basınca o adımdan yeniden dener. Yine olursa maç klasöründeki kayit.log dosyasına bak.');sys.exit(1)
