// Builds src/bank.js from the site's question bank + hand-labelled mock difficulties
const fs=require('fs'),vm=require('vm');
const ctx={};vm.createContext(ctx);
vm.runInContext(fs.readFileSync(require('path').join(__dirname,'..','data','mcqs.js'),'utf8').replace(/^const /gm,'var '),ctx);
vm.runInContext(fs.readFileSync(require('path').join(__dirname,'..','data','mock.js'),'utf8').replace(/^const /gm,'var '),ctx);
const diff={};for(const it of ctx.MOCK.items)diff[it[0]]=it[3];
const strip=s=>String(s);
const out=[];
for(const r of ctx.MCQ_DATA){const[mod,subj,topic,q,opts,ans,exp,flags,batch,id]=r;
  if(!['F','L','H','C','R'].includes(mod))continue; // battles use the five prof modules
  out.push([id,mod,subj,q,opts,ans,exp,(flags&2)?1:0,diff[id]||'']);}
fs.writeFileSync(process.argv[2]||require('path').join(__dirname,'battle-bank.json'),JSON.stringify(out));
const c={};out.forEach(r=>{const k=r[1]+(r[8]||'-');c[k]=(c[k]||0)+1});
console.log(out.length,'questions',(fs.statSync(process.argv[2]||require('path').join(__dirname,'battle-bank.json')).size/1e6).toFixed(2)+'MB',JSON.stringify(c));
