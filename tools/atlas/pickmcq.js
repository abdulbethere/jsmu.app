const fs=require('fs');const src=fs.readFileSync('/tmp/deploy/data/mcqs.js','utf8');const D=new Function(src+';return MCQ_DATA')();
const A=D.filter(r=>r[1]==='Anatomy');
const R={
 shoulder:{t:['Scapula & shoulder joint','Upper limb nerve injuries','Upper limb'],k:/rotator|supraspin|infraspin|teres|subscap|quadrangular|dislocat|deltoid|axillary nerve|abduct|cuff|painful arc|shoulder/i,first:[1102,1096,1093]},
 pectoral:{t:['Pectoral region & breast','Axilla','Scapula & shoulder joint'],k:/pectoral|axill|serratus|clavipectoral|long thoracic|winging|cephalic|deltopectoral|latissimus|subclavius/i,first:[1098,101083,1112],x:/mammary bud|week|histolog|gland is classified|lobes separated|non-lactating|parenchyma|gynaecomastia|enlargement of breast/i},
 biceps:{t:['Arm & cubital fossa','Upper limb nerve injuries','Upper limb'],k:/biceps|musculocutaneous|cubital|brachial artery|brachialis|coracobrachialis|bicipital|supinat/i,first:[1128,1131,1134]},
 backarm:{t:['Arm & cubital fossa','Upper limb nerve injuries','Upper limb'],k:/triceps|radial nerve|spiral|radial groove|wrist drop|olecran|anconeus|profunda|medial epicondyle/i,first:[1135,102998,102594]},
 'forearm-front':{t:['Forearm','Upper limb','Upper limb nerve injuries'],k:/pronator|flexor carpi|palmaris|flexor digitorum|flexor pollicis|median nerve.*(forearm|pronator)|anterior interosseous|brachioradialis|radial artery|ulnar artery|radial pulse/i,first:[1154,1153,100724]},
 'forearm-back':{t:['Forearm','Upper limb','Upper limb nerve injuries'],k:/extensor|snuffbox|supinator|posterior interosseous|tennis|retinaculum|dorsal tubercle|third compartment|common extensor|abductor pollicis longus|de quervain/i,first:[1156,1161,101247]},
 hand:{t:['Hand','Upper limb nerve injuries','Upper limb'],k:/thenar|hypothenar|inteross|lumbrical|palmar|carpal tunnel|claw|ape|dupuytren|abduct the fingers|adductor pollicis|guyon|whitlow|pulp/i,first:[1162,1169,1183]},
 nerves:{t:['Brachial plexus','Upper limb nerve injuries'],k:/./,first:[1124,1120,1188]},
 clavicle:{t:['Clavicle & pectoral girdle joints','Upper limb','Scapula & shoulder joint'],k:/clavic|sternoclavicular|acromioclavicular|coracoclavicular/i,first:[]},
 scapula:{t:['Scapula & shoulder joint','Upper limb','Clavicle & pectoral girdle joints'],k:/scapul|glenoid|acromion|coracoid|infraglenoid|supraglenoid|inferior angle|spine of/i,first:[]},
 humerus:{t:['Upper limb','Scapula & shoulder joint','Arm & cubital fossa','Upper limb nerve injuries','Elbow & radioulnar joints'],k:/humer|surgical neck|epicondyle|tubercle|intertubercular|capitulum|trochlea|supracondylar/i,first:[]},
 'radius-ulna':{t:['Elbow & radioulnar joints','Upper limb','Forearm'],k:/radius|ulna|radial head|olecranon|coronoid|colles|smith|monteggia|galeazzi|radioulnar|annular|pronation|supination|styloid/i,first:[]},
 carpals:{t:['Hand','Upper limb'],k:/carpal|scaphoid|lunate|triquetr|pisiform|trapezi|capitate|hamate|metacarpal|snuffbox/i,first:[]},
 'j-shoulder':{t:['Scapula & shoulder joint','Clavicle & pectoral girdle joints','Upper limb'],k:/joint|capsule|labrum|ligament|dislocat|bursa|acromioclavicular|sternoclavicular|coracoclavicular|frozen|stabil/i,first:[]},
 'j-elbow':{t:['Elbow & radioulnar joints','Upper limb','Forearm','Joints'],k:/elbow|radioulnar|annular|pivot|carrying angle|olecranon|epicondyl|supinat|pronat|radial head|interosseous membrane|cubitus/i,x:/wrist drop|snuffbox|scaphoid|colles/i,first:[]},
 'j-wrist':{t:['Hand','Upper limb','Forearm'],k:/wrist joint|radiocarpal|carpometacarpal|metacarpophalangeal|interphalangeal|saddle|colles|scaphoid|lunate|at the wrist|first carpometacarpal|ellipsoid/i,x:/sternoclavicular|nerve injury|flexes and adducts|flexor and adductor|wrist drop/i,first:[]},
 gluteal:{t:['Hip bone, gluteal region & hip joint','Lower limb','Lower limb nerves & vessels'],k:/glute|piriformis|sciatic|obturator internus|gemell|quadratus femoris|trendelenburg|tensor fasciae|injection|buttock|sciatic foramen/i,first:[]},
 'thigh-front':{x:/small saphenous|lymph/i,t:['Thigh & femoral triangle','Lower limb','Lower limb nerves & vessels'],k:/femoral|quadriceps|rectus femoris|vastus|sartorius|iliopsoas|psoas|iliacus|pectineus|saphenous|inguinal|adductor canal|knee jerk|subsartorial/i,first:[]},
 'thigh-medial':{t:['Thigh & femoral triangle','Lower limb','Lower limb nerves & vessels','Hip bone, gluteal region & hip joint'],k:/adduct|gracilis|obturator|profunda|deep femoral|medial thigh|pes anserinus/i,first:[]},
 'thigh-back':{t:['Knee & popliteal fossa','Thigh & femoral triangle','Lower limb','Lower limb nerves & vessels'],k:/hamstring|biceps femoris|semitendinosus|semimembranosus|popliteal|sciatic|back of the thigh|posterior compartment of thigh/i,first:[]},
 'leg-front':{t:['Leg & ankle','Lower limb','Lower limb nerves & vessels','Foot & arches'],k:/tibialis anterior|extensor|fibular|peroneal|dorsiflex|evert|foot drop|dorsalis pedis|anterior tibial|anterior compartment|lateral compartment|retinacul/i,first:[]},
 'leg-back':{t:['Leg & ankle','Lower limb','Lower limb nerves & vessels','Knee & popliteal fossa'],k:/gastrocnemius|soleus|plantaris|popliteus|tibialis posterior|flexor digitorum longus|flexor hallucis longus|tendo|achilles|calcaneal tendon|calf|plantarflex|tibial nerve|posterior tibial|tarsal tunnel|medial malleolus|small saphenous|sural/i,first:[]},
 sole:{t:['Foot & arches','Lower limb','Lower limb nerves & vessels'],k:/sole|plantar|abductor hallucis|flexor digitorum brevis|quadratus plantae|lumbrical|adductor hallucis|flexor hallucis brevis|layer|inteross/i,first:[]},
 'll-nerves':{t:['Lower limb nerves & vessels','Lower limb','Leg & ankle','Thigh & femoral triangle'],k:/nerve|plexus|dermatome|jerk|foot drop|meralgia/i,first:[]},
 'hip-bone':{t:['Hip bone, gluteal region & hip joint','Lower limb'],k:/hip bone|ilium|iliac|ischi|pubi|acetabul|obturator foramen|sciatic notch|pelvi|innominate/i,x:/joint capsule|ligament of head|trendelenburg|pelvis (drop|sag)|gluteus medius gait|piriformis|injection/i,first:[]},
 femur:{t:['Thigh & femoral triangle','Hip bone, gluteal region & hip joint','Lower limb','Knee & popliteal fossa'],k:/femur|femoral (head|neck|shaft|condyle)|trochanter|linea aspera|adductor tubercle|neck of femur|epicondyle|angle of inclination|coxa/i,x:/cruciate|tibia on the femur|femur on the tibia|popliteal fossa|lateral rotation of the femur/i,first:[]},
 'tibia-fibula':{t:['Leg & ankle','Knee & popliteal fossa','Lower limb'],k:/tibia|fibula|patella|malleol|tibial tuberosity|soleal line|neck of fibula|pott/i,x:/bursa|meniscus|collateral ligament|tibial nerve|pulse|artery/i,first:[]},
 'foot-bones':{t:['Foot & arches','Leg & ankle','Lower limb'],k:/talus|calcane|navicular|cuboid|cuneiform|metatarsal|phalan|tarsal|sustentaculum|arch/i,first:[]},
 'j-hip':{t:['Hip bone, gluteal region & hip joint','Lower limb','Joints','Thigh & femoral triangle'],k:/hip joint|iliofemoral|pubofemoral|ischiofemoral|acetabul|labrum|ligament of (the )?head|ligamentum teres|dislocat|neck of femur|capsule|retinacular/i,first:[]},
 'j-knee':{t:['Knee & popliteal fossa','Lower limb'],k:/knee|cruciate|menisc|collateral|patell|bursa|locking|unlock|popliteus|drawer|unhappy/i,first:[]},
 'j-ankle':{t:['Leg & ankle','Foot & arches','Lower limb'],k:/ankle|talocrural|deltoid|talofibular|calcaneofibular|tibiofibular|subtalar|inversion|eversion|spring ligament|plantar ligament|arch|flat foot|sprain|pott/i,first:[]},
};
const bad=/image|figure|shown|diagram|labell|picture|photo|x-ray shows|arrow/i;
const by={};A.forEach(r=>by[r[9]]=r);
const out={},used={};
const pr=r=>((r[7]&1)||(r[7]&8)?0:(r[7]&2)?1:2);
for(const [id,c] of Object.entries(R)){
  let list=c.first.map(i=>by[i]).filter(Boolean);
  const cand=A.filter(r=>c.t.includes(r[2])&&c.k.test(r[3])&&!bad.test(r[3])&&!(c.x&&c.x.test(r[3]))&&!list.includes(r)).sort((a,b)=>pr(a)-pr(b)||a[9]-b[9]);
  // avoid near-duplicates: same answer text
  const seen=new Set(list.map(r=>r[4][r[5]]+'|'+r[3].slice(0,40)));
  for(const r of cand){if(list.length>=10)break;const s=r[4][r[5]]+'|'+r[3].slice(0,40);if(seen.has(s))continue;
    const ans=r[4][r[5]];if(list.some(x=>x[4][x[5]]===ans)&&list.filter(x=>x[4][x[5]]===ans).length>=2)continue;
    seen.add(s);list.push(r)}
  out[id]=list.map(r=>r[9]);
  for(const r of list)used[r[9]]={q:r[3],o:r[4],a:r[5],e:r[6],t:r[2]+((r[7]&1)||(r[7]&8)?' · Past paper':'')+((r[7]&2)?' · Clinical':'')};
  console.log('==',id,list.length);if(process.env.V)list.forEach(r=>console.log('  ',r[9],'|',r[3].replace(/<[^>]+>/g,'').slice(0,100),'=>',String(r[4][r[5]]).slice(0,40)));
}
fs.writeFileSync('/tmp/ul/mcq_sets.json',JSON.stringify(out));fs.writeFileSync('/tmp/ul/mcqs.json',JSON.stringify(used));
