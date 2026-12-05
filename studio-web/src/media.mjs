import {PRESETS,DISCLOSURE,audit} from './engine.mjs';
let ffmpegPromise;
export const loadImage=source=>new Promise((resolve,reject)=>{const image=new Image;image.onload=()=>resolve(image);image.onerror=()=>reject(new Error('Could not decode this image. Use a valid PNG.'));image.src=source;});
function wrap(ctx,text,maxWidth){const lines=[];let line='';for(const word of String(text).split(/\s+/)){const next=(line+' '+word).trim();if(ctx.measureText(next).width>maxWidth&&line){lines.push(line);line=word;}else line=next;}if(line)lines.push(line);return lines;}
export function drawScene(canvas,project,variant,time,pack,logo){
 const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height,k=project.kit,wide=w>h;const family=k.fontData?'SapphireBrand':'system-ui';
 const index=project.format.shots.findIndex(s=>time>=s.start_s&&time<s.start_s+s.duration_s),shot=project.format.shots[index<0?project.format.shots.length-1:index];
 ctx.fillStyle=k.colors.background;ctx.fillRect(0,0,w,h);
 const accent=ctx.createRadialGradient(w*.65,h*.28,0,w*.65,h*.28,w*.8);accent.addColorStop(0,k.colors.accent+'38');accent.addColorStop(1,k.colors.background);ctx.fillStyle=accent;ctx.fillRect(0,0,w,h);
 const m=w*.075;ctx.fillStyle=k.colors.foreground;ctx.font=`600 ${Math.round(w*(wide?.018:.033))}px ${family}`;ctx.fillText(k.name.toUpperCase(),m,h*.09);
 const motion=1+Math.sin(time/project.format.duration_s*Math.PI)*.025,boxW=w*(wide?.32:.54),boxH=h*(wide?.45:.42),scale=Math.min(boxW/pack.width,boxH/pack.height)*motion,pw=pack.width*scale,ph=pack.height*scale;
 ctx.save();ctx.shadowColor='#00000040';ctx.shadowBlur=w*.04;ctx.shadowOffsetY=w*.02;ctx.drawImage(pack,(w-pw)/2,h*(wide?.18:.19)+(boxH-ph)/2,pw,ph);ctx.restore();
 if(logo){const ls=Math.min(w*.22/logo.width,h*.055/logo.height);ctx.drawImage(logo,w-m-logo.width*ls,h*.055,logo.width*ls,logo.height*ls);}
 const fontSize=Math.round(w*(wide?.027:.05));ctx.font=`600 ${fontSize}px ${family}`;ctx.fillStyle=k.colors.foreground;const lines=wrap(ctx,variant.lines[shot.slot],w-m*2);let y=h*(wide?.69:.67);for(const line of lines.slice(0,4)){ctx.fillText(line,m,y);y+=fontSize*1.25;}
 ctx.fillStyle=k.colors.accent;ctx.fillRect(m,h*.84,w-m*2,Math.max(2,w*.002));ctx.fillStyle=k.colors.foreground;ctx.font=`500 ${Math.round(w*(wide?.012:.024))}px ${family}`;ctx.fillText(DISCLOSURE,m,h*.88);
 const small=Math.round(w*(wide?.011:.019));ctx.font=`${small}px ${family}`;const d=wrap(ctx,k.required_disclaimer,w-m*2);d.forEach((line,i)=>ctx.fillText(line,m,h*.92+i*small*1.28));
 if(k.fictional){ctx.font=`500 ${Math.round(w*.012)}px ${family}`;ctx.fillStyle=k.colors.foreground;ctx.textAlign='right';ctx.fillText('FICTIONAL DEMO',w-m,h*.98);ctx.textAlign='left';}
 return shot;
}
async function loadScript(url){if(url.includes('ffmpeg.js')&&window.FFmpegWASM)return;await new Promise((resolve,reject)=>{const s=document.createElement('script');s.src=url;s.onload=resolve;s.onerror=()=>reject(new Error('Video tools failed to load. Check your connection and retry.'));document.head.appendChild(s);});}
export async function videoTools(onStatus=()=>{}){
 if(!ffmpegPromise)ffmpegPromise=(async()=>{onStatus('Loading the local video renderer. First use downloads about 31 MB.');await loadScript('/vendor/ffmpeg.js');const ff=new window.FFmpegWASM.FFmpeg;await ff.load({coreURL:location.origin+'/vendor/ffmpeg-core.js',wasmURL:location.origin+'/runtime/ffmpeg-core.wasm'});return ff;})().catch(e=>{ffmpegPromise=null;throw new Error(typeof e==='string'?e:(e?.message||'The video runtime could not load. Check the connection and retry.'));});return ffmpegPromise;
}
export function cancelRenderer(){if(ffmpegPromise){ffmpegPromise.then(ff=>ff.terminate()).catch(()=>{});ffmpegPromise=null;}}
async function inspectBlob(blob,format){
 const url=URL.createObjectURL(blob),video=document.createElement('video');video.muted=true;video.preload='auto';
 const ready=new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('Rendered video could not be decoded in this browser.')),20000);video.onloadeddata=()=>{clearTimeout(timer);resolve();};video.onerror=()=>{clearTimeout(timer);reject(new Error('Rendered video failed playback validation.'));};});video.src=url;await ready;
 const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;const ctx=canvas.getContext('2d',{willReadFrequently:true}),sheet=document.createElement('canvas');sheet.width=960;sheet.height=Math.round(320*video.videoHeight/video.videoWidth)*2;const sc=sheet.getContext('2d');
 const seek=async time=>{await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('Video frame inspection timed out.')),10000);video.onseeked=()=>{clearTimeout(timer);resolve();};video.currentTime=Math.max(.001,Math.min(time,video.duration-.04));});};
 const black=()=>{ctx.drawImage(video,0,0,64,64);const pixels=ctx.getImageData(0,0,64,64).data;let count=0;for(let i=0;i<pixels.length;i+=4)if(pixels[i]<20&&pixels[i+1]<20&&pixels[i+2]<20)count++;return count/4096>=.98;};
 try{await seek(.01);const firstBlack=black();await seek(video.duration-.08);const lastBlack=black();for(let i=0;i<Math.min(6,format.shots.length);i++){await seek(format.shots[i].start_s+.05);sc.drawImage(video,(i%3)*320,Math.floor(i/3)*(sheet.height/2),320,sheet.height/2);}return {width:video.videoWidth,height:video.videoHeight,duration:video.duration,firstBlack,lastBlack,contact:sheet.toDataURL('image/png')};}finally{video.removeAttribute('src');video.load();URL.revokeObjectURL(url);}
}
function avcProfile(bytes){for(let i=4;i<bytes.length-8;i++)if(bytes[i]===97&&bytes[i+1]===118&&bytes[i+2]===99&&bytes[i+3]===67&&bytes[i+4]===1)return ({66:'Baseline',77:'Main',88:'Extended',100:'High',110:'High 10'})[bytes[i+5]]||'Unknown';return 'Unknown';}
export async function renderProduct(project,variant,{preview=true,narration,providerMedia,onStatus=()=>{},onProgress=()=>{},onLog=()=>{}}={}){
 const report=audit(variant,project.kit,project.format);if(!report.passed)throw new Error('Fix this script’s compliance issues before rendering.');
 const preset=PRESETS[project.preset],ratio=preview?Math.min(1,540/preset.w):1,w=Math.round(preset.w*ratio/2)*2,h=Math.round(preset.h*ratio/2)*2;
 const ff=await videoTools(onStatus),logs=[],listener=({message})=>{logs.push(message);onLog(message);};ff.on('log',listener);
 const names=[];const run=async args=>{const code=await ff.exec(args);if(code!==0)throw new Error('Video processing failed. Reduce resolution or reload the local renderer.');};
 const pack=await loadImage(project.kit.packshot),logo=project.kit.logoData?await loadImage(project.kit.logoData):null,canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
 try{
  const clips=[];
  for(let i=0;i<project.format.shots.length;i++){
   const shot=project.format.shots[i],name='scene-'+i+'.png',clip='scene-'+i+'.mp4';drawScene(canvas,project,variant,shot.start_s+.01,pack,logo);
   const blob=await new Promise(r=>canvas.toBlob(r,'image/png'));await ff.writeFile(name,new Uint8Array(await blob.arrayBuffer()));names.push(name,clip);onStatus('Rendering scene '+(i+1)+' of '+project.format.shots.length+' locally…');
   if(providerMedia?.[i]){
    const source='source-'+i+'.mp4';await ff.writeFile(source,new Uint8Array(await providerMedia[i].arrayBuffer()));names.push(source);
    // Overlay the exact product/caption layer, while preserving visible provider background.
    const overlay=document.createElement('canvas');overlay.width=w;overlay.height=h;const oc=overlay.getContext('2d');
    oc.drawImage(canvas,0,0,w,h*.12,0,0,w,h*.12);oc.drawImage(canvas,0,h*.62,w,h*.38,0,h*.62,w,h*.38);
    const wide=w>h,boxW=w*(wide?.32:.54),boxH=h*(wide?.45:.42),scale=Math.min(boxW/pack.width,boxH/pack.height),pw=pack.width*scale,ph=pack.height*scale;
    oc.drawImage(pack,(w-pw)/2,h*(wide?.18:.19)+(boxH-ph)/2,pw,ph);
    const layer=await new Promise(r=>overlay.toBlob(r,'image/png'));await ff.writeFile(name,new Uint8Array(await layer.arrayBuffer()));
    await run(['-i',source,'-loop','1','-i',name,'-filter_complex',`[0:v]scale=${w}:${h}:force_original_aspect_ratio=increase,crop=${w}:${h}[b];[b][1:v]overlay=0:0[v]`,'-map','[v]','-t',String(shot.duration_s),'-r','24','-an','-c:v','libx264','-profile:v','main','-coder','1','-pix_fmt','yuv420p','-preset','ultrafast',clip]);
   }else{
    await run(['-loop','1','-i',name,'-t',String(shot.duration_s),'-r','24','-an','-c:v','libx264','-profile:v','main','-coder','1','-pix_fmt','yuv420p','-preset','ultrafast','-crf',preview?'26':'20',clip]);
   }
   clips.push(clip);onProgress((i+1)/(project.format.shots.length+2));
  }
  await ff.writeFile('concat.txt',new TextEncoder().encode(clips.map(n=>`file '${n}'`).join('\n')));names.push('concat.txt','silent.mp4','final.mp4');
  onStatus('Assembling your MP4…');await run(['-f','concat','-safe','1','-i','concat.txt','-c','copy','silent.mp4']);
  let loudness=null;
  if(narration){
   const sourceURL=URL.createObjectURL(narration),audio=new Audio;audio.preload='metadata';const length=await new Promise((resolve,reject)=>{audio.onloadedmetadata=()=>resolve(audio.duration);audio.onerror=()=>reject(new Error('Narration could not be decoded. Use MP3, WAV or AAC.'));audio.src=sourceURL;});URL.revokeObjectURL(sourceURL);if(!Number.isFinite(length)||length>project.format.duration_s+.05)throw new Error('Narration is longer than the format. Shorten it or extend scene timing before rendering.');
   onStatus('Normalizing narration and checking audio…');await ff.writeFile('voice.input',new Uint8Array(await narration.arrayBuffer()));names.push('voice.input');
   const from=logs.length;await ff.exec(['-i','voice.input','-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-']);const data=logs.slice(from).join('\n').match(/\{[^{}]*"input_i"[^{}]*\}/s);const stats=data?JSON.parse(data[0]):null;
   if(!stats||!Number.isFinite(Number(stats.input_i)))throw new Error('Narration is silent or unreadable. Upload a clear voice recording.');
   const filter=`loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I=${stats.input_i}:measured_TP=${stats.input_tp}:measured_LRA=${stats.input_lra}:measured_thresh=${stats.input_thresh}:offset=${stats.target_offset},apad`;
   await run(['-i','silent.mp4','-i','voice.input','-map','0:v','-map','1:a','-c:v','copy','-af',filter,'-t',String(project.format.duration_s),'-ar','44100','-c:a','aac','-b:a','128k','-movflags','+faststart','final.mp4']);
   const offset=logs.length;await ff.exec(['-i','final.mp4','-af','loudnorm=I=-14:TP=-1:print_format=json','-f','null','-']);const measured=logs.slice(offset).join('\n').match(/\{[^{}]*"input_i"[^{}]*\}/s);if(measured){const m=JSON.parse(measured[0]);loudness={lufs:Number(m.input_i),truePeak:Number(m.input_tp)};}
  }else await run(['-i','silent.mp4','-c','copy','-movflags','+faststart','final.mp4']);
  let metadata=null;try{const code=await ff.ffprobe(['-v','error','-show_streams','-show_format','-of','json','-o','probe.json','final.mp4']);if(code===0){metadata=JSON.parse(new TextDecoder().decode(await ff.readFile('probe.json')));names.push('probe.json');}}catch{}
  const bytes=await ff.readFile('final.mp4'),blob=new Blob([bytes],{type:'video/mp4'}),digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');
  const inspected=await inspectBlob(blob,project.format),profile=avcProfile(bytes);
  const file='sapphire-'+variant.id+'-'+project.preset+(preview?'-preview':'')+'.mp4';
  const actualVideo=metadata?.streams?.find(s=>s.codec_type==='video');
  const qa={file,width:inspected.width,height:inspected.height,duration:inspected.duration,codec:'H.264 '+profile,firstBlack:inspected.firstBlack,lastBlack:inspected.lastBlack,metadataSource:metadata?'ffprobe + decoded frames':'Decoded frames + MP4 AVC configuration',fps:24,size:blob.size,packshotVisibleSeconds:project.format.duration_s,packshotEvidence:'Local compositor provenance',captions:'Burned from reviewed script',transcriptMatch:'UNKNOWN — independent transcription not run',audio:narration?'AAC 44.1 kHz': 'Silent — no narration supplied',loudness,fullPreset:!preview,sha256:digest,humanApprovalRequired:true,publishReady:false,notes:[]};
  if(preset.sb&&profile!=='Main')qa.notes.push('H.264 Main profile is not independently verified; review before Amazon SB delivery.');
  if(preview)qa.notes.push('Preview resolution; render Full size for delivery dimensions.');if(!narration)qa.notes.push('Add narration before audio-dependent platform review.');if(preset.sb&&(qa.duration<6||qa.duration>45))qa.notes.push('Amazon SB duration is outside 6–45 seconds.');if(preset.sb&&qa.duration>20)qa.notes.push('Amazon recommends 20 seconds or less.');
  if(inspected.firstBlack||inspected.lastBlack)qa.notes.push('Boundary black frame detected; do not deliver this file.');
  onProgress(1);return {blob,file,qa,contact:inspected.contact};
 }finally{ff.off('log',listener);for(const name of names)try{await ff.deleteFile(name);}catch{}}
}
export async function makeZip(project,results){await loadScript('/vendor/jszip.js');const zip=new window.JSZip;zip.file('project.json',JSON.stringify(project,null,2));zip.file('README.txt','Sapphire Supplement Ad Engine export\nHuman review required before delivery.\nLocal product videos are not AI actor footage.\n');for(const [id,r] of results){zip.file(r.file,r.blob);zip.file(id+'-qa.json',JSON.stringify(r.qa,null,2));if(r.contact)zip.file(id+'-contact.png',r.contact.split(',')[1],{base64:true});}return zip.generateAsync({type:'blob',compression:'STORE'});}
export function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}
