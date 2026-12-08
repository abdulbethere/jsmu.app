(function(){const LS=k=>JSON.parse(localStorage.getItem(k)||'null'),SV=(k,v)=>localStorage.setItem(k,JSON.stringify(v));
function chk(v,inArr){if(v===undefined)throw Object.assign(new Error('undefined value'),{code:'invalid-argument'});if(Array.isArray(v)){if(inArr)throw Object.assign(new Error('Nested arrays are not supported'),{code:'invalid-argument'});v.forEach(x=>chk(x,true))}else if(v&&typeof v==='object')Object.values(v).forEach(x=>chk(x,false))}
const db=()=>LS('FSDB')||{};const snap=(p,d)=>({id:p.split('/').pop(),exists:d!==undefined&&d!==null,data:()=>d==null?undefined:JSON.parse(JSON.stringify(d)),metadata:{fromCache:false}});
window.__fsw=0;window.__fsr=0;
const doc=p=>{if(p.split('/').length%2)throw new Error('bad doc path '+p);return{get:async()=>{const F=window.__failGet;if(F&&F.re&&new RegExp(F.re).test(p)&&F.n!==0){if(F.n>0)F.n--;await new Promise(r=>setTimeout(r,F.ms||50));throw Object.assign(new Error('offline'),{code:'unavailable'})}__fsr++;return snap(p,db()[p])},set:async v=>{const W=window.__failSet;if(W&&W.re&&new RegExp(W.re).test(p)&&W.n!==0){if(W.n>0)W.n--;await new Promise(r=>setTimeout(r,W.ms||50));throw Object.assign(new Error(W.msg||'Quota exceeded.'),{code:W.code||'resource-exhausted'})}chk(v,false);__fsw++;window.__fsLog=(window.__fsLog||[]);window.__fsLog.push(p);const d=db();d[p]=JSON.parse(JSON.stringify(v));SV('FSDB',d)},delete:async()=>{const d=db();delete d[p];SV('FSDB',d)},onSnapshot:(f)=>{setTimeout(()=>f(snap(p,db()[p])),10);return()=>{}}}};
const q=(c,o,l)=>({orderBy:(k,dir)=>q(c,[k,dir],l),limit:n=>q(c,o,n),where:()=>q(c,o,l),get:async()=>{let ds=Object.keys(db()).filter(k=>k.startsWith(c+'/')&&k.split('/').length===c.split('/').length+1).map(k=>snap(k,db()[k]));if(o)ds.sort((a,b)=>(b.data()[o[0]]||0)-(a.data()[o[0]]||0));if(l)ds=ds.slice(0,l);__fsr+=ds.length;return{docs:ds,metadata:{fromCache:false}}},onSnapshot(f){this.get().then(f);return()=>{}}});
let user=LS('MOCKAUTH'),subs=[];
const auth={get currentUser(){if(user)user.getIdToken=async()=>'dev.'+user.uid;return user},onAuthStateChanged(cb){setTimeout(()=>cb(user),50);return()=>{}},
 async signInWithPopup(){if(window.__popupFail)throw Object.assign(new Error('x'),{code:window.__popupFail});user={uid:window.__uid||'g123',displayName:window.__uname||'Ayesha Khan',email:window.__email||'ayesha@gmail.com',emailVerified:true,photoURL:''};SV('MOCKAUTH',user);return{user}},
 async signInWithRedirect(){window.__redirected=1},async signOut(){user=null;localStorage.removeItem('MOCKAUTH')}};
function GoogleAuthProvider(){this.setCustomParameters=()=>{}}
const authF=()=>auth;authF.GoogleAuthProvider=GoogleAuthProvider;
window.firebase={initializeApp:c=>{window.__cfg=c},auth:authF,firestore:()=>({settings(){},doc,collection:c=>q(c)})};
})();
