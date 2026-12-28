import {labs,labById} from './labs/registry.js';
import {labSketch} from './lab-sketches.js';
import {normalizeHitTargets} from './labs/_core/plot.js';
export {labs,labById};
const el=(t,text,c)=>{const n=document.createElement(t);if(text!=null)n.textContent=text;if(c)n.className=c;return n},
 link=(t,url,c)=>{const x=el('a',t,c);x.href=url;return x},
 btn=(t,fn,c)=>{const b=el('button',t,c);b.type='button';b.onclick=fn;return b};
export const chapterRange=l=>l.chapters[0]>=300?'Appendix E':'Ch. '+(l.chapters.length>1?l.chapters[0]+'–'+l.chapters.at(-1):l.chapters[0]);
export const labSearch=l=>[l.title,l.id,chapterRange(l),l.chapters.map(n=>'Ch. '+n+' chapter '+n).join(' '),l.part,l.bookRef,l.tagline,l.description,...l.keywords].join(' ').normalize('NFKC').toLowerCase();
export const labMatches=(l,q)=>q.normalize('NFKC').toLowerCase().replace(/\bch\.\s*(?=\d)/g,'ch. ').trim().split(/\s+/).filter(Boolean).every(t=>labSearch(l).includes(t));
export const domainGroups=['Foundations','Algebra & Groups','Quantum','Analysis & Measure','Geometry & Riemann','Number Theory','Topology & Categories','Algebraic Geometry','Set Theory & Logic'];
export const domainLabel=g=>({Foundations:'Foundations (I–III)','Algebra & Groups':'Algebra & Groups (IV–VI)',Quantum:'Quantum (VII)','Analysis & Measure':'Analysis & Measure (VIII–XI)','Geometry & Riemann':'Geometry & Riemann (XII–XIII)','Number Theory':'Number Theory (XIV–XV)','Topology & Categories':'Topology & Categories (XVI–XVIII)','Algebraic Geometry':'Algebraic Geometry (XIX–XX)','Set Theory & Logic':'Set Theory & Logic (XXI–XXII, App. E)'}[g]||g);
export const sectionURL=(ctx,l)=>ctx.chapterURL(l.chapters[0],l.sectionAnchor||'');
export function mountLab(root,id,opts={}){
 let disposed=false,clean,stopHitTargets;const lab=labById(id);if(!lab){root.replaceChildren(el('p','Laboratory not found.'));return()=>{}}
 root.classList.add('napkin-lab');const host=el('div',null,'lab-interactive');root.replaceChildren(host);host.dataset.lab=id;host.dataset.mode=opts.mode==='inline'?'inline':['board','widget','canvas'].includes(opts.mode)?'board':'page';host.setAttribute('aria-label',lab.title);
 // Legacy modules keep their own ABI; new named modules receive the V7 ABI.
 import('./labs/'+id+'.js').then(m=>{if(disposed)return;const mount=m.mount||m.default;let mounting=true;const onStateChange=value=>{if(!disposed&&!mounting)opts.onStateChange?.(value)};clean=mount(host,m.mount?{...opts,mode:host.dataset.mode,onStateChange}:{...opts,onStateChange});if(m.mount)host.querySelector('.rl-work')?.classList.add('rl-split');const norm=s=>String(s||'').replace(/\s+/g,' ').trim();for(const lead of host.querySelectorAll('.rl-description')){if((m.mount&&host.dataset.mode!=='page')||(host.dataset.mode==='page'&&norm(lead.textContent)===norm(lab.description))){lead.hidden=true;lead.style.display='none'}}mounting=false;stopHitTargets=normalizeHitTargets(host)}).catch(err=>{
  if(disposed)return;
  if(!navigator.onLine||/fetch|network|load failed|importing a module/i.test(String(err?.message))){const notice=el('div',null,'lab-offline');notice.append(el('strong',"This lab hasn't been cached offline yet."),el('p','Reconnect or use Settings → Download full offline edition.'));host.replaceChildren(notice)}
  else {host.replaceChildren(el('p','The laboratory could not load.'));console.error(err)}
 });
 const dispose=()=>{if(disposed)return;disposed=true;stopHitTargets?.();if(typeof clean==='function')clean();else clean?.dispose?.()};dispose.snapshot=()=>typeof clean?.snapshot==='function'?clean.snapshot():null;return dispose
}
function galleryCard(ctx,l,saved){const card=el('article',null,'lab-card');const head=el('div',null,'lab-card-head');head.append(el('small',chapterRange(l)+' · '+l.bookRef,'lab-ref'));if(saved.has(l.id))head.append(el('span','Saved','lab-saved'));card.append(labSketch(l.id,'lab-card-thumb'),head,el('h2',l.title),el('p',l.tagline));const foot=el('div',null,'lab-card-footer');foot.append(link('Open Lab','/labs/'+l.id,'lab-go'),link('Read '+chapterRange(l),sectionURL(ctx,l)));card.append(foot);return card}
export async function mountGallery(root,ctx){
 const id=location.pathname.split('/').filter(Boolean)[1],lab=labById(id);root.className='library-page lab-gallery';root.append(el('div',id?'Napkin Labs · Interactive module':'An Infinitely Large Napkin · Explore','eyebrow'),el('h1',id?(lab?.title||'Lab not found'):'Napkin Labs'));
 if(id&&!lab){root.append(link('Return to Labs','/labs'));return}
 if(!id){
 root.append(el('p',labs.length+' mathematical experiments from the book. Move an object, test a prediction, then return to the proof.','muted'));
 const saved=new Set((await ctx.db.keys('settings').catch(()=>[])).filter(x=>String(x).startsWith('lab:')).map(x=>String(x).slice(4)));
 const bar=el('section',null,'lab-discovery'),input=el('input',null,'lab-filter');input.type='search';input.placeholder='Filter '+labs.length+' labs by chapter, topic, or theorem (e.g. Jordan, Minkowski, Ch. 56)…';input.setAttribute('aria-label','Filter labs by chapter, topic or theorem');
 const chips=el('div',null,'lab-filters');chips.setAttribute('aria-label','Filter by domain');const status=el('p',null,'lab-result');status.setAttribute('aria-live','polite');bar.append(input,chips,status);const sections=el('div',null,'lab-groups');root.append(bar,sections);
 let domain='All';const filterNames=['All',...(saved.size?['Saved']:[]),...domainGroups];
 const membership=(l,g)=>g==='Saved'?saved.has(l.id):g==='All'||l.domainGroup===g;
 for(const g of filterNames){const k=labs.filter(l=>membership(l,g)).length,b=btn(domainLabel(g)+' ('+k+')',()=>{domain=g;draw()},'lab-filter-chip');b.dataset.group=g;chips.append(b)}
 const openness=new Map();function draw(){
  for(const b of chips.children)b.setAttribute('aria-pressed',String(b.dataset.group===domain));
  const q=input.value,matching=labs.filter(l=>membership(l,domain)&&labMatches(l,q));status.textContent='Showing '+matching.length+' of '+labs.length+' labs';sections.replaceChildren();
  if(!matching.length){sections.append(el('p','No experiments match these filters.'),btn('Clear filters',()=>{domain='All';input.value='';draw();input.focus()}));return}
  for(const p of new Set(matching.map(l=>l.part))){const ls=matching.filter(l=>l.part===p),group=el('details',null,'lab-part');group.open=q.trim()!==''||domain!=='All'||openness.get(p)!==false;group.ontoggle=()=>{if(!q.trim()&&domain==='All'&&group.isConnected)openness.set(p,group.open)};group.append(el('summary',p+' · '+ls.length+' '+(ls.length===1?'lab':'labs')));const grid=el('div',null,'lab-directory');for(const l of ls)grid.append(galleryCard(ctx,l,saved));group.append(grid);sections.append(group)}
 }
 input.oninput=draw;draw();return
 }
 root.append(el('p',lab.description,'muted'));const actions=el('div',null,'lab-actions'),pin=btn('Pin to Board',()=>{const value=structuredClone(dispose?.snapshot?.()??state??{});return ctx.pin({labId:id,title:lab.title,chapter:lab.chapters[0],initialState:value,state:value})}),reset=btn('Reset',async()=>{if(!active)return;dispose?.();state=null;await ctx.db.del('settings','lab:'+id);if(active)start()}),copy=btn('Copy Link',async()=>{try{await navigator.clipboard.writeText(location.href);ctx.toast('Copied.')}catch{const input=el('input');input.value=location.href;root.append(input);input.select();document.execCommand('copy');input.remove();ctx.toast('Copied.')}});
 pin.disabled=reset.disabled=true;actions.append(link('Labs / '+lab.part,'/labs'),el('span',chapterRange(lab)+' · '+lab.bookRef,'lab-ref'),link('Open '+(lab.sectionAnchor?'section':'chapter')+' in Reader',sectionURL(ctx,lab)),pin,reset,copy);root.append(actions);
 const work=el('div');root.append(work);let state=null,dispose=null,active=true;ctx.onCleanup(()=>{active=false;dispose?.()});
 function start(){dispose=mountLab(work,id,{mode:'page',initialState:state,onStateChange:s=>{if(!active)return;state=structuredClone(s);ctx.db.set('settings','lab:'+id,state).catch(()=>ctx.toast('Unable to save lab state.'))}})}
 state=await ctx.db.get('settings','lab:'+id).catch(()=>null);if(!active)return;pin.disabled=reset.disabled=false;start();
 const nav=el('nav',null,'lab-next-prev');const i=labs.indexOf(lab);if(i>0)nav.append(link('← Previous Lab · '+labs[i-1].title,'/labs/'+labs[i-1].id));if(i+1<labs.length)nav.append(link('Next Lab → · '+labs[i+1].title,'/labs/'+labs[i+1].id));root.append(nav)
}
