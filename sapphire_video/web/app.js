'use strict';
const form=document.querySelector('#batch-form');
const title=document.querySelector('#status-title');
const note=document.querySelector('#status-note');
const result=document.querySelector('.result');
let token='';
fetch('/api/session').then(r=>r.json()).then(s=>{token=s.token;}).catch(()=>{note.textContent='Could not connect to the local server. Reload to retry.';});
document.querySelector('#mode').addEventListener('change',e=>{document.querySelector('#paid-fields').hidden=e.target.value!=='paid';});
function showError(message){result.classList.add('error');title.textContent='Batch needs attention';note.textContent=message;}
async function start(render){
 if(!form.reportValidity())return;
 const data=Object.fromEntries(new FormData(form));
 data.count=Number(data.count);data.max_cost_usd=Number(data.max_cost_usd);data.render=render;data.preview=document.querySelector('#resolution').value==='preview';
 document.querySelectorAll('button').forEach(b=>b.disabled=true);
 document.querySelector('#metrics').hidden=true;document.querySelector('#output').textContent='';result.classList.remove('error');title.textContent=render?'Rendering batch…':'Estimating batch…';note.textContent='The server is checking the inputs and claims.';
 try{
  const response=await fetch('/api/batches',{method:'POST',headers:{'Content-Type':'application/json','X-Sapphire-Token':token},body:JSON.stringify(data)});
  const body=await response.json();if(!response.ok)throw new Error(body.error||'Request failed.');
  for(;;){
   const status=await fetch('/api/batches/'+body.job).then(r=>r.json());
   if(status.status==='failed')throw new Error(status.error);
   if(status.status==='missing')throw new Error('Server restarted; inspect the output directory before retrying.');
   if(status.status==='complete'){
    const s=status.result;
    title.textContent=s.rates_missing?'Estimate unavailable':s.rejected?'Copy rejected':s.failed?'Some variants failed':s.dry_run?'Estimate ready':'Batch rendered';
    note.textContent=s.rates_missing?'Configure positive video and voice rates before estimating paid generation.':s.rejected?'Review compliance.json in each variant folder. No provider calls were made.':s.failed?'Review error.json in failed variant folders.':'Human review is required before publishing.';
    if(s.rejected||s.failed||s.rates_missing)result.classList.add('error');
    for(const k of ['rendered','rejected','failed'])document.querySelector('#'+k).textContent=s[k];
    document.querySelector('#cost').textContent=s.estimated_total_usd===null?'Unavailable':s.estimated_total_usd.toFixed(4);
    document.querySelector('#metrics').hidden=false;
    document.querySelector('#output').textContent='Files: '+status.output;break;
   }
   await new Promise(r=>setTimeout(r,1000));
  }
 }catch(e){showError(e.message||'Could not reach the local server.');}
 finally{document.querySelectorAll('button').forEach(b=>b.disabled=false);result.scrollIntoView({block:'nearest',behavior:'instant'});result.focus({preventScroll:true});}
}
form.addEventListener('submit',e=>{e.preventDefault();start(false);});
document.querySelector('#render').addEventListener('click',()=>start(true));
