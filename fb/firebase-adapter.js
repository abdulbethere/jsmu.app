/* jsmu.app — Firebase adapter.
   Gives the app the same small interface it used on Claude (window.claude.use('db'|'user'|'downloads')),
   backed by Firebase Auth (Google only) and Cloud Firestore. */
(function(){
  var cfg=window.JSMU_FIREBASE_CONFIG;
  firebase.initializeApp(cfg);
  // App Check: only when a site key is set in config.js (see there). Must run before Auth/Firestore are used.
  try{if(window.JSMU_APPCHECK_SITE_KEY&&firebase.appCheck)firebase.appCheck().activate(new firebase.appCheck.ReCaptchaV3Provider(window.JSMU_APPCHECK_SITE_KEY),true)}catch(e){}
  var auth=firebase.auth(),fs=firebase.firestore();
  try{fs.settings({ignoreUndefinedProperties:true,experimentalAutoDetectLongPolling:true,merge:true})}catch(e){}
  var OWNERS=(window.JSMU_OWNER_EMAILS||[]).map(function(x){return String(x).toLowerCase()});

  // Firestore can't store an array directly inside another array, so inner arrays are wrapped as {_a:[...]}.
  function enc(v){
    if(Array.isArray(v))return v.map(function(x){return Array.isArray(x)?{_a:enc(x)}:enc(x)});
    if(v&&typeof v==='object'){var o={};for(var k in v){if(Object.prototype.hasOwnProperty.call(v,k)&&v[k]!==undefined&&k!=='')o[k]=enc(v[k])}return o}
    return v}
  function dec(v){
    if(Array.isArray(v))return v.map(dec);
    if(v&&typeof v==='object'){var ks=Object.keys(v);if(ks.length===1&&ks[0]==='_a'&&Array.isArray(v._a))return dec(v._a);var o={};ks.forEach(function(k){o[k]=dec(v[k])});return o}
    return v}
  function err(e){if(e&&e.code==='resource-exhausted')e.code='quota_exceeded';return e}
  function snapW(s){return{id:s.id,exists:s.exists,metadata:s.metadata,data:function(){var d=s.data();return d==null?d:dec(d)}}}
  var LB=/^(profiles(_y\d+)?|seasons\/\d+\/y\d+)\/[^/]+$/;
  function docW(p){var r=fs.doc(p);return{
    get:function(){return r.get().then(snapW).catch(function(e){throw err(e)})},
    set:function(v){var o=enc(JSON.parse(JSON.stringify(v)));
      // Leaderboard rows carry the server's save time; firestore.rules uses it to limit how fast XP can grow.
      if(LB.test(p)){var FV=firebase.firestore.FieldValue;o.ts=FV&&FV.serverTimestamp?FV.serverTimestamp():Date.now()}
      return r.set(o).catch(function(e){throw err(e)})},
    delete:function(){return r.delete().catch(function(e){throw err(e)})},
    onSnapshot:function(f,e){return r.onSnapshot(function(s){f(snapW(s))},e)}}}
  function qW(q){var qs=function(s){return{docs:s.docs.map(snapW),metadata:s.metadata}};return{
    orderBy:function(a,b){return qW(q.orderBy(a,b))},limit:function(n){return qW(q.limit(n))},where:function(a,b,c){return qW(q.where(a,b,c))},
    get:function(){return q.get().then(qs).catch(function(e){throw err(e)})},
    onSnapshot:function(f,e){return q.onSnapshot(function(s){f(qs(s))},e)}}}
  // How many documents of a collection have a field above a value. The database counts them itself: one read per 1,000 counted.
  // The compat SDK has no count(), so this asks the REST API as the signed-in student (same rules apply).
  async function count(path,field,above){
    if(fs.count)return fs.count(path,field,above);
    var u=auth.currentUser;if(!u)throw new Error('signed out');var i=path.lastIndexOf('/');
    var h={'Content-Type':'application/json',Authorization:'Bearer '+await u.getIdToken()};
    try{if(window.JSMU_APPCHECK_SITE_KEY&&firebase.appCheck)h['X-Firebase-AppCheck']=(await firebase.appCheck().getToken()).token}catch(e){}
    var r=await fetch('https://firestore.googleapis.com/v1/projects/'+cfg.projectId+'/databases/(default)/documents'+(i<0?'':'/'+path.slice(0,i))+':runAggregationQuery',{method:'POST',headers:h,
      body:JSON.stringify({structuredAggregationQuery:{structuredQuery:{from:[{collectionId:path.slice(i+1)}],where:{fieldFilter:{field:{fieldPath:field},op:'GREATER_THAN',value:{integerValue:String(Math.round(above))}}}},aggregations:[{alias:'n',count:{}}]}})});
    if(!r.ok)throw new Error('count '+r.status);
    var d=await r.json();return Number(d[0].result.aggregateFields.n.integerValue)}
  var db={doc:docW,collection:function(c){return qW(fs.collection(c))},count:count};

  var ready=new Promise(function(res){var done=false;var un=auth.onAuthStateChanged(function(u){if(done)return;done=true;un();res(u)});setTimeout(function(){if(!done){done=true;res(auth.currentUser)}},12000)});
  var user={
    id:async function(){return auth.currentUser?auth.currentUser.uid:null},
    me:async function(){var u=auth.currentUser;return u?{id:u.uid,name:u.displayName||'',email:u.email||'',photo:u.photoURL||''}:null},
    isOwner:async function(){var u=auth.currentUser;return !!(u&&u.emailVerified&&OWNERS.indexOf((u.email||'').toLowerCase())>=0)},
    token:async function(){var u=auth.currentUser;return u&&u.getIdToken?u.getIdToken():null},
    can:async function(){return true},
    profiles:async function(){return {}}};
  var downloads={save:async function(o){var b=new Blob([o.data],{type:'text/plain;charset=utf-8'}),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=o.filename||'download.txt';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},1500)}};
  window.claude={use:async function(n){var u=await ready;if(n==='db')return u?db:null;if(n==='user')return u?user:null;if(n==='downloads')return downloads;return null}};

  window.fbSignIn=async function(btn){
    var p=new firebase.auth.GoogleAuthProvider();p.setCustomParameters({prompt:'select_account'});
    if(btn){btn.classList.add('busy');btn.setAttribute('aria-busy','true')}
    try{await auth.signInWithPopup(p);location.reload()}
    catch(e){if(btn){btn.classList.remove('busy');btn.removeAttribute('aria-busy')}
      var c=e&&e.code||'';
      if(c==='auth/popup-blocked'||c==='auth/operation-not-supported-in-this-environment'){try{await auth.signInWithRedirect(p)}catch(e2){}return}
      if(c==='auth/popup-closed-by-user'||c==='auth/cancelled-popup-request')return;
      if(c==='auth/unauthorized-domain'){if(window.toast)toast('This web address is not yet allowed in Firebase sign-in settings');return}
      if(c==='auth/network-request-failed'){if(window.toast)toast('No internet connection. Please try again');return}
      if(window.toast)toast("Couldn't sign in. Please try again")}};
  window.fbSignOut=function(){return auth.signOut().then(function(){location.reload()})};
})();
