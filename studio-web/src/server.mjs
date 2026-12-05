import {audit,validateKit,validateFormat,preflightProject,estimate,promptTasks,PRESETS} from './engine.mjs';
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{'content-type':'application/json','cache-control':'no-store','x-content-type-options':'nosniff'}});
const err=(m,status=400)=>{const e=new Error(m);e.status=status;throw e;};
const id=()=>crypto.randomUUID();
const safeId=value=>{if(!/^[a-zA-Z0-9_-]{1,80}$/.test(value||''))err('Invalid identifier');return value;};
const cleanProject=p=>{if(!p||typeof p!=='object')err('Invalid project');const issues=validateKit(p.kit);if(issues.length)err(issues.join('; '));validateFormat(p.format);if(!PRESETS[p.preset])err('Invalid preset');if(!Array.isArray(p.variants)||p.variants.length>200)err('Invalid variants');if(new Set(p.variants.map(v=>v.id)).size!==p.variants.length)err('Duplicate variant ids');for(const v of p.variants){safeId(v.id);if(!v.lines||Object.values(v.lines).some(s=>typeof s!=='string'||s.length>500))err('Invalid script');if(!p.kit.avatars.some(a=>JSON.stringify(a)===JSON.stringify(v.avatar)))err('Actor outside brand kit');}return {id:p.id,name:String(p.name||p.kit.name).slice(0,100),kit:p.kit,format:p.format,preset:p.preset,variants:p.variants,rates:p.rates||{},updatedAt:new Date().toISOString()};};
async function body(request){const bytes=Number(request.headers.get('content-length')||0);if(bytes>10_000_000)err('Project exceeds 10 MB',413);const text=await request.text();if(text.length>10_000_000)err('Project exceeds 10 MB',413);try{return JSON.parse(text);}catch{err('Invalid request JSON');}}
const pathFor=(user,type,id_)=>'users/'+user+'/'+type+'/'+safeId(id_)+'.json';
async function read(bucket,path){const obj=await bucket.get(path);if(!obj)err('Not found',404);return {value:await obj.json(),etag:obj.etag};}
async function write(bucket,path,value,etag){const result=await bucket.put(path,JSON.stringify(value),{httpMetadata:{contentType:'application/json'},...(etag?{onlyIf:{etagMatches:etag}}:{})});if(!result)err('Another action changed this job. Refresh and retry.',409);return result;}
function requirePaid(env){if(env.ALLOW_PAID_GENERATION!=='true')err('Paid AI generation is disabled. No provider calls have been made.',423);if(!env.FAL_KEY)err('A server-side FAL_KEY must be configured first.',423);}
async function fal(env,method,url,payload){const response=await fetch(url,{method,headers:{Authorization:'Key '+env.FAL_KEY,'content-type':'application/json'},...(payload?{body:JSON.stringify(payload)}:{}),redirect:'manual'});if(!response.ok)err('Provider request failed. Inspect its dashboard; an uncertain submission may still be billable.',502);return response.json();}
export async function api(request,env){
 const u=new URL(request.url),parts=u.pathname.split('/').filter(Boolean);let user=request.headers.get('oai-authenticated-user-id');
 if(!user&&env.DEV_MODE==='true')user='local-development';if(!user)return json({error:'Sign in to use your private studio.'},401);
 user=encodeURIComponent(user);
 if(request.method!=='GET'){if(request.headers.get('origin')!==u.origin)return json({error:'Same-origin request required'},403);if(!request.headers.get('content-type')?.startsWith('application/json')&&!u.pathname.startsWith('/api/export-media/'))return json({error:'JSON required'},415);}
 if(!env.BUCKET)return json({error:'Persistent storage is not connected. Contact the site owner.'},503);
 try{
  if(u.pathname==='/api/status')return json({storage:true,providerConfigured:!!env.FAL_KEY,paidEnabled:env.ALLOW_PAID_GENERATION==='true'&&!!env.FAL_KEY,spendingAuthorized:false});
  if(u.pathname==='/api/projects'&&request.method==='GET'){
   const listing=await env.BUCKET.list({prefix:'users/'+user+'/projects/',limit:100});const rows=await Promise.all(listing.objects.map(async o=>{const obj=await env.BUCKET.get(o.key);const p=await obj.json();return {id:p.id,name:p.name,updatedAt:p.updatedAt,variants:p.variants?.length||0};}));return json(rows.sort((a,b)=>b.updatedAt.localeCompare(a.updatedAt)));
  }
  if(u.pathname==='/api/projects'&&request.method==='POST'){const p=cleanProject(await body(request));p.id=id();await write(env.BUCKET,pathFor(user,'projects',p.id),p);return json(p,201);}
  if(parts[1]==='projects'&&parts[2]){
   const path=pathFor(user,'projects',parts[2]);
   if(request.method==='GET')return json((await read(env.BUCKET,path)).value);
   if(request.method==='PUT'){const old=await read(env.BUCKET,path),p=cleanProject(await body(request));p.id=parts[2];await write(env.BUCKET,path,p,old.etag);return json(p);}
  }
  if(u.pathname==='/api/check'&&request.method==='POST'){const p=cleanProject(await body(request));return json({reports:p.variants.map(v=>({id:v.id,...audit(v,p.kit,p.format)})),estimate:estimate(p.variants,p.format,p.rates)});}
  if(u.pathname==='/api/jobs'&&request.method==='POST'){
   requirePaid(env);const data=await body(request),p=(await read(env.BUCKET,pathFor(user,'projects',data.projectId))).value;
   const issues=preflightProject(p);if(issues.length)err(issues.join('; '));const rejected=p.variants.filter(v=>!audit(v,p.kit,p.format).passed);if(rejected.length)err('Fix rejected scripts before paid generation.');
   const quote=estimate(p.variants,p.format,p.rates);if(!quote.configured)err('Enter verified positive provider rates first.');if(!Number.isFinite(data.approvedCost)||data.approvedCost<quote.usd)err('Explicit budget approval must cover the estimate.');
   if(data.confirm!=='APPROVE_PAID_GENERATION')err('Explicit cost confirmation is required.');
   const job={id:id(),projectId:p.id,project:p,quote,budget:data.approvedCost,tasks:p.variants.flatMap(v=>promptTasks(v,p.format).map(t=>({...t,variantId:v.id}))),index:0,phase:'ready',ledger:[],assets:[],createdAt:new Date().toISOString()};await write(env.BUCKET,pathFor(user,'jobs',job.id),job);return json(job,201);
  }
  if(parts[1]==='jobs'&&parts[2]){
   const path=pathFor(user,'jobs',parts[2]),record=await read(env.BUCKET,path),job=record.value;
   if(request.method==='GET')return json(job);
   if(parts[3]==='advance'&&request.method==='POST'){
    requirePaid(env);if(job.phase==='complete'||job.phase==='blocked'||job.phase==='submitting')return json(job);
    const task=job.tasks[job.index];if(!task){job.phase='complete';await write(env.BUCKET,path,job,record.etag);return json(job);}
    if(job.phase==='ready'){
     // Commit submitting state before calling the vendor; ambiguous requests are never resubmitted automatically.
     job.phase='submitting';const rates=job.project.rates,usd=task.units*rates[{image:'image',clip:'videoSecond',voice:'voiceCharacter'}[task.kind]];job.ledger.push({variantId:task.variantId,model:task.model,units:task.units,estimatedUsd:usd,actualUsd:null,time:new Date().toISOString(),event:'submitted_or_uncertain'});await write(env.BUCKET,path,job,record.etag);
     try{
      let payload={prompt:task.prompt};if(task.kind==='image')payload={...payload,image_size:'portrait_16_9',num_images:1,output_format:'png',enable_safety_checker:true};
      if(task.kind==='clip'){const image=job.assets.find(a=>a.variantId===task.variantId&&a.name===task.image);if(!image)err('Start image missing');const asset=await env.BUCKET.get(image.key);const bytes=new Uint8Array(await asset.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));payload={...payload,image_url:'data:image/png;base64,'+btoa(binary),duration:task.units,resolution:'1080p',aspect_ratio:'9:16',fps:24,generate_audio:false,enable_safety_checker:true};}
      if(task.kind==='voice')payload={text:task.prompt,voice:'Rachel',enable_safety_checker:true};
      const receipt=await fal(env,'POST','https://queue.fal.run/'+task.model,payload);if(!/^[A-Za-z0-9_-]{1,100}$/.test(receipt.request_id||''))err('Invalid provider receipt');job.receipt=receipt.request_id;job.phase='polling';await write(env.BUCKET,path,job);return json(job);
     }catch{job.phase='blocked';job.error='Provider submission is uncertain. Review the saved ledger and vendor dashboard before any retry.';await write(env.BUCKET,path,job);return json(job);}
    }
    if(job.phase==='polling'){
     const base='https://queue.fal.run/'+task.model.split('/').slice(0,2).join('/')+'/requests/'+job.receipt;
     const status=await fal(env,'GET',base+'/status');if(!['IN_QUEUE','IN_PROGRESS','COMPLETED'].includes(status.status)){job.phase='blocked';job.error='Provider job failed. Inspect the saved receipt and reconcile billing.';await write(env.BUCKET,path,job,record.etag);return json(job);}if(status.status!=='COMPLETED')return json(job);
     const result=await fal(env,'GET',base),media=task.kind==='image'?result.images?.[0]:task.kind==='clip'?result.video:result.audio;
     const remote=new URL(media?.url);if(remote.protocol!=='https:'||!(remote.hostname==='fal.media'||remote.hostname.endsWith('.fal.media')))err('Unexpected provider media host');
     const asset=await fetch(remote,{redirect:'manual'});if(!asset.ok)err('Provider media download failed');if(Number(asset.headers.get('content-length')||0)>100_000_000)err('Provider media too large');
     const key='users/'+user+'/media/'+job.id+'/'+task.variantId+'/'+task.name;await env.BUCKET.put(key,asset.body,{httpMetadata:{contentType:asset.headers.get('content-type')||'application/octet-stream'}});job.assets.push({variantId:task.variantId,name:task.name,key,url:'/api/media/'+job.id+'/'+task.variantId+'/'+task.name});job.index++;delete job.receipt;job.phase=job.index===job.tasks.length?'complete':'ready';await write(env.BUCKET,path,job,record.etag);return json(job);
    }
   }
  }
  if(u.pathname==='/api/exports'&&request.method==='GET'){
   const list=await env.BUCKET.list({prefix:'users/'+user+'/exports/',limit:200});const values=await Promise.all(list.objects.filter(o=>o.key.endsWith('.json')).map(async o=>{const a=await env.BUCKET.get(o.key);return a.json();}));return json(values.sort((a,b)=>b.createdAt.localeCompare(a.createdAt)));
  }
  if(u.pathname==='/api/exports'&&request.method==='POST'){
   const data=await body(request);safeId(data.projectId);safeId(data.variantId);await read(env.BUCKET,pathFor(user,'projects',data.projectId));
   if(!data.qa||typeof data.qa!=='object'||data.qa.publishReady!==false)err('A human-review report is required');
   const exportId=id(),record={id:exportId,projectId:data.projectId,variantId:data.variantId,name:String(data.name).slice(0,120),qa:data.qa,createdAt:new Date().toISOString(),ready:false};await write(env.BUCKET,pathFor(user,'exports',exportId),record);return json(record,201);
  }
  if(parts[1]==='export-media'&&parts[2]){
   const path=pathFor(user,'exports',parts[2]),record=await read(env.BUCKET,path),key='users/'+user+'/videos/'+parts[2]+'.mp4';
   if(request.method==='POST'){
    if(request.headers.get('content-type')!=='video/mp4')err('MP4 required');const bytes=await request.arrayBuffer();if(bytes.byteLength>75_000_000)err('Video exceeds 75 MB');const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');if(hash!==record.value.qa.sha256)err('Video hash does not match its QA record');await env.BUCKET.put(key,bytes,{httpMetadata:{contentType:'video/mp4'}});record.value.ready=true;record.value.url='/api/export-media/'+parts[2];await write(env.BUCKET,path,record.value,record.etag);return json(record.value);
   }
   if(request.method==='GET'){const asset=await env.BUCKET.get(key);if(!asset)err('Video not found',404);return new Response(asset.body,{headers:{'content-type':'video/mp4','content-disposition':'inline; filename="'+record.value.name.replace(/[^a-zA-Z0-9._-]/g,'_')+'"','cache-control':'private,max-age=300','accept-ranges':'none'}});}
  }
  if(parts[1]==='media'&&request.method==='GET'){
   const jobId=safeId(parts[2]),variant=safeId(parts[3]);if(!/^(image-\d+\.png|clip-\d+\.mp4|voice\.mp3)$/.test(parts[4]||''))err('Invalid asset');const key='users/'+user+'/media/'+jobId+'/'+variant+'/'+parts[4],asset=await env.BUCKET.get(key);if(!asset)err('Media not found',404);return new Response(asset.body,{headers:{'content-type':asset.httpMetadata?.contentType||'application/octet-stream','cache-control':'private,max-age=300'}});
  }
  return json({error:'Endpoint not found'},404);
 }catch(e){return json({error:e.status?e.message:'Request failed. No provider details or credentials are exposed.'},e.status||500);}
}
