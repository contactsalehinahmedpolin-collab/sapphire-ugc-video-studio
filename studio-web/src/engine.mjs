export const FDA='These statements have not been evaluated by the Food and Drug Administration. This product is not intended to diagnose, treat, cure, or prevent any disease.';
export const DISCLOSURE='AI-assisted creative · Not a customer testimonial';
export const PRESETS={meta_9x16:{name:'Meta Reels',w:1080,h:1920},meta_4x5:{name:'Meta Feed',w:1080,h:1350},tiktok_9x16:{name:'TikTok',w:1080,h:1920},amazon_sb_16x9:{name:'Amazon Sponsored Brands',w:1920,h:1080,sb:true},amazon_sb_9x16:{name:'Amazon Sponsored Brands · vertical',w:1080,h:1920,sb:true},amazon_listing:{name:'Amazon listing',w:1920,h:1080}};
export const normal=s=>String(s||'').normalize('NFKC').toLowerCase().replace(/[\u200B-\u200F\uFEFF]/g,'').replace(/\s+/g,' ').trim();
export const tokens=s=>normal(s).match(/[\p{L}\p{N}']+/gu)||[];
export function jaccard(a,b){const x=new Set(tokens(a)),y=new Set(tokens(b));return new Set([...x,...y]).size?[...x].filter(v=>y.has(v)).length/new Set([...x,...y]).size:1;}
export const dedupe=a=>a.reduce((v,s)=>v.some(t=>jaccard(t,s)>.8)?v:[...v,s],[]);
const rules=[[/\b(cur(?:e[sd]?|ing)|treat\w*|heal\w*|prevent\w*|diagnos\w*|therap\w*)\b/i,'Medical treatment/cure language'],[/\b(cancer|diabet\w*|arthritis|depression|anxiety|hypertension|disease\w*|insomnia|adhd|alzheimer\w*|erectile dysfunction|covid|infection\w*|blood pressure)\b/i,'Disease or medical-condition claim'],[/\b(guarantee\w*|miracle|instant fix|fda approved|clinically proven)\b|100\s*%/i,'Unsubstantiated or absolute promise'],[/\bbefore\b.{0,70}\bafter\b|\btransformation\b/i,'Before/after outcome framing'],[/\b(i\s+(lost|gained|cured|recovered|feel|felt|used|tried)|my\s+(results|symptoms|recovery)|cured my|verified buyer|customer (review|testimonial)|doctor recommended)\b/i,'Personal-result or customer testimonial assertion']];
export function scan(text,banned=[]){const value=normal(text);return [...rules.filter(([p])=>p.test(value)).map(([,s])=>s),...banned.filter(b=>normal(b)&&new RegExp('(^|\\W)'+normal(b).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'($|\\W)').test(value)).map(()=> 'Brand banned word')];}
export function claimList(kit){return [...kit.approved_claims,...(kit.claim_paraphrases||[]).filter(p=>kit.approved_claims.includes(p.source)).map(p=>p.approved_text)];}
const slots=['hook_line','problem_line','product_shot','benefit_line','social_proof_line','cta_line'];
export function audit(variant,kit,format){
 const issues=[], claims=claimList(kit),allowed={hook_line:kit.hooks,problem_line:[kit.problem_line],product_shot:[kit.product_line],benefit_line:claims,social_proof_line:[kit.social_proof_line],cta_line:kit.ctas};
 for(const slot of slots){const line=variant.lines[slot]||'';if(!line.trim())issues.push(slot+': line is empty');for(const reason of scan(line,kit.banned_words))issues.push(slot+': '+reason);if(slot==='benefit_line'&&!claims.some(c=>normal(c)===normal(line)))issues.push('Benefit must match an approved claim or explicitly reviewed paraphrase');if(/\b(support\w*|promote\w*|maintain\w*|boost\w*|improv\w*)\b/.test(normal(line))&&!claims.some(c=>normal(c)===normal(line)))issues.push(slot+': unapproved structure/function claim');if(!allowed[slot]?.some(v=>normal(v)===normal(line)))issues.push(slot+': outside reviewed brand copy');}
 for(const claim of claims)for(const reason of scan(claim,kit.banned_words))issues.push('Approved claim list: '+reason);
 for(const text of [variant.avatar?.description,variant.broll,...format.shots.map(s=>s.visual)])issues.push(...scan(text||'',kit.banned_words));
 if(!kit.avatars_are_ai||variant.avatar?.is_ai!==true)issues.push('Explicit AI actor declaration is required');
 if(normal(kit.required_disclaimer)!==normal(FDA)&&normal(kit.required_disclaimer)!==normal(FDA.replace('These statements have','This statement has')))issues.push('Full FDA structure/function disclaimer is required');
 const script=format.shots.map(s=>variant.lines[s.slot]||'').join(' '),count=tokens(script).length,wps=count/format.duration_s;
 if(wps<2||wps>2.7)issues.push('Pacing must be 2.0–2.7 words/second; currently '+wps.toFixed(2));
 return {passed:!issues.length,issues:[...new Set(issues)],wps:Number(wps.toFixed(2)),wordCount:count,humanReviewRequired:true,deliveryApproved:false};
}
export function validateKit(k){
 const errors=[];if(!k||typeof k!=='object')return ['Brand kit is missing'];
 if(/"(?:fal_key|api_key|authorization|password|access_token|refresh_token)"\s*:/i.test(JSON.stringify(k)))errors.push('Credentials must not be included in a brand kit');
 if(typeof k.name!=='string'||!k.name.trim()||k.name.length>80)errors.push('Product name is required (80 characters maximum)');
 for(const key of ['hooks','ctas','approved_claims','banned_words','avatars'])if(!Array.isArray(k[key])||k[key].length>100||(!k[key].length&&key!=='banned_words'))errors.push('Invalid '+key+' list');
 for(const key of ['problem_line','product_line','social_proof_line','required_disclaimer'])if(typeof k[key]!=='string'||k[key].length>500)errors.push('Invalid '+key);
 for(const value of [...(k.hooks||[]),...(k.ctas||[]),...(k.approved_claims||[]),...(k.banned_words||[])])if(typeof value!=='string'||value.length>400)errors.push('Copy lines must be at most 400 characters');
 for(const key of ['background','foreground','accent'])if(!/^#[0-9a-f]{6}$/i.test(k.colors?.[key]||''))errors.push('Invalid '+key+' color');
 if(k.packshot&&!/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(k.packshot))errors.push('Use a PNG packshot');
 if(k.fontData&&(typeof k.fontData!=='string'||!/^data:[a-zA-Z0-9.+\/-]+;base64,[A-Za-z0-9+/=]+$/.test(k.fontData)||k.fontData.length>1_500_000))errors.push('Invalid or oversized brand font');
 if(k.packshot?.length>5_600_000||k.logoData?.length>1_500_000)errors.push('Packshot/logo exceeds upload size');
 for(const a of k.avatars||[])if(!/^[a-z0-9-]{1,60}$/.test(a.id||'')||typeof a.description!=='string'||a.description.length>400)errors.push('Invalid actor');
 return [...new Set(errors)];
}
export function planVariants(kit,format,n){
 const invalid=validateKit(kit);if(invalid.length)throw new Error(invalid.join('; '));
 if(!Number.isInteger(n)||n<1||n>200)throw new Error('Choose 1–200 variants');
 const axes=[dedupe(kit.hooks),dedupe(claimList(kit)),kit.avatars,dedupe(kit.ctas)],total=axes.reduce((a,b)=>a*b.length,1);
 if(n>total)throw new Error('Only '+total+' unique combinations remain. Add reviewed hooks, claims, actors or CTAs.');
 let seed=91827;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 const indices=new Set;while(indices.size<n)indices.add(Math.floor(rand()*total));
 return [...indices].map((index,i)=>{const c=[];for(const axis of [...axes].reverse()){c.unshift(axis[index%axis.length]);index=Math.floor(index/axis.length);}const [hook,claim,avatar,cta]=c;return {id:'v'+String(i+1).padStart(4,'0'),lines:{hook_line:hook,problem_line:kit.problem_line,product_shot:kit.product_line,benefit_line:claim,social_proof_line:kit.social_proof_line,cta_line:cta},avatar:structuredClone(avatar),broll:kit.broll||'Unbranded tabletop. No labels or products.'};});
}
export function estimate(variants,format,rates){
 const sceneSeconds=format.shots.reduce((n,s)=>n+(s.duration_s<=6?6:s.duration_s<=8?8:10),0),chars=variants.reduce((n,v)=>n+format.shots.reduce((a,s)=>a+(v.lines[s.slot]||'').length,0),0),images=variants.length*format.shots.length;
 const configured=['image','videoSecond','voiceCharacter'].every(k=>Number.isFinite(rates?.[k])&&rates[k]>0);
 return {images,clips:images,seconds:variants.length*sceneSeconds,characters:chars,usd:configured?Number((images*rates.image+variants.length*sceneSeconds*rates.videoSecond+chars*rates.voiceCharacter).toFixed(6)):null,configured};
}
export function validateFormat(f){if(!f||!Array.isArray(f.shots)||!Number.isFinite(f.duration_s)||f.duration_s<6||f.duration_s>60)throw new Error('Invalid format');let t=0;for(const s of f.shots){if(!Number.isFinite(s.start_s)||Math.abs(s.start_s-t)>.02||!Number.isFinite(s.duration_s)||s.duration_s<=0||s.duration_s>10||!slots.includes(s.slot))throw new Error('Invalid scene timeline');t+=s.duration_s;}if(Math.abs(t-f.duration_s)>.02)throw new Error('Scene durations must match total duration');return f;}
export function promptTasks(v,format){const lead='Fictional AI presenter; never a customer endorsement. No text, logos, products, packaging or medical imagery. ';return [...format.shots.flatMap((s,i)=>[{kind:'image',name:'image-'+i+'.png',prompt:lead+v.avatar.description+'. '+s.visual,units:1,model:'fal-ai/flux/schnell'},{kind:'clip',name:'clip-'+i+'.mp4',prompt:'Silent natural motion. '+lead+v.avatar.description+'. '+s.visual,units:s.duration_s<=6?6:s.duration_s<=8?8:10,model:'fal-ai/ltx-2.3/image-to-video',image:'image-'+i+'.png'}]),{kind:'voice',name:'voice.mp3',prompt:format.shots.map(s=>v.lines[s.slot]).join(' '),units:format.shots.reduce((n,s)=>n+v.lines[s.slot].length,0),model:'fal-ai/elevenlabs/tts/multilingual-v2'}];}
export function preflightProject(p){const issues=validateKit(p?.kit);if(!p?.kit?.packshot)issues.push('Upload a real PNG packshot');try{validateFormat(p.format);}catch(e){issues.push(e.message);}if(!PRESETS[p?.preset])issues.push('Choose an export preset');if(!Array.isArray(p?.variants)||!p.variants.length||p.variants.length>200)issues.push('Plan 1–200 variants');return issues;}
