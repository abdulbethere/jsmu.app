"""Subject and topic names for the Final Year bank, and which subjects each past-paper chapter may belong to.
Practice questions come with their own subject and chapter. Past-paper chapters are broader, so classify.py picks the
closest topic among the allowed ones (its choices are stored in topics.json)."""
import re
MOD={'Medicine':'M','Surgery':'S','Gynecology & Obstetrics':'G','Paediatrics':'C','Longitudinal Studies':'L'}
SUBJ={'Antinatal Obstetrics':'Antenatal Obstetrics','Genitourinary Disorders & Basic Gynecology':'Genitourinary Disorders & Basic Gynaecology','Gynecological Malignancies':'Gynaecological Malignancies','Labor and Intrapartum Care':'Labour & Intrapartum Care','Menstruation and Fertility':'Menstruation & Fertility','Obstetric Emergencies and Deliveries':'Obstetric Emergencies & Deliveries',
'Acid Base Disorders':'Acid-Base Disorders','Fluid and Electrolyte Disorders':'Fluid & Electrolyte Disorders','Hematology':'Haematology','Medical Psychiatry':'Psychiatry','Pediatrics MCQ Reference':'Paediatrics','Breast and Endocrine':'Breast & Endocrine Surgery','Elective Orthopedics':'Elective Orthopaedics','Head and Neck':'Head & Neck','Skin and Subcutaneous Tissue':'Skin, Burns & Plastic Surgery','Transplantation and Oncology':'Transplantation & Oncology','Vascular':'Vascular Surgery','Clinical Pharmacology':'Clinical Pharmacology',
'Communication Skills Practice':'Communication Skills','LEaP Practice':'Leadership, Ethics & Professionalism','Patient Safety & Infection Control Practice':'Patient Safety & Infection Control'}
BR=[('Labor','Labour'),('Tumor','Tumour'),('Gynecolog','Gynaecolog'),('gynecolog','gynaecolog'),('Amenorrhea','Amenorrhoea'),('Esophagus','Oesophagus'),('Hematolog','Haematolog'),('Anesthesia','Anaesthesia'),('Pediatric','Paediatric'),('Orthopedic','Orthopaedic'),('Hypoglycemia','Hypoglycaemia'),('Counseling','Counselling'),(' Of ',' of '),(' And ',' and '),(' The ',' the '),('hemorrhage','haemorrhage')]
SAME={'Dermatology':'General Dermatology','Medical Psychiatry':'General Psychiatry'}
def clean(t):
    if t in NAME: return NAME[t]
    t=re.sub(r'^Topic \d+: [LPEX]\d+ ','',t);t=re.sub(r'^P?\d+\. ','',t)
    for a,b in BR: t=t.replace(a,b)
    t=t.replace(' and ',' & ') if t.count(' and ')==1 and '&' not in t and ',' not in t else t
    return SAME.get(t,t)
# past-paper chapter (regex) -> allowed subjects (names as in the source); None = any subject of that discipline
R={
'Medicine':[
(r'^Psychiatry',['Medical Psychiatry']),(r'Neurology',['Neurology']),(r'^Dermatology',['Dermatology']),
(r'Genetics & (Molecular|Inherited)|^Genetics, Metab',['Clinical Genetics','Metabolic Medicine']),(r'Oncology & Genetics',['Medical Oncology','Clinical Genetics','Hematology']),
(r'Nutrition, Endocrine',['Nutritional Medicine','Endocrinology','Metabolic Medicine']),(r'Nutrition',['Nutritional Medicine','Medical Psychiatry','Metabolic Medicine']),
(r'Diabetes, Endocrine & Metabolic Bone',['Endocrinology','Rheumatology']),(r'Calcium & Bone',['Endocrinology','Rheumatology','Fluid and Electrolyte Disorders']),
(r'Endocrin|Thyroid|Adrenal|Diabetes|Pituitary',['Endocrinology','Metabolic Medicine']),
(r'Electrolytes, Acid-Base & Poisoning',['Fluid and Electrolyte Disorders','Acid Base Disorders','Poisoning']),(r'CKD, Fluid',['Nephrology','Fluid and Electrolyte Disorders','Acid Base Disorders']),
(r'Nephrology|Glomerular|Stones, Dialysis',['Nephrology']),
(r'Toxicology',['Poisoning','Clinical Pharmacology']),(r'Environmental & Emergency',['Environmental Medicine','Poisoning','Fluid and Electrolyte Disorders','Acid Base Disorders','Infectious Diseases']),
(r'Viral Hepatitis|Liver',['Hepatology']),(r'Colon, Biliary|Biliary Tract|Upper Gastrointestinal|Coeliac|Inflammatory Bowel|Oesophagus|Small Bowel|^Gastroenterology',['Gastroenterology','Hepatology']),
(r'Haematology & Oncology|Haematological Mal|Leukaemia|Myeloprolif',['Hematology','Medical Oncology']),(r'Anaemia|Bleeding',['Hematology']),
(r'Connective Tissue Disease, Vasc|Rheumatology & |^Inflammatory & Degen|^Autoimmune|^Myopathy',['Rheumatology']),
(r'Infectious Diseases & Immunology',['Infectious Diseases','Clinical Immunology']),(r'Infections, Drug',['Infectious Diseases','Clinical Pharmacology','Clinical Immunology']),
(r'Lung|Pleura|Airway|Respiratory',['Pulmonology']),(r'HIV & Tub',['Infectious Diseases','Pulmonology']),(r'Infecti|Fever',['Infectious Diseases','Neurology']),
(r'Cardi|Heart|Arrhyth|Pericard|Ischaem',['Cardiology']),(r'',None)],
'Surgery':[
(r'^Breast',['Breast and Endocrine']),(r'^Thyroid',['Breast and Endocrine']),(r'Head, Neck, Anat|^Neck, Anat',None),(r'Head, Neck & Endo',['Head and Neck','Breast and Endocrine']),
(r'Trauma, Shock|Trauma, Burns',['Trauma','Basic Principles of Surgery','Skin and Subcutaneous Tissue']),(r'Liver, Spleen, Perit',['Abdominal Surgery','Trauma']),(r'Renal Trauma|Urological Trauma',['Genitourinary Surgery','Trauma']),
(r'Head, Spine',['Head and Neck','Trauma','Elective Orthopedics']),(r'Fractures|Lower Limb',['Trauma','Elective Orthopedics']),(r'Trauma',['Trauma']),(r'^Burns',['Skin and Subcutaneous Tissue']),
(r'Metabolic Response',['Basic Principles of Surgery']),(r'^Fluids',['Perioperative Care']),(r'^Shock',['Basic Principles of Surgery','Perioperative Care']),
(r'Anaesth|Operative|operative',['Perioperative Care']),(r'Theatre',['Perioperative Care']),(r'Wound|Surgical Infection',['Basic Principles of Surgery','Skin and Subcutaneous Tissue']),
(r'Skin & Soft|Oncology & Skin',['Skin and Subcutaneous Tissue','Transplantation and Oncology']),(r'Tropical',['Basic Principles of Surgery']),
(r'Paediatric Surgery|Paediatric (Acute|Genital)|Neonatal',['Basic Principles of Surgery','Genitourinary Surgery','Abdominal Surgery']),
(r'Vascular',['Vascular']),(r'Hernia, Scrotum',['Abdominal Surgery','Genitourinary Surgery']),
(r'Urolog|Urinary|Prostate|Scrotum|Testis|Bladder|Urethra|Renal',['Genitourinary Surgery']),
(r'Imaging, Neuro|Minimally',None),
(r'Hernia|Spleen|Bowel|Colo|Anorectal|Gallbladder|Liver|Oesoph|Stomach|Appendix|Obstruction|Hepato|Pancrea|Abdominal|Investigations',['Abdominal Surgery']),(r'',None)],
'Gynecology & Obstetrics':[
(r'Hypertens|Eclampsia|Diabetes|Cardiac|Medical Dis|Anaemia',['Maternal Medicine']),(r'^(Infections in|Viral & Cong)',['Maternal Medicine']),
(r'Multiple|Twin|Antenatal|Fetal|Prenatal|Rhesus|Preterm',['Antinatal Obstetrics','Safe Motherhood','Introduction to Obstetrics']),
(r'Antepartum Haem|Haemorrhage in|Antepartum & Post|Early Pregnancy Loss',['Obstetric Emergencies and Deliveries','Antinatal Obstetrics','Postnatal Obstetrics','Menstruation and Fertility']),(r'Postpartum Haem',['Obstetric Emergencies and Deliveries','Postnatal Obstetrics']),
(r'Labour|Malpres|Induction',['Labor and Intrapartum Care','Obstetric Emergencies and Deliveries','Antinatal Obstetrics']),
(r'Puerper|Postnatal|Puerperal',['Postnatal Obstetrics']),(r'Public Health|Maternal Mort',['Safe Motherhood','Postnatal Obstetrics']),
(r'Physiology, Drugs',['Introduction to Obstetrics','Maternal Medicine','Labor and Intrapartum Care','Antinatal Obstetrics']),
(r'Genital Tract &',['Genitourinary Disorders & Basic Gynecology','Postnatal Obstetrics']),(r'Endometriosis',['Gynecological Malignancies','Menstruation and Fertility']),
(r'Fibroids',['Menstruation and Fertility','Gynecological Malignancies']),(r'Oncology|Ovarian (Tum|Les)|Cancer',['Gynecological Malignancies']),
(r'Infection|Urogyn|Perioperative',['Genitourinary Disorders & Basic Gynecology']),
(r'Amenorr|Subfert|Contrac|Miscarr|Ectopic|Troph|Polycyst|PCOS|Menopause',['Menstruation and Fertility']),(r'',None)]}
def allowed(disc,chap):
    for p,s in R.get(disc,[]):
        if re.search(p,chap): return s
    return None
# Paediatrics is one subject, so its past-paper chapters are limited to topics instead
PT=[(r'Cardiology',['Heart']),(r'Child Protection',['Psychiatry','Nutrition','Neonatology','Growth and Development','IMNCI']),(r'^Childhood Inf|^Common Child',['Infectious Diseases','Respiratory System','Central Nervous System','Skin','Heart','GIT and Liver']),
(r'Development & Behaviour',['Growth and Development','Psychiatry','Genetic Disorders']),(r'Emergencies & Pois',['Accidental Poisoning','Heart','IMNCI','Respiratory System','Skin','Central Nervous System']),(r'Emergencies & Trauma',['Respiratory System','Central Nervous System','IMNCI','Heart','Accidental Poisoning']),
(r'^Endocrin',['Endocrine Disorders','Metabolic Disorders','Growth and Development']),(r'^Gastro',['GIT and Liver','IMNCI','Nutrition']),(r'^Genetic',['Genetic Disorders','Metabolic Disorders','Blood','Growth and Development','GIT and Liver','Urinary System']),
(r'Growth, Development & Gen',['Growth and Development','Genetic Disorders','Psychiatry']),(r'Growth, Development & Pub',['Growth and Development','Immunization','Neonatology','Nutrition']),(r'Growth, Nut|^Nutrition',['Nutrition','Growth and Development','IMNCI']),(r'^Haemat|^Oncology',['Blood','Urinary System','Central Nervous System']),
(r'^Immuni[sz]ation & Vacc',['Immunization']),(r'^Immunisation & Pub',['Immunization','IMNCI','Nutrition','Infectious Diseases','Growth and Development']),(r'^Neonat|^Newborn',['Neonatology','Blood','GIT and Liver']),(r'^Nephrology &',['Urinary System','Blood','Central Nervous System']),(r'^Nephrology',['Urinary System']),
(r'^Neurology & Dev',['Central Nervous System','Growth and Development','Psychiatry','Musculoskeletal Disorders']),(r'^Neurology',['Central Nervous System','Musculoskeletal Disorders','Psychiatry']),(r'^Respiratory',['Respiratory System','IMNCI','Infectious Diseases']),(r'^Rheum',['Musculoskeletal Disorders','Skin','Blood','Urinary System']),
(r'TB, Mal|^Tubercul|^Infectious',['Infectious Diseases','Central Nervous System','Immunization'])]
def ptopics(chap):
    for p,s in PT:
        if re.search(p,chap): return s
    return None
# clearer names for topics that also hold other conditions
NAME={'Endometrial Tumors':'Endometriosis, Fibroids & Endometrial Tumours','Postpartum':'Postpartum Haemorrhage & Puerperium','Blood':'Blood & Oncology'}
# hand corrections: source row -> 'subject|chapter' as named in the source
OVERRIDE={3030:'Menstruation and Fertility|Heavy Menstrual Bleeding',3753:'Abdominal Surgery|The Liver',1921:'Menstruation and Fertility|Ectopic Pregnancy',1671:'Genitourinary Surgery|The Prostate and Seminal Vesicles',541:'Antinatal Obstetrics|Preterm Labor',2227:'Fluid and Electrolyte Disorders|Fluid and Electrolyte Disorders',3932:'Perioperative Care|Postoperative Care',3553:'Cardiology|Diseases Of Endocardium',3557:'Pulmonology|Pulmonary Infections'}
# the 2026 longitudinal exam: chapter -> practice module
LONG={"Self-Awareness, Self-Efficacy & the Four I's":'LEaP Practice','Conflict of Interest & Disclosure':'LEaP Practice','Research Integrity & Patient Privacy':'LEaP Practice','Ethical Use of Artificial Intelligence':'LEaP Practice','Conflict & Professional Disagreement':'Communication Skills Practice','Communication Skills & Handover':'Communication Skills Practice','Medical Errors, Disclosure & Just Culture':'Patient Safety & Infection Control Practice','Infection Control & Aseptic Technique':'Patient Safety & Infection Control Practice','Patient Identification & Autonomy':'Patient Safety & Infection Control Practice'}
# source subject -> module letter
SMOD={**{s:'M' for s in ['Acid Base Disorders','Cardiology','Clinical Genetics','Clinical Immunology','Clinical Pharmacology','Dermatology','Endocrinology','Environmental Medicine','Fluid and Electrolyte Disorders','Gastroenterology','Hematology','Hepatology','Infectious Diseases','Medical Oncology','Medical Psychiatry','Metabolic Medicine','Nephrology','Neurology','Nutritional Medicine','Poisoning','Pulmonology','Rheumatology']},
**{s:'S' for s in ['Abdominal Surgery','Basic Principles of Surgery','Breast and Endocrine','Elective Orthopedics','Genitourinary Surgery','Head and Neck','Perioperative Care','Skin and Subcutaneous Tissue','Cardiothoracic Surgery','Transplantation and Oncology','Trauma','Vascular']}}
SMOD.update({s:'G' for s in ['Antinatal Obstetrics','Genitourinary Disorders & Basic Gynecology','Gynecological Malignancies','Introduction to Obstetrics','Labor and Intrapartum Care','Maternal Medicine','Menstruation and Fertility','Obstetric Emergencies and Deliveries','Postnatal Obstetrics','Safe Motherhood']});SMOD['Pediatrics MCQ Reference']='C'
