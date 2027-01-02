// Builds the battle question banks the site serves and the battle server reads: battle-bank.json (Year 1) and battle-bank-y2.json.
// Row: [id, module, subject, question, options, answer, explanation, clinical 0/1, difficulty E/M/H or '']
// Year 1 difficulty comes from the hand-labelled mock items. Year 2 has no labels, so they are set by rule (see label()).
const fs=require('fs'),vm=require('vm'),path=require('path');
const root=path.join(__dirname,'..','data');
function load(...files){const c={};vm.createContext(c);files.forEach(f=>vm.runInContext(fs.readFileSync(path.join(root,f),'utf8').replace(/^const /gm,'var '),c));return c}
// A clinical vignette describes a patient; difficulty follows what the question asks for, not how students have done on it.
const CLIN=/\b(\d+|[a-z]+)[- ](year|month|week|day)s?[- ]old\b|\b(patient|presents?|presented|complain(s|ed|ing)|brought to|admitted|diagnosed|newborn|neonate|infant) |\b(an?|the) (\w+ ){0,2}(man|woman|boy|girl|child|baby|mother)\b/i;
function label(q,opts,clin){
  const neg=/\b(except|not|least|incorrect|false)\b/i.test(q),two=/\b(most likely|mechanism|due to|because|explains?|result(s|ing)? (in|from)|lesion|damage|injur|deficien|calculate|compensat)/i.test(q);
  const n=(clin?1:0)+(neg?1:0)+(two?1:0)+(q.length>170?1:0)+(opts.join('').length>220?1:0);
  return n>=2?'H':n>=1?'M':'E'}
const Y1=()=>{const c=load('mcqs.js','mock.js'),diff={};for(const it of c.MOCK.items)diff[it[0]]=it[3];
  // battles use the five prof modules
  return c.MCQ_DATA.filter(r=>['F','L','H','C','R'].includes(r[0])).map(([mod,subj,,q,opts,ans,exp,flags,,id])=>[id,mod,subj,q,opts,ans,exp,(flags&2)?1:0,diff[id]||''])};
const Y2=()=>load('y2/mcqs.js').MCQ_DATA.filter(r=>['G','N','P','S','E','U'].includes(r[0])).map(([mod,subj,,q,opts,ans,exp,,,id])=>{const clin=CLIN.test(q)?1:0;
  return [id,mod,subj,q,opts,ans,exp,clin,label(q,opts,clin)]});
const dir=process.argv[2]||__dirname;
for(const[name,rows]of[['battle-bank.json',Y1()],['battle-bank-y2.json',Y2()]]){
  const bad=rows.filter(r=>!Number.isInteger(r[0])||r[4].length<2||!(r[5]>=0&&r[5]<r[4].length)||!r[6]);if(bad.length)throw new Error(name+': '+bad.length+' broken rows, first '+bad[0][0]);
  fs.writeFileSync(path.join(dir,name),JSON.stringify(rows));
  const c={};rows.forEach(r=>{const k=r[1]+(r[8]||'-')+(r[7]?'c':'');c[k]=(c[k]||0)+1});console.log(name,rows.length,'questions',(fs.statSync(path.join(dir,name)).size/1e6).toFixed(2)+'MB',JSON.stringify(c))}
