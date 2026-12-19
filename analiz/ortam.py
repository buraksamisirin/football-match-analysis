"""Üzerinde çalışılan maçın klasörü. MAC ortam değişkeni verilmezse ilk maç (tam/). Betikler ana klasörden çalıştırılır."""
import os,json
MK=os.environ.get('MAC','tam');KIM=os.path.basename(MK);VERI=f'arayuz/veri/{KIM}'
def video(c):return f'mac/kamera{c}.mp4' if MK=='tam' else f'{MK}/kamera{c}.mp4'
KAL=f'{MK}/kalibrasyon.json' if os.path.exists(f'{MK}/kalibrasyon.json') else 'analiz/kalibrasyon2.json'
try:BILGI=json.load(open(f'{MK}/bilgi.json'))
except OSError:BILGI={}
KISI=BILGI.get('kisi',7);SON=BILGI.get('son',3435);OZEL=BILGI.get('ozel',[1,0])   # takımdaki kişi, maçın bittiği sn, formasının rengi takımından ayrı olan kaleciler (sol, sağ)
KALECI=BILGI.get('kaleci',[1,11])                                                 # kalecilerin numarası; belli değilse None
def yaz(**q):
    b={**BILGI,**q};BILGI.update(q);t=f'{MK}/bilgi.json.gecici';json.dump(b,open(t,'w'));os.replace(t,f'{MK}/bilgi.json')
