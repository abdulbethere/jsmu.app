R=lambda *n:['ZA:'+x+'.r' for x in n]
O=lambda *n:['O3M:'+x+'.r' for x in n]
MESH={
# bones
'scap':('bone2',R('Scapula')),'clav':('bone2',R('Clavicle')),'hum':('bone',R('Humerus')),'rad':('bone',R('Radius')),'uln':('bone',R('Ulna')),
'scaph':('bone',R('Scaphoid bone')),'lun':('bone',R('Lunate bone')),'triq':('bone',R('Triquetrum bone')),'pis':('bone',R('Pisiform bone')),
'trpm':('bone',R('Trapezium bone')),'trpd':('bone',R('Trapezoid bone')),'capi':('bone',R('Capitate bone')),'ham':('bone',R('Hamate bone')),
'mc1':('bone',R('First metacarpal bone')),'mc':('bone',R('Second metacarpal bone','Third metacarpal bone','Fourth metacarpal bone','Fifth metacarpal bone')),
'ph':('bone',R('Proximal phalanx of first finger of hand','Distal phalanx of first finger of hand',*[f'{a} phalanx of {b} finger of hand' for a in ('Proximal','Middle','Distal') for b in ('second','third','fourth','fifth')])),
# shoulder
'supra':('mus',R('Supraspinatus muscle')),'infra':('mus',R('Infraspinatus muscle')),'tmin':('mus',R('Teres minor muscle')),'tmaj':('mus',R('Teres major muscle')),
'subsc':('mus',R('Subscapularis muscle')),'delt':('mus',R('Acromial part of deltoid muscle','Clavicular part of deltoid muscle','Scapular spinal part of deltoid muscle')),
'lat':('mus',R('Latissimus dorsi muscle')),
# pectoral
'pmaj':('mus',R('Clavicular head of pectoralis major muscle','Sternocostal head of pectoralis major muscle','(Abdominal part of pectoralis major muscle)')),
'pmin':('mus',R('Pectoralis minor muscle')),'subcl':('mus',R('Subclavius muscle')),'sa':('mus',R('Serratus anterior muscle')),'cb':('mus',R('Coracobrachialis muscle')),
# arm
'lhb':('mus',['ZA:Long head of biceps brachii.r:Biarticular']),'lht':('tend',['ZA:Long head of biceps brachii.r:Tendon']),
'shb':('mus',['ZA:Short head of biceps brachii.r:Biarticular']),'sht':('tend',['ZA:Short head of biceps brachii.r:Tendon']),
'ct':('tend',O('Common tendon of biceps brachii')),'apo':('tend',O('Bicipital aponeurosis')),'brl':('mus',R('Brachialis muscle')),
'tlong':('mus',R('Long head of triceps brachii')),'tlat':('mus',R('Lateral head of triceps brachii')),'tmed':('mus',R('Medial head of triceps brachii')),
'tct':('tend',O('Common tendon of triceps brachii')),'anc':('mus',R('Anconeus muscle')),
# forearm front
'brr':('mus',R('Brachioradialis muscle')),'pt':('mus',R('Superficial head of pronator teres','Deep head of pronator teres')),'fcr':('mus',R('Flexor carpi radialis')),
'pl':('mus',R('Palmaris longus muscle')),'fcu':('mus',R('Humeral head of flexor carpi ulnaris','Ulnar head of flexor carpi ulnaris')),
'fds':('mus',R('Humero-ulnar head of flexor digitorum superficialis','Radial head of flexor digitorum superficialis')),'fdp':('mus',R('Flexor digitorum profundus')),
'fpl':('mus',R('Flexor pollicis longus')),'pq':('mus',R('Pronator quadratus')),
# forearm back
'ecrl':('mus',R('Extensor carpi radialis longus')),'ecrb':('mus',R('Extensor carpi radialis brevis')),'edc':('mus',R('Extensor digitorum')),'edm':('mus',R('Extensor digiti minimi')),
'ecu':('mus',R('Humeral head of extensor carpi ulnaris','Ulnar head of extensor carpi ulnaris')),'sup':('mus',R('Supinator')),'apl':('mus',R('Abductor pollicis longus')),
'epb':('mus',R('Extensor pollicis brevis')),'epl':('mus',R('Extensor pollicis longus')),'ei':('mus',R('Extensor indicis')),'extret':('tend',O('Extensor retinaculum of wri')),
# hand
'flexret':('tend',R('Flexor retinaculum of wrist')),'palmapo':('tend',O('Aponeurosis palmaris')),'apb':('mus',R('Abductor pollicis brevis')),
'fpb':('mus',R('Superficial head of flexor pollicis brevis','Deep head of flexor pollicis brevis')),'op':('mus',R('Opponens pollicis muscle')),
'addp':('mus',R('Oblique head of adductor pollicis','Transverse head of adductor pollicis')),'adm':('mus',R('Abductor digiti minimi of hand')),'odm':('mus',R('Opponens digiti minimi muscle of hand')),
'lumb':('mus',R('Lumbrical muscles of hand')),'pint':('mus',O('1st palmar interosseus of hand','2nd palmar interosseus of hand','3rd palmar interosseus of hand')),
'dint':('mus',O('1st dorsal interosseus of hand','2nd dorsal interosseus of hand','3rd dorsal interosseus of hand','4th dorsal interosseus of hand')),
# nerves
'roots':('nerve',R('Roots of brachial plexus','Superior trunk of brachial plexus','Middle trunk of brachial plexus','Inferior trunk of brachial plexus')),
'lcord':('nerve',O('Lateral cord of brachial plexus')),'mcord':('nerve',O('Medial cord of brachial plexus')),'pcord':('nerve',R('Posterior cord of brachial plexus')),
'mcn':('nerve',R('Musculocutaneous nerve')),'axn':('nerve',R('Axillary nerve','Muscular branches of axillary nerve')),
'radn':('nerve',R('Radial nerve','Muscular branches of radial nerve','Superficial branch of radial nerve')),'pin':('nerve',R('Deep branch of radial nerve','Posterior interosseous nerve of forearm')),
'medn':('nerve',R('Median nerve','Muscular branches of median nerve','Anterior interosseous nerve of forearm')),'recm':('nerve',O('Median nerve Recurrent ')),
'ulnn':('nerve',R('Ulnar nerve','Muscular branches of ulnar nerve','Superficial branch of ulnar nerve')),'dulnn':('nerve',R('Deep branch of ulnar nerve')),
'ltn':('nerve',R('Long thoracic nerve')),'sscn':('nerve',R('Suprascapular nerve')),'tdn':('nerve',R('Thoracodorsal nerve')),
# vessels
'axa':('art',R('Axillary artery')),'bra':('art',R('Brachial artery')),'dba':('art',R('Deep brachial artery')),'pcha':('art',R('Posterior circumflex humeral artery')),
'rada':('art',R('Radial artery')),'ulna':('art',R('Ulnar artery')),'spa':('art',R('Superficial palmar arch')),'dpa':('art',R('Deep palmar arch')),
'ceph':('vein',R('Cephalic vein')),'basil':('vein',R('Basilic vein')),
}

HB=['scaph','lun','triq','pis','trpm','trpd','capi','ham','mc1','mc','ph']

# ---- upper limb joints ----
MESH.update({
'manub':('bone2',['ZA:Manubrium of sternum']),'rib1':('bone2',R('First rib')),
'ghcap':('cap',R('Articular capsule of glenohumeral joint')),'labrum':('lig',R('Glenoid labrum')),'chl':('lig',R('Coracohumeral ligament')),
'ghl':('lig',R('Superior glenohumeral ligament','Middle glenohumeral ligament','Inferior glenohumeral ligament')),'thl':('lig',R('Transverse humeral ligament')),
'cal':('lig',R('Coraco-acromial ligament')),'conoid':('lig',R('Conoid ligament')),'trapz':('lig',R('Trapezoid ligament')),
'accap':('cap',R('Articular capsule of acromioclavicular joint')),'sccap':('cap',R('Articular capsule of sternoclavicular joint')),'ccl':('lig',R('Costoclavicular ligament')),
'sabur':('cap',R('Subacromial bursa','Subdeltoid bursa')),
'elcap':('cap',R('Articular capsule of elbow joint')),'rcl':('lig',R('Radial collateral ligament')),'ucl':('lig',R('Ulnar collateral ligament')),
'annul':('lig',R('Annular ligament of radius')),'quadl':('lig',R('Quadrate ligament')),'iom':('lig',R('Interosseous membrane of forearm')),'oblc':('lig',O('Oblique cord or radio-ulnar syndesmosis')),
'wcap':('cap',R('Articular capsule of radiocarpal joint')),'wrcl':('lig',R('Radial collateral ligament of wrist joint')),'wucl':('lig',R('Ulnar collateral ligament of wrist joint')),
'tfcc':('lig',O('Triangular fibro cartilage di')),'prc':('lig',R('Palmar radiocarpal ligament')) if False else ('lig',O('Palmar radiocarpal ligament')),'drc':('lig',R('Dorsal radiocarpal ligament')),
'drul':('lig',R('Palmar radio-ulnar ligament','Dorsal radio-ulnar ligament')),'mcpcap':('cap',R('Articular capsules of metacarpophalangeal joints')),
})
# ---- lower limb ----
FT=['first','second','third','fourth','fifth']
MESH_LL={
'hipb':('bone2',R('Hip bone')),'sac':('bone2',['ZA:Sacrum']),'fem':('bone',R('Femur')),'pat':('bone',R('Patella')),'tib':('bone',R('Tibia')),'fib':('bone',R('Fibula')),
'tal':('bone',R('Talus')),'calc':('bone',R('Calcaneus')),'nav':('bone',R('Navicular bone')),'cub':('bone',R('Cuboid bone')),
'cun':('bone',R('Medial cuneiform bone','Intermediate cuneiform bone','Lateral cuneiform bone')),'mt1':('bone',R('First metatarsal bone')),
'mt':('bone',R('Second metatarsal bone','Third metatarsal bone','Fourth metatarsal bone','Fifth metatarsal bone')),
'phf':('bone',R(*[f'{a} phalanx of first finger of foot' for a in ('Proximal','Distal')],*[f'{a} phalanx of {b} finger of foot' for a in ('Proximal','Middle','Distal') for b in FT[1:]])),
# gluteal
'gmax':('mus',R('Gluteus maximus muscle')),'gmed':('mus',R('Gluteus medius muscle')),'gmin':('mus',R('Gluteus minimus muscle')),'pir':('mus',R('Piriformis muscle')),
'gem':('mus',R('Superior gemellus muscle','Inferior gemellus muscle')),'oint':('mus',R('Obturator internus')),'oext':('mus',R('Obturator externus')),'qfem':('mus',R('Quadratus femoris muscle')),
'tfl':('mus',R('Tensor fasciae latae')),'itt':('tend',R('Iliotibial tract')),
# front of thigh
'ilia':('mus',R('Iliacus muscle')),'psoas':('mus',R('Psoas major')),'sart':('mus',R('Sartorius muscle')),'rf':('mus',R('Rectus femoris muscle')),
'vl':('mus',R('Vastus lateralis muscle')),'vm':('mus',R('Vastus medialis muscle')),'vi':('mus',R('Vastus intermedius muscle')),'pect':('mus',R('Pectineus muscle')),
'ingl':('lig',R('Inguinal ligament')),
# medial thigh
'al':('mus',R('Adductor longus')),'ab':('mus',R('Adductor brevis')),'am':('mus',R('Adductor magnus')),'grac':('mus',R('Gracilis muscle')),
# back of thigh
'bfl':('mus',R('Long head of biceps femoris')),'bfs':('mus',R('Short head of biceps femoris')),'st':('mus',R('Semitendinosus muscle')),'sm':('mus',R('Semimembranosus muscle')),
# front and lateral leg
'ta':('mus',R('Tibialis anterior muscle')),'edl':('mus',R('Extensor digitorum longus')),'ehl':('mus',R('Extensor hallucis longus')),'ft3':('mus',R('Fibularis tertius muscle')),
'fl':('mus',R('Fibularis longus muscle')),'fb':('mus',R('Fibularis brevis muscle')),'edb':('mus',R('Extensor digitorum brevis','Extensor hallucis brevis')),
'ser':('tend',R('Superior extensor retinaculum of ankle')),'ier':('tend',R('Inferior extensor retinaculum of ankle')),'fibret':('tend',R('Superior fibular retinaculum','Inferior fibular retinaculum')),
# back of leg
'gmh':('mus',R('Medial head of gastrocnemius')),'glh':('mus',R('Lateral head of gastrocnemius')),'sol':('mus',R('Soleus muscle')),'plant':('mus',R('Plantaris muscle')),
'pop':('mus',R('Popliteus muscle')),'tp':('mus',R('Tibialis posterior muscle')),'fdl':('mus',R('Flexor digitorum longus')),'fhl':('mus',R('Flexor hallucis longus')),
'flret':('tend',R('Flexor retinaculum of ankle')),
# sole
'abh':('mus',R('Abductor hallucis')),'fdb':('mus',R('Flexor digitorum brevis')),'adq':('mus',R('Abductor digiti minimi of foot')),'qp':('mus',R('Quadratus plantae muscle')),
'lumf':('mus',R('Lumbrical muscles of foot')),'fhb':('mus',R('Medial head of flexor hallucis brevis','Lateral head of flexor hallucis brevis')),
'adh':('mus',R('Oblique head of adductor hallucis','Transverse head of adductor hallucis')),'papo':('tend',R('Plantar aponeurosis')),
# nerves
'femn':('nerve',R('Femoral nerve')),'obn':('nerve',R('Obturator nerve')),'scn':('nerve',R('Sciatic nerve')),'tibn':('nerve',R('Tibial nerve')),
'cfn':('nerve',R('Common fibular nerve')),'dfn':('nerve',R('Deep fibular nerve')),'sfn':('nerve',R('Superficial fibular nerve')),'saph':('nerve',R('Saphenous nerve')),
'sural':('nerve',R('Sural nerve')),'sgn':('nerve',R('Superior gluteal nerve')),'lfcn':('nerve',R('Lateral femoral cutaneous nerve')),'pfcn':('nerve',R('Posterior femoral cutaneous nerve')),
'mpn':('nerve',R('Medial plantar nerve')),'lpn':('nerve',R('Lateral plantar nerve')),
# vessels
'fema':('art',R('Femoral artery')),'dfa':('art',R('Deep femoral artery')),'cfa':('art',R('Medial circumflex femoral artery','Lateral circumflex femoral artery')),'obta':('art',R('Obturator artery')),
'sga':('art',R('Superior gluteal artery')),'iga':('art',R('Inferior gluteal artery')),'popa':('art',R('Popliteal artery')),'ata':('art',R('Anterior tibial artery')),
'pta':('art',R('Posterior tibial artery')),'fiba':('art',R('Fibular artery')),'dpa_f':('art',R('Dorsalis pedis artery')),'parch':('art',R('Plantar arch')),
'femv':('vein',R('Femoral vein')),'gsv':('vein',R('Great saphenous vein')),'ssv':('vein',R('Small saphenous vein')),
# joints
'hcap':('cap',R('Articular capsule of hip joint')),'alab':('lig',R('Acetabular labrum')),'lhf':('lig',R('Ligament of head of femur')),'tal_l':('lig',R('Transverse acetabular ligament')),
'iflig':('lig',R('Descending part of iliofemoral ligament','Transverse part of iliofemoral ligament')),'pflig':('lig',R('Pubofemoral ligament')),'islig':('lig',R('Ischiofemoral ligament')),
'stl':('lig',R('Sacrotuberous ligament')),'ssl':('lig',R('Sacrospinous ligament')),
'kcap':('cap',R('Articular capsule of knee joint')),'acl':('lig',R('Anterior cruciate ligament')),'pcl':('lig',R('Posterior cruciate ligament')),
'mmen':('lig',R('Medial meniscus')),'lmen':('lig',R('Lateral meniscus')),'tcl':('lig',R('Superficial part of tibial collateral ligament','Deep part of tibial collateral ligament')),
'fcl':('lig',R('Fibular collateral ligament')),'patl':('lig',['ZA:Patellar ligament.or','ZA:Patellar ligament.er']),'oppl':('lig',R('Oblique popliteal ligament')),'tlk':('lig',R('Transverse ligament of knee')),
'supb':('cap',R('Suprapatellar bursa')),
'atfl':('lig',R('Anterior talofibular ligament')),'ptfl':('lig',R('Posterior talofibular ligament')),'cfl':('lig',R('Calcaneofibular ligament')),
'delt_l':('lig',R('Tibionavicular ligament','Tibiocalcaneal ligament','Posterior tibiotalar ligament')),'tfl_l':('lig',R('Anterior tibiofibular ligament','Posterior tibiofibular ligament')),
'ioml':('lig',R('Interosseous membrane of leg')),'lpl':('lig',R('Long plantar ligament')),'spring':('lig',R('Plantar calcaneonavicular ligament')),'spl':('lig',R('Plantar calcaneocuboid ligament')),
'ticl':('lig',R('Talocalcaneal interosseous ligament')),
}
