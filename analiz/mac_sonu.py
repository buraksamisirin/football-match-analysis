"""Maçın bittiği saniyeyi bulur: sahada yeterince oyuncunun son kez görüldüğü an, kullanıcı kırpma ekranında seçtiyse onun seçtiği -> bilgi.json son"""
import sys,pickle,numpy as np
sys.path.insert(0,'analiz');from ortam import MK,KISI,BILGI,yaz
Z=pickle.load(open(f'{MK}/oyuncu2.pkl','rb'));N=Z['N'];c=np.zeros(N)
for r in Z['R']:c[r['a']:r['a']+len(r['x'])]+=r['gorunur']&(r['x'][:,0]>0)&(r['x'][:,0]<Z['LEN'])
y=np.convolve(c,np.ones(450)/450,'same');i=np.where(y>=.8*2*KISI)[0];son=int(min((i[-1] if len(i) else N)/15+2,N/15+2)-1)
if BILGI.get('elleSon'):son=int(min(BILGI['elleSon'],N/15+1))   # kullanıcı bitişi kendisi seçtiyse onunki geçerli
print('maç sonu',son,'kayıt',N/15);yaz(son=son)
