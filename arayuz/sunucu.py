"""Maç arayüzü için yerel sunucu. Kullanım: python3 sunucu.py [port] [--ev]
--ev: aynı ağdaki telefondan da açılır, ama yalnızca gizli anahtarı taşıyan linkle (Başka cihazda aç düğmesi)."""
import datetime,hmac,http.server,ipaddress,json,math,os,re,secrets,shutil,socket,signal,subprocess,sys,tempfile,threading,time,uuid
from urllib.parse import parse_qs,urlsplit
KOK=os.path.dirname(os.path.abspath(__file__));PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8770;EV='--ev' in sys.argv;ANAHTAR=UYG=None
if EV:
    a=KOK+'/.anahtar'
    if not os.path.exists(a):
        with os.fdopen(os.open(a,os.O_WRONLY|os.O_CREAT,0o600),'w') as f:f.write(secrets.token_urlsafe(12))
    ANAHTAR=open(a).read().strip()
    a=KOK+'/.anahtar_uyg'   # sahibin iPhone uygulaması: yeni maç da ekleyebilir, o yüzden arkadaşlara verilen linkten ayrı bir anahtar
    if not os.path.exists(a):
        with os.fdopen(os.open(a,os.O_WRONLY|os.O_CREAT,0o600),'w') as f:f.write(secrets.token_urlsafe(24))
    UYG=open(a).read().strip()
def ev_ip():  # paket göndermeden, ağdaki kendi adresimiz
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        try:s.connect(('192.0.2.1',9));return s.getsockname()[0]
        except OSError:return None
def ev_ad():   # Mac'in ağdaki değişmeyen adı; IP değişse de uygulama bulur
    r=subprocess.run(['/usr/sbin/scutil','--get','LocalHostName'],capture_output=True,text=True).stdout.strip();return r+'.local' if re.fullmatch(r'[\w-]+',r) else ''
TIP={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.jpg':'image/jpeg','.bin':'application/octet-stream','.mp4':'video/mp4'}
IZIN={f'127.0.0.1:{PORT}',f'localhost:{PORT}'}
FFMPEG=shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
GECICI=tempfile.TemporaryDirectory(prefix='kesit_');ISLER={};SIRA=threading.Semaphore(1)
def is_ac(ad):
    i=uuid.uuid4().hex;q=ISLER[i]=dict(id=i,ad=ad,yuzde=0,bitti=False,hata=False,boyut=0);return q,f'{GECICI.name}/{i}.mp4'
def yakin_baslat(mac,parcalar,ad,oyuncu=None,isaret=False,isim=None):
    """Topu (ya da oyuncuyu) izleyen yakın çekim; parçalar kare numarasıyla verilir ve arka arkaya eklenir."""
    m=json.load(open(f'{KOK}/veri/{mac}/mac.json'));P=[[float(a),float(b)] for a,b in parcalar]
    if not 0<len(P)<=400 or not all(0<=a<b<=m['kare'] for a,b in P) or oyuncu is not None and oyuncu not in[o['no'] for o in m['oyuncu']] or not os.path.exists(f'{KOK}/veri/{mac}/takip.bin'):raise ValueError
    return calistir('video_yap.py',ad,dict(mac=mac,parcalar=P,oyuncu=oyuncu,isaret=bool(isaret),isim=str(isim)[:40] if isim else None))
def ozet_baslat(mac,goller,isim,tek=False,skor=None):
    """Bütün goller arka arkaya, üstünde skor, atan ve asist. tek: yalnız bir gol, skor o golden önceki skor. Çizim verisini cizim.py doğrular."""
    m=json.load(open(f'{KOK}/veri/{mac}/mac.json'));no=[o['no'] for o in m['oyuncu']];G=[dict(k=int(g['k']),takim=g['takim'],atan=g.get('atan'),asist=g.get('asist'),kk=bool(g.get('kk')),cizim=g.get('cizim')) for g in goller]
    if not 0<len(G)<=100 or not all(0<=g['k']<m['kare'] and g['takim'] in('beyaz','koyu') and g['atan'] in[None,*no] and g['asist'] in[None,*no] for g in G) or not os.path.exists(f'{KOK}/veri/{mac}/takip.bin'):raise ValueError
    if tek and (len(G)!=1 or not isinstance(skor,list) or len(skor)!=2 or not all(type(x) is int and 0<=x<1000 for x in skor)):raise ValueError
    son=f"gol-{Z(m['t0']+G[0]['k']/m['fps'])}" if tek else 'goller'
    return calistir('ozet_yap.py',f"{sade(m['baslik'])}-{sade(m['altbaslik'].split(',')[0])}-{son}.mp4",dict(mac=mac,goller=G,tek=bool(tek),skor=skor if tek else None,isim={str(n):str(isim[str(n)])[:40] for n in no if isim.get(str(n))}))
def calistir(betik,ad,is_):
    q,yol=is_ac(ad);py=os.path.join(KOK,'..','venv','bin','python');veri=json.dumps(is_)
    def calis():
        with SIRA:
            try:
                p=subprocess.Popen([py,f'{KOK}/{betik}',FFMPEG,yol],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);p.stdin.write(veri);p.stdin.close()
                for l in p.stdout:
                    if l.startswith('yuzde '):q['yuzde']=int(l[6:])
                if p.wait():raise OSError(betik)
                q.update(boyut=os.path.getsize(yol),yuzde=100,bitti=True)
            except OSError as e:print('video hatası:',e,flush=True);q['hata']=True
    threading.Thread(target=calis,daemon=True).start();return q
def sade(s):return re.sub(r'[^a-z0-9]+','-',s.translate(str.maketrans('çğıöşüÇĞİIÖŞÜ','cgiosucgiiosu')).lower()).strip('-')
Z=lambda s:f'{int(round(s,1)//60)}.{int(round(s,1)%60):02d}'
def kesit_baslat(mac,bas,son,kam):
    """Ham kamera videosundan bas-son arasını (arayüzde görünen saniye) keser. Arayüzün çizimleri videoda olmadığı için kesite girmez."""
    m=json.load(open(f'{KOK}/veri/{mac}/mac.json'));en=m['t0']+(m['kare']-1)/m['fps'];bas,son=float(bas),float(son)
    if not(math.isfinite(bas) and math.isfinite(son) and m['t0']<=bas and son<=en+.1 and son-bas>=.5) or kam not in('1','2','ikisi','yakin'):raise ValueError
    sure=son-bas
    if kam=='yakin':return yakin_baslat(mac,[[(bas-m['t0'])*m['fps'],min((son-m['t0'])*m['fps'],m['kare']-1)]],f'mac-{Z(bas)}-{Z(son)}-yakin-cekim.mp4')
    def giris(n):
        x=bas-m['t0'];t=x+m['ofset'][n]
        if n=='1' and m.get('atlama') and x>=m['atlama']['sn']:t+=m['atlama']['fark']
        return['-ss',f'{max(t,0):.3f}','-t',f'{sure:.3f}','-i',os.path.normpath(os.path.join(KOK,'..',m['video'][n]))]
    if kam=='ikisi':g=giris('2')+giris('1')+['-filter_complex','[0:v]fps=30,scale=1280:720,setsar=1[a];[1:v]fps=30,scale=1280:720,setsar=1[b];[a][b]hstack=inputs=2[v]','-map','[v]']
    else:g=giris(kam)+['-map','0:v:0','-map','0:a?']
    q,yol=is_ac(f"mac-{Z(bas)}-{Z(son)}-{dict([('1','sag-kale'),('2','sol-kale'),('ikisi','iki-kamera')])[kam]}.mp4")
    def calis():
        with SIRA:
            try:
                p=subprocess.Popen([FFMPEG,'-v','error','-nostdin','-y',*g,'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart','-progress','pipe:1',yol],stdout=subprocess.PIPE,text=True)
                for l in p.stdout:
                    a=re.match(r'out_time_us=(\d+)',l)
                    if a:q['yuzde']=min(99,int(int(a[1])/1e4/sure))
                if p.wait() or not os.path.getsize(yol):raise OSError('ffmpeg')
                q.update(boyut=os.path.getsize(yol),yuzde=100,bitti=True)
            except OSError as e:print('kesit hatası:',e,flush=True);q['hata']=True
    threading.Thread(target=calis,daemon=True).start();return q
# --- yeni maç: istekler maclar/<kimlik>/ altında, işi analiz/yeni_mac.py yapar ve site kapansa da sürer
KOKU=os.path.normpath(os.path.join(KOK,'..'));MACLAR=KOKU+'/maclar';YENI=threading.Lock()
AY='Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
class Hata(Exception):pass
try:   # yeni maçın videolarını dosya yerine linkten alan isteğe bağlı yerel eklenti (yerel/ekle.py)
    sys.path.append(os.path.dirname(KOK));from yerel import ekle as EK;EK.Hata=Hata
except ImportError:EK=None
def oku(p,v=None):
    try:return json.load(open(p))
    except (OSError,ValueError):return v
def surec(pid):   # o numaradaki süreç gerçekten bizim işimiz mi
    if not pid:return False
    r=subprocess.run(['ps','-o','stat=,command=','-p',str(int(pid))],capture_output=True,text=True).stdout.strip();return 'yeni_mac.py' in r and not r.startswith('Z')
def isler():
    L=[]
    for k in sorted(os.listdir(MACLAR)) if os.path.isdir(MACLAR) else []:
        i=oku(f'{MACLAR}/{k}/istek.json')
        if not i or i.get('goruldu'):continue
        d=oku(f'{MACLAR}/{k}/durum.json',{});c=not d.get('bitti') and surec(d.get('pid'));L.append(dict(kimlik=k,altbaslik=i['altbaslik'],calisiyor=c,yuzde=d.get('yuzde',0),adim=d.get('adim') or 'Videolar bekleniyor',hata=d.get('hata'),bekliyor=bool(d.get('bekliyor')) and not c,kirpik='kirp' in i,bitti=bool(d.get('bitti')),bas=d.get('bas',0),basYuzde=d.get('basYuzde',0)))
    return L
def yeni_ac(v):
    kisi=int(v['kisi'])
    if not 5<=kisi<=8:raise Hata('Takımdaki kişi sayısı 5 ile 8 arasında olmalı.')
    L=None
    if EK and v.get('link'):L,t=EK.mac_linkleri(str(v['link'])[:300],str(v.get('link2') or '')[:300])
    else:t=datetime.datetime.strptime(str(v['tarih'])[:16],'%Y-%m-%dT%H:%M')
    k=t.strftime('mac-%Y%m%d-%H%M');alt=f'{t.day} {AY[t.month-1]} {t.year}, {t:%H:%M} – tam maç'
    with YENI:
        if any(not q['bitti'] for q in isler()):raise Hata('Önce sıradaki maç bitsin.')
        if shutil.disk_usage(KOKU).free<12e9:raise Hata('Diskte yer az. En az 12 GB boş yer aç.')
        if os.path.exists(f'{MACLAR}/{k}') or any(oku(p,{}).get('altbaslik')==alt for p in [f'{KOK}/veri/{q}/mac.json' for q in os.listdir(KOK+'/veri')]):raise Hata('Bu tarih ve saatteki maç zaten listede.')
        os.makedirs(f'{MACLAR}/{k}');json.dump(dict(baslik='',altbaslik=alt,kisi=kisi,linkler=L),open(f'{MACLAR}/{k}/istek.json','w'),ensure_ascii=False)
    if L:yeni_basla(k)
    return dict(kimlik=k)
def yeni_basla(k):
    with YENI:
        d=f'{MACLAR}/{k}';i=oku(d+'/istek.json')
        if not i:raise Hata('Maç bulunamadı.')
        if any(q['calisiyor'] for q in isler()):raise Hata('Zaten işlenen bir maç var.')
        if not i.get('linkler') and not all(os.path.exists(f'{d}/kamera{n}.mp4') for n in(1,2)):raise Hata('Videoların kopyalanması yarıda kalmış. Sil ve yeniden ekle.')
        e=oku(d+'/durum.json',{});p=subprocess.Popen(['/usr/bin/caffeinate','-i',KOKU+'/venv/bin/python','analiz/yeni_mac.py',f'maclar/{k}'],cwd=KOKU,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=open(d+'/kayit.log','a'),start_new_session=True)
        json.dump(dict(pid=p.pid,adim='Başlıyor',yuzde=e.get('yuzde',0),bitti=False,hata=None,bas=time.time()),open(d+'/durum.json','w'));threading.Thread(target=p.wait,daemon=True).start()
def yeni_kirp(k,v):   # maçın videodaki başı ve sonu; None: videonun başı, sonu. İş yarıda durmuşsa baştan seçilebilir, o zaman eski aralıktan çıkanlar silinir
    S=[None if v.get(a) is None else float(v[a]) for a in('bas','son')]
    if any(x is not None and not 0<=x<36000 for x in S):raise Hata('Seçilen aralık anlaşılmadı.')
    if S[1] is not None and S[1]-(S[0] or 0)<300:raise Hata('Seçtiğin aralık 5 dakikadan kısa.')
    with YENI:
        d=f'{MACLAR}/{k}';i=oku(d+'/istek.json');q=oku(d+'/durum.json',{})
        if q.get('bitti') or surec(q.get('pid')):raise Hata('Bu maçın başı ve sonu artık değiştirilemez.')
        if not os.path.exists(d+'/tamam/hazirla'):raise Hata('Videolar henüz hazır değil.')
        if 'kirp' in i:
            for n in(1,2):
                if os.path.exists(f'{d}/tumu{n}.mp4'):os.replace(f'{d}/tumu{n}.mp4',f'{d}/kamera{n}.mp4')
            for a in os.listdir(d):
                if a not in('istek.json','durum.json','kayit.log','kamera1.mp4','kamera2.mp4','tamam'):(shutil.rmtree if os.path.isdir(f'{d}/{a}') and not os.path.islink(f'{d}/{a}') else os.remove)(f'{d}/{a}')
            for a in os.listdir(d+'/tamam'):
                if a!='indir':os.remove(f'{d}/tamam/{a}')
        i['kirp']=dict(bas=S[0],son=S[1]);json.dump(i,open(d+'/istek.json.gecici','w'),ensure_ascii=False);os.replace(d+'/istek.json.gecici',d+'/istek.json')
    yeni_basla(k)
def yeni_durdur(k):
    d=oku(f'{MACLAR}/{k}/durum.json',{})
    if surec(d.get('pid')):os.killpg(os.getpgid(d['pid']),signal.SIGTERM)
def yeni_sil(k):   # yalnızca bitmemiş maç silinir
    with YENI:
        d=oku(f'{MACLAR}/{k}/durum.json',{})
        if d.get('bitti') or surec(d.get('pid')):raise Hata('Bu maç silinemez.')
        for p in(f'{MACLAR}/{k}',f'{KOK}/veri/{k}'):
            if os.path.isdir(p) and not os.path.islink(p):shutil.rmtree(p)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a):pass
    def kisa(s,kod,veri=b'{}',tip='application/json; charset=utf-8'):
        s.send_response(kod);s.send_header('Content-Type',tip);s.send_header('Content-Length',str(len(veri)));s.send_header('Cache-Control','no-store');s.end_headers()
        if s.command!='HEAD':s.wfile.write(veri)
    def yerel(s):return ipaddress.ip_address(s.client_address[0]).is_loopback and s.headers.get('Host') in IZIN
    def sahip(s):   # bu bilgisayar ya da onunla eşleşmiş iPhone uygulaması
        if s.yerel():return True
        if not UYG or not ipaddress.ip_address(s.client_address[0]).is_private:return False
        m=re.search(r'(?:^|;\s*)uyg=([\w-]+)',s.headers.get('Cookie',''));return bool(m) and hmac.compare_digest(m[1],UYG)
    def yetkili(s):
        if s.sahip():return True
        if not ANAHTAR or not ipaddress.ip_address(s.client_address[0]).is_private:return False
        m=re.search(r'(?:^|;\s*)anahtar=([\w-]+)',s.headers.get('Cookie',''));return bool(m) and hmac.compare_digest(m[1],ANAHTAR)
    def kokeni_uygun(s):
        o=s.headers.get('Origin');return not o or o.split('//')[-1] in (IZIN if s.yerel() else {s.headers.get('Host')})
    def yol(s):
        u=urlsplit(s.path).path
        if u=='/':return os.path.join(KOK,'index.html')
        m=re.fullmatch(r'/video/([\w-]+)/([12])',u)
        if m:
            try:return os.path.normpath(os.path.join(KOK,'..',json.load(open(f'{KOK}/veri/{m[1]}/mac.json'))['video'][m[2]]))
            except OSError:return None
        m=re.fullmatch(r'/(uygulama\.js|uc\.js|telefon\.js|stil\.css|telefon\.css|veri/[\w-]+/(?:mac\.json|konum\.bin|gorunur\.bin|saglam\.bin|top\.bin|takip\.bin|kart_\d+_[1-5]\.jpg|foto_\d+\.jpg|duzeltme\.json))',u)
        return os.path.join(KOK,m[1]) if m else None
    def do_GET(s):
        u=urlsplit(s.path);k=parse_qs(u.query).get('k',[''])[0]
        if u.path=='/' and k and ANAHTAR and hmac.compare_digest(k.encode(),ANAHTAR.encode()):   # link bir kez açılınca anahtar çereze geçer, adres çubuğunda kalmaz
            s.send_response(302);s.send_header('Location','/');s.send_header('Set-Cookie',f'anahtar={ANAHTAR}; Max-Age=7776000; Path=/; HttpOnly; SameSite=Lax');s.send_header('Referrer-Policy','no-referrer');s.send_header('Content-Length','0');s.end_headers();return
        if EK and u.path=='/' and s.yetkili():return s.kisa(200,open(KOK+'/index.html',encoding='utf-8').read().replace('<!--ekle-->',EK.FORM).encode(),'text/html; charset=utf-8')
        if u.path=='/nabiz':return s.kisa(200,b'{"mac":1}') if s.sahip() else s.kisa(403)   # uygulama Mac'in açık olup olmadığını buradan anlar
        if u.path in('/esle','/esle.png'):
            ip=ev_ip() if EV and s.yerel() else None
            if not ip:return s.kisa(404)
            l=f'macanalizi://esle?a={ev_ad()}&i={ip}&p={PORT}&k={UYG}'
            return s.kisa(200,json.dumps(dict(link=l)).encode()) if u.path=='/esle' else s.kisa(200,subprocess.run([KOK+'/qr',l],capture_output=True).stdout,'image/png')
        if not s.yetkili():return s.kisa(403,'Bu sayfayı açmak için Mac’teki "Başka cihazda aç" penceresindeki linki kullan.'.encode(),'text/plain; charset=utf-8')
        if u.path in('/telefon','/telefon.png'):
            ip=ev_ip() if EV and s.yerel() else None
            if not ip:return s.kisa(404)
            l=f'http://{ip}:{PORT}/?k={ANAHTAR}'
            if u.path=='/telefon':return s.kisa(200,json.dumps(dict(link=l)).encode())
            return s.kisa(200,subprocess.run([KOK+'/qr',l],capture_output=True).stdout,'image/png')
        if u.path=='/isler':return s.kisa(200,json.dumps(isler(),ensure_ascii=False).encode()) if s.sahip() else s.kisa(404)
        if urlsplit(s.path).path=='/veri':
            L=[]
            for k in sorted(os.listdir(KOK+'/veri')):
                p=f'{KOK}/veri/{k}/mac.json'
                if os.path.exists(p) and not os.path.exists(f'{KOK}/veri/{k}/hazir_degil'):j=json.load(open(p));L.append(dict(kimlik=k,baslik=j['baslik'],altbaslik=j['altbaslik'],kare=j['kare']))
            return s.kisa(200,json.dumps(L,ensure_ascii=False).encode())
        m=re.fullmatch(r'/kesit/([0-9a-f]{32})(\.mp4)?',urlsplit(s.path).path);ad=None
        if m:
            q=ISLER.get(m[1])
            if not q or m[2] and not q['bitti']:return s.kisa(404)
            if not m[2]:return s.kisa(200,json.dumps(q).encode())
            p=f'{GECICI.name}/{m[1]}.mp4';ad=q['ad']
        elif m:=re.fullmatch(r'/yeni-video/([\w-]+)/([12])',urlsplit(s.path).path):   # işlenmemiş maçın videosu, baş ve son seçmek için
            p=next((q for a in('tumu','kamera') if os.path.exists(q:=f'{MACLAR}/{m[1]}/{a}{m[2]}.mp4')),None) if s.sahip() else None
        else:p=s.yol()
        if p and p.endswith('duzeltme.json') and not os.path.isfile(p):return s.kisa(200)   # henüz düzeltme yok
        if not p or not os.path.isfile(p):return s.kisa(404)
        n=os.path.getsize(p);a,b,kod=0,n-1,200;m=re.fullmatch(r'bytes=(\d*)-(\d*)',s.headers.get('Range',''))
        if m and (m[1] or m[2]):
            if m[1]:a=int(m[1]);b=min(int(m[2]),n-1) if m[2] else n-1
            else:a=max(0,n-int(m[2]))
            if a>b:s.send_response(416);s.send_header('Content-Range',f'bytes */{n}');s.send_header('Content-Length','0');s.end_headers();return
            kod=206
        s.send_response(kod);s.send_header('Content-Type',TIP.get(os.path.splitext(p)[1],'application/octet-stream'));s.send_header('Accept-Ranges','bytes');s.send_header('Content-Length',str(b-a+1))
        if kod==206:s.send_header('Content-Range',f'bytes {a}-{b}/{n}')
        if ad:s.send_header('Content-Disposition',f'attachment; filename="{ad}"')
        s.send_header('Cache-Control','no-cache');s.end_headers()
        if s.command=='HEAD':return
        with open(p,'rb') as f:
            f.seek(a);kal=b-a+1
            while kal>0:
                v=f.read(min(262144,kal))
                if not v:break
                try:s.wfile.write(v)
                except (BrokenPipeError,ConnectionResetError):s.close_connection=True;return
                kal-=len(v)
    do_HEAD=do_GET
    def yeni(s):   # yeni maç istekleri yalnızca bu bilgisayardan ve eşleşmiş uygulamadan
        n=int(s.headers.get('Content-Length') or 0);m=re.fullmatch(r'/yeni-mac(?:/([\w-]+)/(basla|durdur|sil|goruldu|kirp|video/([12])))?',s.path)
        if not s.sahip() or not s.kokeni_uygun() or not m:s.close_connection=True;return s.kisa(403)
        try:
            k,ne,kam=m.groups()
            if k and not os.path.exists(f'{MACLAR}/{k}/istek.json'):raise Hata('Maç bulunamadı.')
            if kam:
                if not 0<n<15e9 or os.path.exists(f'{MACLAR}/{k}/durum.json'):raise Hata('Video alınamadı.')
                if shutil.disk_usage(KOKU).free<n+8e9:raise Hata('Diskte yer yetmiyor.')
                p=f'{MACLAR}/{k}/kamera{kam}.mp4'
                with open(p+'.parca','wb') as f:
                    kal=n
                    while kal>0:
                        b=s.rfile.read(min(1<<20,kal))
                        if not b:raise Hata('Kopyalama yarıda kaldı.')
                        f.write(b);kal-=len(b)
                os.replace(p+'.parca',p);return s.kisa(200)
            if not n<5000:raise Hata('İstek anlaşılmadı.')
            v=json.loads(s.rfile.read(n) or b'{}')
            if not k:return s.kisa(200,json.dumps(yeni_ac(v)).encode())
            if ne=='goruldu':
                i=oku(f'{MACLAR}/{k}/istek.json');i['goruldu']=True;json.dump(i,open(f'{MACLAR}/{k}/istek.json','w'),ensure_ascii=False)
            elif ne=='kirp':yeni_kirp(k,v)
            else:dict(basla=yeni_basla,durdur=yeni_durdur,sil=yeni_sil)[ne](k)
            return s.kisa(200)
        except Hata as e:s.close_connection=True;return s.kisa(400,json.dumps(dict(hata=str(e)),ensure_ascii=False).encode())
        except (ValueError,KeyError,TypeError,AttributeError):s.close_connection=True;return s.kisa(400)
    def do_POST(s):
        if s.path.startswith('/yeni-mac'):return s.yeni()
        if s.path=='/kesit':
            n=int(s.headers.get('Content-Length') or 0)
            if not s.yetkili() or not s.kokeni_uygun() or not 0<n<2_000_000:s.close_connection=True;return s.kisa(403)
            try:
                v=json.loads(s.rfile.read(n))
                if not re.fullmatch(r'[\w-]+',v['mac']):raise ValueError
                if v.get('ozet'):return s.kisa(200,json.dumps(ozet_baslat(v['mac'],v['goller'],dict(v.get('isim') or {}),bool(v.get('tek')),v.get('skor'))).encode())
                if v.get('oyuncu') is not None:
                    no=int(v['oyuncu']);isim=str(v.get('isim') or f'{no} numara');return s.kisa(200,json.dumps(yakin_baslat(v['mac'],v['parcalar'],f"{sade(isim) or no}-{'ozet' if v.get('kisa') else 'butun-anlar'}.mp4",no,v.get('isaret'),isim)).encode())
                return s.kisa(200,json.dumps(kesit_baslat(v['mac'],v['bas'],v['son'],v['kamera'])).encode())
            except (ValueError,KeyError,TypeError,AttributeError,OSError):return s.kisa(400)
        m=re.fullmatch(r'/veri/([\w-]+)/duzeltme\.json',s.path);n=int(s.headers.get('Content-Length') or 0)
        if not s.yetkili() or not s.kokeni_uygun() or not m or not os.path.isdir(f'{KOK}/veri/{m[1]}') or not 0<n<2_000_000:s.close_connection=True;return s.kisa(403)
        try:v=json.loads(s.rfile.read(n))
        except ValueError:return s.kisa(400)
        d=f'{KOK}/veri/{m[1]}';fd,t=tempfile.mkstemp(dir=d)
        with os.fdopen(fd,'w') as f:json.dump(v,f,ensure_ascii=False,indent=1)
        os.replace(t,d+'/duzeltme.json');s.kisa(200)
class S(http.server.ThreadingHTTPServer):
    daemon_threads=True
    def handle_error(s,*a):
        if not isinstance(sys.exc_info()[1],(ConnectionResetError,BrokenPipeError)):super().handle_error(*a)   # sekme kapanınca kopan bağlantı hata değil
print(f'Maç arayüzü: http://localhost:{PORT}',flush=True);S(('0.0.0.0' if EV else '127.0.0.1',PORT),H).serve_forever()
