"""birlestir.py çıktısını arayüz verisine çevirir: veri_yaz.py onek.pkl kimlik baslik altbaslik kam1.mp4 kam2.mp4 macin_bas_saniyesi"""
import sys,json,pickle,os,numpy as np,cv2
sys.path.insert(0,'analiz');from ortam import MK,KAL,KALECI,BILGI
assert MK!='tam','ilk maçın verisi elle düzeltildi, yeniden yazılmaz'
KARE={'1':[0,210,300,310],'2':[0,340,300,310]}
pk,kim,bas,alt,v1,v2,t0=sys.argv[1:8];Z=pickle.load(open(pk,'rb'));j=json.load(open(KAL));R=Z['R'];N=Z['N']
xy=np.full((len(R),N,2),-32768,np.int16);g=np.zeros((len(R),N),np.uint8)
for i,r in enumerate(R):
    a,b=r['a'],r['a']+len(r['x']);v=np.isfinite(r['x'][:,0]);xy[i,a:b]=np.where(v[:,None],np.clip(np.round(np.nan_to_num(r['x'][:,:2])*100),-3000,9000),-32768);g[i,a:b]=np.where(v,1+r['gorunur'].astype(np.uint8),0)
def kam(p):
    Rm,_=cv2.Rodrigues(np.array(p[3:6],float));return dict(f=float(np.exp(p[0])),k1=p[1],k2=p[2],R=Rm.tolist(),t=p[6:9])
d=f'arayuz/veri/{kim}';os.makedirs(d,exist_ok=True);xy.tofile(d+'/konum.bin');g.tofile(d+'/gorunur.bin')
ofs={str(k):v for k,v in Z['off'].items()};atl=None
if Z['vid'][1]=='tam':  # tam maç: iki dosyanın saatleri arasındaki fark, ortada bir kez atlıyor
    fa,fb,kir=np.loadtxt(f'{MK}/fark.txt');p0=BILGI.get('pts0',[0,0]);ofs={'1':float(t0)+fa+p0[0],'2':float(t0)+p0[1]};atl=dict(sn=kir-float(t0),fark=fb-fa)
if atl and atl['sn']>1e6:atl=None
json.dump(dict(baslik=bas,altbaslik=alt,kare=N,fps=Z['FPS'],t0=float(t0),saha=dict(L=Z['LEN'],W=Z['WID'],cd=Z['BD'],cw=Z['BW']),olcek=j['olcek'],supheli=Z.get('supheli'),foto=os.path.exists(d+'/foto_1.jpg'),kam={'1':kam(j['kam1']),'2':kam(j['kam2'])},ofset=ofs,atlama=atl,top=os.path.exists(d+'/top.bin'),saglam=os.path.exists(d+'/saglam.bin'),basla=min(1200,N//10),kaleKare=dict(KARE),takim=BILGI.get('takim'),uyari=BILGI.get('uyari'),gol=json.load(open(f'{MK}/gol.json')) if os.path.exists(f'{MK}/gol.json') else [],video={'1':v1,'2':v2},oyuncu=[dict(no=r['no'],takim=r['tk'],kaleci=bool(r.get('ozel')),eldiven=r['no'] in KALECI) for r in R]),open(d+'/mac.json','w'),ensure_ascii=False)
print(d,xy.nbytes+g.nbytes,'bayt')
