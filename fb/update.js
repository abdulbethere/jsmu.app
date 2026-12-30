/* jsmu.app — safe updates.
   Checks /version.json every few minutes. When a new version is live, students see a small banner;
   tapping it saves everything to their account first, then reloads. Nothing reloads on its own. */
(function(){
  var cur=window.JSMU_BUILD,shown=false;
  async function check(){
    if(shown||document.hidden)return;
    try{var r=await fetch('/version.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;var v=await r.json();
      if(v&&v.build&&cur&&v.build!==cur)show()}catch(e){}
  }
  function show(){shown=true;var b=document.createElement('div');b.id='updbar';b.setAttribute('role','status');
    b.innerHTML='<span>A new version of jsmu.app is ready.</span><button type="button">Update</button>';
    b.querySelector('button').onclick=apply;document.body.appendChild(b)}
  async function apply(){var btn=document.querySelector('#updbar button');if(btn){btn.disabled=true;btn.textContent='Saving…'}
    // S, AN and fcT are top-level consts of the page, not window properties. A running quiz is paused, so it can be resumed.
    try{if(S.view==='quiz'&&S.quiz&&!S.quiz.done)pzPause(false)}catch(e){}
    try{saveAll()}catch(e){}
    try{if(typeof fcSave==='function')fcSave(true)}catch(e){}
    try{if(AN.dirty.size)anFlush()}catch(e){}
    var chains=[];try{chains=[saveChain,fcChain,mineChain,AN.chain]}catch(e){}
    await Promise.race([Promise.all(chains.map(function(p){return Promise.resolve(p).catch(function(){})})),new Promise(function(r){setTimeout(r,8000)})]);
    location.reload()}
  setInterval(check,5*60*1000);
  document.addEventListener('visibilitychange',function(){if(!document.hidden)check()});
  setTimeout(check,60*1000);
})();
