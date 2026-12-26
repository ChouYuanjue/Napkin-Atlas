import {db} from './storage.js?v=neon-v7-1';
import {plainMathText,rich} from './math-text.js';
import {normalizeBibText,chapterDisplay} from './source-labels.js';

const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const button=(text,fn)=>{const b=make('button',text);b.type='button';b.onclick=fn;return b};
const anchor=(text,href)=>{const a=make('a',text);a.href=href;return a};
const dropdown=(pairs,name)=>{const s=make('select');if(name)s.setAttribute('aria-label',name);for(const [v,t] of pairs)s.add(new Option(t,v));return s};
const problemStatusOptions=[['untried','Untried'],['attempted','Attempted'],['solved','Solved'],['review','Review']];
function compactChapter(ctx,n){const c=ctx.catalog.chapters.find(x=>x.n===n);return n<95?'Ch. '+n:chapterDisplay(c).split(' · ')[0]}
const flatten=s=>String(s??'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const hit=(value,query)=>flatten(value).includes(flatten(query));
function visibleRich(target,markup,index){
 if(markup){target.innerHTML=rich(markup);normalizeBibText(target,index)}
}
async function review(panel,ctx){
 const rows=await db.all('reviewDeck'),sources=await ctx.sources?.().catch(()=>({}))||{},box=make('section',null,'review-card');
 if(!ctx.plugin('srs-review-deck')){const banner=make('div',null,'review-enable-banner');banner.append(make('p','Spaced review buttons are currently hidden in the Reader.'),button('Enable Spaced Review Cards',async()=>{await ctx.setPlugin('srs-review-deck',true);banner.remove()}));panel.append(banner)}
 panel.append(box);
 function show(){
  box.replaceChildren();const now=Date.now(),due=rows.filter(x=>!x.nextReviewAt||new Date(x.nextReviewAt).getTime()<=now),c=due[0];
  box.append(make('p','Due '+due.length+' of '+rows.length+' cards','eyebrow'));
  if(!c){if(!rows.length){box.append(make('p','No cards yet. Add a definition or theorem from the reader.'));return}const next=rows.map(x=>new Date(x.nextReviewAt)).filter(x=>!Number.isNaN(+x)).sort((a,b)=>a-b)[0];box.append(make('p','All caught up · '+rows.length+' '+(rows.length===1?'card':'cards')+' in deck'+(next?' · Next review '+new Intl.DateTimeFormat('en',{dateStyle:'medium'}).format(next):'')));return}
  const title=plainMathText(c.promptHtml)||plainMathText(c.prompt||c.promptText||c.title||'Review');box.append(make('h2',title));
  const controls=make('div',null,'review-source-actions');if(c.chapterId!=null)controls.append(anchor('Open in Reader ↗',ctx.chapterURL(c.chapterId,c.refId||'')));
  controls.append(button('Remove card',async()=>{await db.del('reviewDeck',c.id??c.refId);rows.splice(rows.indexOf(c),1);ctx.toast('Removed from review deck.');show()}));box.append(controls);
  const reveal=button('Reveal answer',()=>{if(!reveal.isConnected)return;const answer=make('div',null,'review-answer nr-prose');if(c.answerHtml)visibleRich(answer,c.answerHtml,sources);else answer.textContent=plainMathText(c.answer||c.answerText||c.text||'');const bar=make('div',null,'tool-display');
   for(const [i,label] of ['Again','Hard','Good','Easy'].entries())bar.append(button(label,async()=>{for(const x of bar.querySelectorAll('button'))x.disabled=true;const q=[1,3,4,5][i],reps=q<3?0:(c.repetitions||0)+1,ef=Math.max(1.3,(c.easeFactor||2.5)+.1-(5-q)*(.08+(5-q)*.02)),days=q<3?1:reps===1?1:reps===2?6:Math.max(1,Math.round((c.intervalDays||1)*ef));const updated={...c,intervalDays:days,easeFactor:ef,repetitions:reps,nextReviewAt:new Date(Date.now()+days*86400000).toISOString()};await db.set('reviewDeck',c.id??c.refId,updated);rows[rows.indexOf(c)]=updated;show()}));
   reveal.replaceWith(answer,bar)
  });box.append(reveal)
 }
 show()
}
async function glossary(panel,ctx){
 const rows=await ctx.data('glossary'),sources=await ctx.sources?.().catch(()=>({}))||{},query=make('input'),chips=make('div',null,'chipbar glossary-chips'),filters=make('div',null,'library-filters glossary-filters'),count=make('p',null,'muted'),results=make('div',null,'glossary-results');
 let kind='All',shown=50;query.type='search';query.placeholder='Find a word or notation…';query.setAttribute('aria-label','Find a word or notation');
 for(const label of ['All','Notation','Vocabulary']){const b=button(label==='All'?'All ('+rows.length+')':label,()=>{kind=label;shown=50;draw()});b.dataset.kind=label;chips.append(b)}
 panel.append(chips,filters,count,results);filters.append(query);
 function draw(){for(const b of chips.children)b.setAttribute('aria-pressed',String(b.dataset.kind===kind));const q=query.value;const list=rows.filter(r=>(kind==='All'||r.kind===kind)&&(!q||hit([r.term,r.meaning,r.tex].join(' '),q)));count.textContent=list.length+' '+(list.length===1?'entry':'entries');results.replaceChildren();for(const r of list.slice(0,shown)){const row=anchor('',ctx.chapterURL(r.n,r.a));row.className='library-row glossary-row';let body=make('div',null,'glossary-entry nr-prose');if(r.entryHtml)visibleRich(body,r.entryHtml,sources);else body.textContent=r.term;row.append(body,make('small',r.kind==='Notation'?'Appendix D · Notation':compactChapter(ctx,r.n)+' · Vocabulary'));results.append(row)}if(shown<list.length)results.append(button('Show more',()=>{shown+=50;draw()}))}
 query.oninput=()=>{shown=50;draw()};draw()
}
async function problems(panel,ctx){
 const rows=await ctx.data('problems'),sources=await ctx.sources?.().catch(()=>({}))||{},filters=make('div',null,'library-filters problem-filters'),query=make('input');query.type='search';query.placeholder='Search problems…';query.setAttribute('aria-label','Search problems');
 const part=dropdown([['','All parts'],...ctx.catalog.parts.map(c=>[c.n,c.title])],'Part'),chapter=dropdown([['','All chapters'],...ctx.catalog.chapters.filter(c=>c.n<95).map(c=>[c.n,c.n+' · '+c.title])],'Chapter'),difficulty=dropdown([['','Any difficulty'],...[0,1,2,3].map(n=>[n,n+' chilies'])],'Difficulty'),importance=dropdown([['','Any importance'],['normal','Normal'],['starred','Starred'],['daggered','Daggered']],'Importance'),support=dropdown([['','Any support'],['h','With hint'],['z','With solution']],'Support'),status=dropdown([['','Any status'],...problemStatusOptions],'Status');
 filters.append(query,part,chapter,difficulty,importance,support,status);const count=make('p',null,'muted'),results=make('div',null,'problem-results');panel.append(filters,count,results);const states=new Map((await db.all('problemStates')).map(s=>[s.problemId,s.status]));let shown=50;
 const match=()=>rows.filter(r=>(!query.value||hit([r.t,r.excerpt||r.s,r.tex].join(' '),query.value))&&(!part.value||String(ctx.catalog.chapters.find(c=>c.n===r.n)?.part)===part.value)&&(!chapter.value||String(r.n)===chapter.value)&&(!difficulty.value||String(r.c)===difficulty.value)&&(!importance.value||r.k===importance.value)&&(!support.value||r[support.value])&&(!status.value||(states.get(r.a)||'untried')===status.value));
 function draw(){const matched=match();count.textContent=matched.length+' '+(matched.length===1?'problem':'problems');results.replaceChildren();for(const r of matched.slice(0,shown)){
  const article=make('article',null,'problem-row'),left=anchor('',ctx.chapterURL(r.n,r.a));left.className='problem-row-link';const head=make('div',null,'problem-row-head');head.append(make('strong',r.t));if(r.c>0){const difficulty=make('span','🌶'.repeat(r.c),'problem-badge');difficulty.setAttribute('aria-label',r.c+' chilies');head.append(difficulty)}if(r.k==='starred')head.append(make('span','★ Used later','problem-badge'));else if(r.k==='daggered')head.append(make('span','† Good to know','problem-badge'));left.append(head);const excerpt=make('div',null,'problem-excerpt nr-prose');if(r.excerptHtml)visibleRich(excerpt,r.excerptHtml,sources);else excerpt.textContent=r.excerpt||r.s;left.append(excerpt);
  const ss=dropdown(problemStatusOptions,r.t+' solve status');ss.className='problem-row-status';ss.value=states.get(r.a)||'untried';ss.onchange=async()=>{states.set(r.a,ss.value);await db.set('problemStates',r.a,{...(await db.get('problemStates',r.a)||{}),problemId:r.a,status:ss.value});if(status.value&&status.value!==ss.value)draw()};article.append(left,ss);results.append(article)
 }if(shown<matched.length)results.append(button('Show more',()=>{shown+=50;draw()}))}
 filters.oninput=()=>{shown=50;draw()};draw()
}
export async function mountLibrary(root,ctx,path){
 const panel=make('section',null,'library-page');root.append(panel);panel.append(make('div','An Infinitely Large Napkin · Interactive Edition','eyebrow'),make('h1',{'/problems':'Problem Bank','/glossary':'Notation & Vocabulary','/review':'Review Cards','/about':'About this edition'}[path]||'The Napkin'));
 if(path==='/about'){const {mountAbout}=await import('./about-page.js');return mountAbout(panel,ctx)}
 if(path==='/review')return review(panel,ctx);
 if(path==='/glossary')return glossary(panel,ctx);
 return problems(panel,ctx)
}
