import {db,stores,exportData,importData} from './storage.js?v=neon-v7-1';

export const OFFLINE_TEXT_CACHE='napkin-offline-text-v1';
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!=null)x.textContent=text;if(cls)x.className=cls;return x};
const btn=(t,fn)=>{const b=el('button',t);b.type='button';b.onclick=fn;return b};
const link=(t,h)=>{const a=el('a',t);a.href=h;return a};
const group=(p,t)=>p.append(el('h3',t));
function actions(p,...nodes){const a=el('div',null,'tool-display');a.append(...nodes);p.append(a);return a}
const select=list=>{const s=el('select');for(const [v,t] of list)s.add(new Option(t,v));return s};
const download=(name,data,type)=>{const a=el('a'),url=URL.createObjectURL(new Blob([data],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
const DURATION=25*60000;
let remaining=DURATION,deadline=null,timerHandle=null,timerContext;
function timerValue(){return deadline==null?remaining:Math.max(0,deadline-Date.now())}
function timerText(ms){const sec=Math.ceil(ms/1000);return Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0')}
function renderTimers(){
 const now=timerValue(),running=deadline!=null;
 for(const c of document.querySelectorAll('.ed-focus-clock')){
  c.textContent='⏱ '+timerText(now);c.setAttribute('aria-pressed',String(running));c.setAttribute('aria-label','Focus timer: '+(running?'Pause':'Start')+' ('+timerText(now)+')');
  c.title='Focus timer: click to start/pause'
 }
 for(const r of document.querySelectorAll('.ed-focus-reset'))r.hidden=!running&&now>=DURATION
}
function timerTick(){if(deadline!=null&&timerValue()<=0){remaining=0;deadline=null;clearInterval(timerHandle);timerHandle=null;timerContext?.toast('Your focus session has ended.')}renderTimers()}
function timerToggle(){if(deadline!=null){remaining=timerValue();deadline=null;clearInterval(timerHandle);timerHandle=null}else if(remaining>0){deadline=Date.now()+remaining;clearInterval(timerHandle);timerHandle=setInterval(timerTick,250)}renderTimers()}
function timerReset(){clearInterval(timerHandle);timerHandle=null;remaining=DURATION;deadline=null;renderTimers()}
function timerControls(header=false){
 const bar=el('div',null,header?'ed-focus-controls ed-focus-header':'ed-focus-controls');
 const clock=btn('⏱ 25:00',timerToggle);clock.className='ed-focus-clock';const reset=btn('↺',timerReset);reset.className='ed-focus-reset';reset.setAttribute('aria-label','Reset focus timer to 25:00');reset.title='Reset focus timer to 25:00';
 if(header){bar.id='focus-timer-wrap';clock.id='focus-timer';reset.id='focus-timer-reset'}bar.append(clock,reset);return bar
}
export function refreshTimer(ctx){
 timerContext=ctx;let bar=document.getElementById('focus-timer-wrap');
 if(!ctx.plugin('focus-timer')){bar?.remove();const old=document.getElementById('focus-timer');old?.remove();timerReset();renderTimers();return}
 if(!bar){bar=timerControls(true);document.getElementById('edition-header')?.append(bar)}renderTimers()
}
function safeName(id){return String(id??'unassigned').replace(/[^A-Za-z0-9_-]/g,'_')}
export function inkSVG(strokes){
 const valid=[];
 for(const stroke of strokes||[]){const raw=stroke.points||stroke.pts||(Array.isArray(stroke)?stroke:[]);const pts=Array.isArray(raw)?raw.map(p=>[Number(p?.x??p?.[0]),Number(p?.y??p?.[1])]).filter(p=>p.every(Number.isFinite)):[];if(pts.length)valid.push({pts,highlight:['highlight','highlighter'].includes(stroke.tool)})}
 if(!valid.length)return '';
 let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;for(const s of valid)for(const [px,py] of s.pts){minX=Math.min(minX,px);minY=Math.min(minY,py);maxX=Math.max(maxX,px);maxY=Math.max(maxY,py)}const x=Math.floor(minX-20),y=Math.floor(minY-20),w=Math.max(40,Math.ceil(maxX+20-x)),h=Math.max(40,Math.ceil(maxY+20-y));
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+[x,y,w,h].join(' ')+'" width="'+w+'" height="'+h+'">'+valid.map(s=>'<polyline points="'+s.pts.map(p=>p.join(',')).join(' ')+'" fill="none" stroke="'+(s.highlight?'#d9ae34':'#111111')+'" stroke-width="'+(s.highlight?'11':'2.1')+'" opacity="'+(s.highlight?'.42':'1')+'" stroke-linecap="round" stroke-linejoin="round"/>').join('')+'</svg>'
}
async function exportNotes(ctx){
 const {zipSync,strToU8}=await import('./vendor/fflate.mjs'),files=Object.create(null),by=new Map();
 function add(n,t){n=safeName(n);by.set(n,(by.get(n)||'')+t+'\n\n')}
 for(const r of await db.all('annotations'))add(r.chapterId??r.chapter,'> '+String(r.textQuote||r.quote||'')+'\n\n'+String(r.noteMarkdown||r.text||''));
 for(const s of await db.all('chapterScratchpads')){const id=s.chapterId??s.chapter;add(id,s.markdown||s.text||'');const svg=inkSVG(s.inkStrokes||s.strokes||[]);if(svg){const safe=safeName(id);files['sketch-'+safe+'.svg']=strToU8(svg);add(id,'![Sketch](sketch-'+safe+'.svg)')}}
 for(const [n,t] of by)files['chapter-'+n+'.md']=strToU8('# Chapter '+n+'\n\n'+t.replaceAll('\\\n','\n'));if(!Object.keys(files).length)files['README.md']=strToU8('No notes yet.');
 download('napkin-notes.zip',zipSync(files),'application/zip')
}
function offlineControl(parent,ctx){
 group(parent,'Offline edition');const status=el('p','','muted');status.setAttribute('aria-live','polite');let active=false,paths=[...ctx.catalog.chapters.map(c=>['/semantic/ch-'+c.n+'.fragment.html','/edition-release/e3eb7d50055c2df38f540b65/reader-source/ch-'+c.n+'.json']),...ctx.labs.map(l=>['/edition-release/e3eb7d50055c2df38f540b65/labs/'+l.id+'.js'])],total=paths.length;
 const save=btn('Download full offline edition',async()=>{
  if(active)return;if(!navigator.onLine){ctx.toast('Reconnect to cache the book.');return}
  active=true;save.disabled=clear.disabled=true;let hits=0,failed=0;
  try{const cache=await caches.open(OFFLINE_TEXT_CACHE);for(const modulePaths of paths){try{for(const path of modulePaths){if(path.startsWith('/edition-release/e3eb7d50055c2df38f540b65/labs/')||!await cache.match(path)){const r=await fetch(path,{cache:'no-cache',headers:{'X-Napkin-Text-Cache':'1'}});if(!r.ok)throw Error(String(r.status));await cache.put(path,r.clone())}}hits++}catch{failed++}status.textContent='Cached '+hits+' / '+total+' modules…'}status.textContent='Cached '+hits+' / '+total+' modules'+(failed?'. Reconnect to save the remaining modules.':'. Full text and Labs are available on this device.')}catch{status.textContent='Offline edition could not be cached on this device.'}finally{active=false;save.disabled=clear.disabled=false}
 });
 const clear=btn('Clear offline edition cache',async()=>{if(active)return;await caches.delete(OFFLINE_TEXT_CACHE);status.textContent='Cached 0 / '+total+' modules.';ctx.toast('Saved full-edition cache cleared.')});parent.append(status);actions(parent,save,clear);
 if(!('caches'in window)){save.disabled=clear.disabled=true;status.textContent='Offline caching is unavailable in this browser.';return}
 caches.open(OFFLINE_TEXT_CACHE).then(async c=>{let hits=0;for(const modulePaths of paths){const entries=await Promise.all(modulePaths.map(path=>c.match(path)));if(entries.every(Boolean))hits++}if(!active)status.textContent='Cached '+hits+' / '+total+' modules.'}).catch(()=>{if(!active)status.textContent='Offline caching is unavailable in this browser.'})
}

export async function openTools(ctx,options,save){
 const p=ctx.showDialog('Tools & extensions'),tabbar=el('div',null,'ed-settings-tabs');tabbar.setAttribute('role','tablist');tabbar.setAttribute('aria-label','Tools and extensions sections');p.before(tabbar);
 const tabs=[],panes=[];let current=0;
 const choose=(i,focus=false)=>{current=i;tabs.forEach((b,j)=>{b.setAttribute('aria-selected',String(i===j));b.tabIndex=i===j?0:-1;panes[j].hidden=i!==j});if(focus)tabs[i].focus()};
 for(const [i,label] of ['Reading & Tools','Book & Views','Backup & Offline'].entries()){
  const b=btn(label,()=>choose(i));b.setAttribute('role','tab');b.id='tools-tab-'+i;b.setAttribute('aria-controls','tools-panel-'+i);tabbar.append(b);tabs.push(b);
  const pane=el('section',null,'ed-settings-pane');pane.id='tools-panel-'+i;pane.setAttribute('role','tabpanel');pane.setAttribute('aria-labelledby',b.id);p.append(pane);panes.push(pane)
 }
 tabbar.onkeydown=e=>{let i=current;if(e.key==='ArrowLeft')i=(i+2)%3;else if(e.key==='ArrowRight')i=(i+1)%3;else if(e.key==='Home')i=0;else if(e.key==='End')i=2;else return;e.preventDefault();choose(i,true)};
 choose(0);const [reading,book,backup]=panes;
 group(reading,'Reading environment');const themes=[['paper','Napkin Paper'],['sepia','Café Sepia'],['ink','Chalkboard Ink']];
 actions(reading,...themes.map(([v,label])=>{const b=btn(label,()=>{document.documentElement.dataset.theme=v;localStorage.setItem('napkin-edition-theme',v);dispatchEvent(new Event('napkin:theme'));for(const t of b.parentElement.children)t.setAttribute('aria-pressed',String(t===b))});b.setAttribute('aria-pressed',String(document.documentElement.dataset.theme===v));return b}));
 const size=el('div',null,'ed-font-controls'),sizeText=el('span','Font size'),sizeReset=btn((ctx.fontScale||100)+'%',()=>adjust(100)),adjust=async n=>{const value=await ctx.setReaderScale?.(n);sizeReset.textContent=(value||100)+'%'};
 sizeReset.setAttribute('aria-label','Reset reader font size to 100%');size.append(sizeText,btn('A-',()=>adjust((ctx.fontScale||100)-10)),sizeReset,btn('A+',()=>adjust((ctx.fontScale||100)+10)));reading.append(size);
 const readingAids=new Set(['hover-previews','vocab-notation-lens','prototype-pinner','birds-eye-mode','chapter-dep-graph']);
 const toggles=(title,choices)=>{group(reading,title);for(const [id,name] of choices){const row=el('label',null,'tool-line'),input=el('input');input.type='checkbox';input.checked=ctx.plugin(id);row.append(el('span',name),input);reading.append(row);input.onchange=async()=>{if(ctx.setPlugin)await ctx.setPlugin(id,input.checked);else{options[id]=input.checked;await save();dispatchEvent(new CustomEvent('napkin:plugins',{detail:{id,enabled:input.checked}}))}if(id==='focus-timer'){refreshTimer(ctx);timerBox.hidden=!input.checked}}}};
 const timerBox=el('div',null,'ed-settings-timer');timerBox.append(el('span','Focus timer'),timerControls(false));timerBox.hidden=!ctx.plugin('focus-timer');
 toggles('Reading Aids',ctx.plugins.filter(([id])=>readingAids.has(id)));toggles('Study Modes',ctx.plugins.filter(([id])=>!readingAids.has(id)));reading.append(timerBox);timerContext=ctx;renderTimers();
 group(book,'Views & Tools');const panorama=el('div',null,'tool-line'),desc=el('div');desc.append(el('strong','Full Napkin Panorama'),el('p','Spread all 95 chapters & 2,705 statements on one giant canvas','muted'));panorama.append(desc,link('Open →','/panorama'));book.append(panorama);group(book,'Book & study');actions(book,btn('Show orientation strip',()=>{p.closest('dialog')?.close();ctx.showOrientation()}),link('Problem bank','/problems'),link('Sources & further reading','/sources'),link('Glossary','/glossary'),link('Review cards','/review'),link('About & credits','/about'),link('Original print desk','/reader.html'));
 group(backup,'Workspace data');const usage=el('p','Stored on this device','muted');backup.append(usage);navigator.storage?.estimate?.().then(v=>{if(v?.quota)usage.textContent=((v.usage||0)/1048576).toFixed(1)+' MB used on this device'}).catch(()=>{});const file=el('input');file.type='file';file.accept='.json,application/json';file.hidden=true;const mode=select([['merge','Merge imported work'],['replace','Replace current workspace']]);mode.setAttribute('aria-label','Import mode');backup.append(mode,file);
 file.onchange=async()=>{try{const f=file.files[0];if(!f)return;if(f.size>50e6)throw Error('File exceeds 50 MB.');const d=JSON.parse(await f.text());if(mode.value==='replace'&&!confirm('Replace this edition’s local workspace with the selected file?'))return;await importData(d,mode.value==='replace');ctx.toast('Workspace imported.');location.reload()}catch(e){ctx.toast(e.message)}};
 actions(backup,btn('Export workspace (.napkin.json)',async()=>download('napkin-workspace.napkin.json',JSON.stringify(await exportData(),null,2),'application/json')),btn('Import workspace',()=>file.click()),btn('Export notes as Markdown (.zip)',()=>exportNotes(ctx)));
 offlineControl(backup,ctx);
 actions(backup,btn('Reset local workspace',async()=>{if(!confirm('Reset this edition’s notes, drawings and settings on this device?')||!confirm('This cannot be undone. Continue?'))return;for(const s of stores)await db.clear(s);location.reload()}));
 backup.append(el('p','Your previous print-edition notebook is preserved separately.','muted'));const privacy=el('p',null,'ed-local-trust');privacy.append(document.createTextNode('Saved privately in this browser · Works offline · '),btn('Export backup',()=>ctx.exportBackup()));backup.append(privacy)
}
