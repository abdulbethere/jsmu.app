"""Map the cadaver photo manifest (Wikimedia Commons, Anatomist90, CC BY-SA) to atlas plates.
Writes tools/atlas/photos.json: {plateId:[{s,f,c,a,u,l,lu}]}. Images are loaded from upload.wikimedia.org
(s = 500px thumbnail, f = original). Captions use only the Wikipedia article the photo illustrates, never invented labels.
Usage: python3 tools/atlas/build_photos.py [manifest.json]"""
import json,sys,os,urllib.parse
HERE=os.path.dirname(os.path.abspath(__file__))
MAN=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'photo_manifest.json')
ART={ # Wikipedia article the photo illustrates -> plates
 'Deltoid muscle':['shoulder'],'Infraspinatus muscle':['shoulder'],'Axillary nerve':['shoulder','nerves'],
 'Pectoralis major':['pectoral'],'Pectoralis minor':['pectoral'],'Axilla':['pectoral'],'Brachial plexus':['pectoral','nerves'],
 'Coracobrachialis muscle':['biceps'],'Brachialis muscle':['biceps'],'Brachial artery':['biceps'],'Musculocutaneous nerve':['biceps','nerves'],
 'Triceps':['backarm'],'Radial nerve':['backarm','nerves'],
 'Flexor digitorum superficialis muscle':['forearm-front'],'Flexor digitorum profundus muscle':['forearm-front'],'Radial artery':['forearm-front'],'Median nerve':['forearm-front','nerves'],
 'Extensor digitorum muscle':['forearm-back'],'Supinator muscle':['forearm-back'],'Brachioradialis':['forearm-back'],
 'Thenar eminence':['hand'],'Hypothenar eminence':['hand'],'Carpal tunnel':['hand'],'Palmar aponeurosis':['hand'],'Ulnar nerve':['nerves'],
 'Clavicle':['clavicle'],'Scapula':['scapula'],'Humerus':['humerus'],'Radius (bone)':['radius-ulna'],
 'Shoulder joint':['j-shoulder'],'Wrist':['j-wrist'],
 'Gluteus medius':['gluteal'],'Sciatic nerve':['gluteal','ll-nerves'],
 'Femoral artery':['thigh-front'],'Great saphenous vein':['thigh-front'],'Vastus medialis':['thigh-front'],'Vastus lateralis muscle':['thigh-front'],'Inguinal ligament':['thigh-front'],'Iliopsoas':['thigh-front'],'Tensor fasciae latae muscle':['thigh-front'],'Femoral nerve':['thigh-front','ll-nerves'],
 'Adductor longus muscle':['thigh-medial'],'Gracilis muscle':['thigh-medial'],'Adductor magnus muscle':['thigh-medial'],'Obturator nerve':['thigh-medial','ll-nerves'],
 'Biceps femoris muscle':['thigh-back'],'Semitendinosus muscle':['thigh-back'],'Semimembranosus muscle':['thigh-back'],'Popliteal fossa':['thigh-back','leg-back'],'Popliteal artery':['leg-back'],
 'Tibialis anterior muscle':['leg-front'],'Extensor digitorum longus muscle':['leg-front'],'Fibularis longus':['leg-front'],'Common fibular nerve':['leg-front','ll-nerves'],
 'Soleus muscle':['leg-back'],'Gastrocnemius muscle':['leg-back'],'Tibialis posterior muscle':['leg-back'],'Tibial nerve':['leg-back','ll-nerves'],
 'Hip bone':['hip-bone'],'Femur':['femur'],'Tibia':['tibia-fibula'],'Fibula':['tibia-fibula'],'Talus bone':['foot-bones'],
 'Hip':['j-hip'],'Knee':['j-knee'],'Anterior cruciate ligament':['j-knee'],'Posterior cruciate ligament':['j-knee'],'Ankle':['j-ankle'],'Deltoid ligament':['j-ankle'],
}
CAP=12
# Same photo uploaded twice under different names (checked by pixel comparison of the 500px thumbnails, Dec 2026).
DUP={'Slide5DDDD.JPG':'Slide3DDDD.JPG','Slide1JJJ.JPG':'Slide10JJJ.JPG','Slide12dj.JPG':'Slide18d.JPG','Slide2dj.JPG':'Slide6dj.JPG','Slide1dj.JPG':'Slide6dj.JPG',
 'Slide5B.JPG':'Slide9B.JPG','Slide9VVVVV.JPG':'Slide11VVVV.JPG','Slide7PPP.JPG':'Slide8PPP.JPG','Slide2hh.JPG':'Slide4hh.JPG','Slide2che.JPG':'Slide6888.JPG',
 'Slide11WWWW.JPG':'Slide10WWWW.JPG','Slide10CCCC.JPG':'Slide5CCCC.JPG','Infraspinatus muscle 1.JPG':'Deltoid muscle.JPG'}
def thumb(img,w=500):
  pre='https://upload.wikimedia.org/wikipedia/commons/';assert img.startswith(pre),img
  rest=img[len(pre):];a,b,name=rest.split('/',2)
  return f'{pre}thumb/{a}/{b}/{name}/{w}px-{name}'
out={};seen=set()
for x in json.load(open(MAN)):
  if x['f'] in DUP:continue
  assert x['lic'] in ('CC BY-SA 3.0','CC BY-SA 4.0','CC BY 4.0','CC BY 3.0','CC0','Public domain'),x['lic']
  for a in x['arts']:
    for pl in ART.get(a,[]):
      if (pl,x['f']) in seen:continue
      seen.add((pl,x['f']))
      L=out.setdefault(pl,[])
      if len(L)>=CAP:continue
      arts=[t.replace(' (bone)','') for t in x['arts']]
      d=x['desc'].strip().rstrip('.')
      generic=d.lower().replace('anatonical','anatomical').replace('dissectons','dissections') in ('anatomical dissection','anatomical dissections','dissection','anatomical preparation','anatomical preparations','lower limb anatomy')
      e={'s':thumb(x['img']),'f':x['img'],'c':' · '.join(dict.fromkeys(sorted(arts,key=lambda t:0 if pl in ART.get(t if t in ART else t+' (bone)',[]) else 1))),'a':x['author'],'u':x['page'],'l':x['lic'],'lu':x['licurl']}
      if not generic and d.lower() not in e['c'].lower():e['d']=d[:160]
      L.append(e)
json.dump(out,open(os.path.join(HERE,'photos.json'),'w'),indent=0,ensure_ascii=False)
print({k:len(v) for k,v in out.items()},sum(map(len,out.values())))
