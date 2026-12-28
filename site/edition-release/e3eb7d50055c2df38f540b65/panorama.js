import {cartography,traceCone} from './panorama-model.js?v=neon-v7-1';
import {canvasLenses} from './atlas/board-menu.js?v=neon-v7-1';
import {displaySource,formatProse} from './url-display.js';
import {clamp,rectHit,rectIntersects,ScreenGrid,lodOf,makeIndex,neighbors,searchItems} from './panorama-model.js?v=neon-v7-1';
import {escapeHTML as esc} from './atlas/model.js';
import {rich,sourceCard,label as nodeLabel,chapterN,indexes,preferredEdges,kindOf} from './atlas/deep-model.js';
import {sourceBibLabel,chapterDisplay,normalizeBibText,replaceBibTokens} from './source-labels.js';
const CSS=new URL('./panorama.css?v=neon-v7-1', import.meta.url),KINDS={theorem:'Theorem',lemma:'Lemma',proposition:'Proposition',corollary:'Corollary',definition:'Definition',example:'Example',remark:'Remark',moral:'Moral',problem:'Problem',sproblem:'Problem ★',dproblem:'Problem †',ques:'Question',exercise:'Exercise',fact:'Fact',claim:'Claim',abuse:'Abuse',step:'Step','remark*':'Remark'};
const label=p=>p.title||[KINDS[p.kind]||p.kind,p.number].filter(Boolean).join(' ')||p.id;
const b=(act,text,extra='')=>'<button type="button" data-pan="'+esc(act)+'" '+extra+'>'+text+'</button>';
const statusCycle=['unseen','learning','understood','review'];
const shortDomain={'alg-nt-1':'Algebraic NT I','alg-nt-2':'Algebraic NT II','alg-top-1':'Alg. Topology I','alg-top-2':'Alg. Topology II','alg-geo-1':'Algebraic Geo I','rep-th':'Rep. Theory','diff-geo':'Differential Geo.','measure-pr':'Measure & Prob.'};
const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
function nodeName(p){let t=String(p.title||'');if(t)return t;return [KINDS[p.kind]||p.kind,p.number].filter(Boolean).join(' ')}
export async function mountPanorama(root,ctx){
 const begun=performance.now();let cssReady=Promise.resolve();if(!document.querySelector('link[data-panorama-css]')){let l=document.createElement('link');l.rel='stylesheet';l.href=CSS;l.dataset.panoramaCss='';cssReady=new Promise((resolve,reject)=>{l.onload=resolve;l.onerror=reject});document.head.append(l)}
 root.className='np-root';root.innerHTML='<section class="np-stage" aria-label="Full Napkin Panorama"><canvas class="np-sheet" tabindex="0" role="img" aria-label="All 95 chapters and mathematical statements on a navigable canvas"></canvas><div class="np-promotions"></div><div class="np-top-left">'+canvasLenses(false,true)+'</div><div class="np-controls"><button data-pan="search" aria-label="Search" class="np-find">⌕</button><div class="np-search"><label><span class="sr-only">Find a statement</span><input type="search" placeholder="Search 2,705 statements, chapters, sources…" aria-label="Search 2,705 statements, chapters, sources" autocomplete="off"></label><div class="np-results" hidden></div></div><button class="np-filter-toggle" data-pan="filters" aria-label="Filters" aria-expanded="false"><span>Filters</span></button><button data-pan="study" aria-pressed="false">My Study</button><div class="np-flyout" hidden><div class="np-layer"></div><div class="np-spot"></div></div></div><div class="np-census"></div><div class="np-minimap"><small>Overview</small><canvas aria-label="Overview minimap"></canvas></div><div class="np-zoom"></div><aside class="np-inspector" hidden aria-label="Statement Inspector"></aside><div class="np-hover" hidden></div><aside class="np-legend-popup" hidden></aside><div class="np-directory" role="dialog" aria-modal="true" aria-label="Statement Directory" hidden></div><div class="np-status sr-only" role="status" aria-live="polite"></div></section>';
 const stage=root.querySelector('.np-stage'),q=s=>stage.querySelector(s),cv=q('.np-sheet'),cx=cv.getContext('2d',{alpha:false}),mini=q('.np-minimap canvas'),mc=mini.getContext('2d'),promotion=q('.np-promotions'),inspector=q('.np-inspector'),results=q('.np-results'),search=q('.np-search input'),hoverBox=q('.np-hover'),status=q('.np-status');
 const [layout]=await Promise.all([ctx.data?ctx.data('panorama-layout'):fetch('/edition-release/e3eb7d50055c2df38f540b65/data/panorama-layout.json').then(r=>r.json()),cssReady]);const fetched=performance.now(),indexStart=performance.now(),idx=makeIndex(layout),indexMs=performance.now()-indexStart,[WX,WY,WW,WH]=layout.worldBounds;
 root.dataset.panoramaQuadtreeMs=String(indexMs.toFixed(3));let activeCallouts=[],clean=[],closed=false,raf=0,frameCount=0,lastLOD=0,w=0,h=0,dpr=1,v={x:WW/2,y:WH/2,z:.08},colors={},selected=null,hovered=null,cone='1',seen=new Set(),layers=[true,false,false,false],spot='All',master=new Map(),masterCh=new Set(),openFilters=false,deepIx=null,deepPromise=null,graphNodes=null,graphSources=null,selectionSeq=0,searchList=[],promoted=new Map(),lastPromote=0,anim=null,pointers=new Map(),drag=null,pinch=null,dirGroup='chapters',directoryList=[],hoverTimes=[],lastView='',requestFrame=false;
 const on=(el,k,f,o)=>{el.addEventListener(k,f,o);clean.push(()=>el.removeEventListener(k,f,o))};let RO,lastMotion=0,promoteTimer=0;
 const geo=cartography(idx,layout);
 const layerNames=['Math Dependencies','Concept Bridges · Auto','Author & Community Sources','Hints & Appendix Links'].map((name,i)=>[name,geo.totals[i]]);
 let trace=traceCone(idx,null,1),overDomain=null,tiles=[],cardRects=[],resumeRect=null,study=false,studyTouched=false;
 const readingCh=new Set(),notes=new Set();
 const lastCh=Number(ctx.chapterFromSlug((localStorage.getItem('napkin-last-reader')||'').split('/').pop().split('#')[0])?.n);
 root.dataset.layerCounts=geo.totals.join(',');root.dataset.landmarkCount=geo.landmarks.length;
 const studyUI=()=>{q('[data-pan=study]').setAttribute('aria-pressed',String(study));root.dataset.study=[study,lastCh,notes.size,master.size].join(',')};
 function layerUI(){q('.np-layer').innerHTML=[0,3,2,1].map(i=>'<label title="'+(i===1?'Opt-in lexical vocabulary match — not a logical proof dependency':i===2?'Only exact author and community shelf edges':'Exact explicit LaTeX references')+'"><input type="checkbox" data-layer="'+i+'" '+(layers[i]?'checked':'')+'> <span>'+esc(layerNames[i][0])+' ('+Number(layerNames[i][1]).toLocaleString('en-US')+')</span></label>').join('');
 q('.np-spot').innerHTML=['All','Theorems','Definitions','Examples','Problems ★','Mastered'].map(k=>b('spot:'+k,k,'aria-pressed="'+(spot===k)+'"')).join('');
 q('.np-filter-toggle').setAttribute('aria-expanded',String(openFilters));stage.classList.toggle('np-filters-open',openFilters);q('.np-flyout').hidden=!openFilters;q('.np-filter-toggle').classList.toggle('changed',!layers[0]||layers.slice(1).some(Boolean)||spot!=='All')}
 function censusUI(){q('.np-census').innerHTML='<div class="np-census-full"><strong>'+layout.stats.digraphDomains+' domains · '+layout.stats.numberedChapters+' chapters · '+Number(layout.stats.statementNodes).toLocaleString()+' statements · '+Number(layout.stats.explicitEdges).toLocaleString()+' explicit refs</strong> <small>+ '+layout.stats.supplementalTerritories+' supplemental territories</small></div><div class="np-census-legend"><span class="np-lg-thm">● Thm/Lem</span><span class="np-lg-def">◆ Def</span><span class="np-lg-example">● Example</span><span class="np-lg-problem">★ Problem</span><span class="np-lg-moral">◉ Moral</span>'+b('legend','?','aria-label="Provenance legend"')+b('directory','Statement Directory')+'</div><div class="np-census-compact"><strong>'+Number(layout.stats.statementNodes).toLocaleString('en-US')+' statements · '+Number(layout.stats.explicitEdges).toLocaleString('en-US')+' refs</strong>'+b('legend','?','aria-label="Provenance legend"')+b('directory','Directory','aria-label="Statement Directory"')+'</div>'}
 function zoomUI(){const z=q('.np-zoom');if(!z.children.length)z.innerHTML=b('minus','−','aria-label="Zoom out"')+'<output aria-label="Zoom"></output>'+b('plus','+','aria-label="Zoom in"')+b('fit','Fit All','aria-label="Fit All"')+'<a href="/?view=atlas">← Topic Map</a>';z.querySelector('output').textContent=Math.round(v.z*100)+'%'}
 function getColors(){let s=getComputedStyle(document.documentElement),get=(k,d)=>s.getPropertyValue(k).trim()||d;colors={bg:get('--bg-canvas','#f7f4ec'),paper:get('--bg-elevated','#fdfcf9'),surface:get('--bg-surface','#fff'),stroke:get('--border-hairline','#e5dfd2'),border:get('--border-strong','#c8bfa9'),text:get('--ink-primary','#1a1d24'),muted:get('--ink-secondary','#555c6e'),dot:get('--canvas-dot','#d8d1c2'),theorem:get('--thm-border','#3574b8'),definition:get('--accent-vocab','#1d4ed8'),example:get('--ex-border','#c97a57'),remark:get('--rem-border','#247341'),problem:get('--accent-plum','#7a288a'),quiet:get('--ques-border','#2d3342'),amber:get('--abuse-border','#b86e00'),purple:get('--accent-plum','#7a288a'),teal:document.documentElement.dataset.theme==='ink'?'#68d2c3':'#247e79',concept:document.documentElement.dataset.theme==='ink'?'#f0b04c':'#a96d18',wash:[get('--thm-bg','#f1f7fd'),get('--ex-bg','#fdf6f1'),get('--rem-bg','#f2faf5'),get('--bg-subtle','#f1ede2')]};drawMini()}
 function resize(){const box=stage.getBoundingClientRect();let old={w,h};w=Math.round(box.width);h=Math.round(box.height);dpr=Math.max(1,Math.min(2,devicePixelRatio||1));cv.width=Math.max(1,Math.round(w*dpr));cv.height=Math.max(1,Math.round(h*dpr));cv.style.width=w+'px';cv.style.height=h+'px';mini.width=220;mini.height=146;getColors();if(!old.w)fit(false);schedule()}
 const sc=(x,y)=>[(x-v.x)*v.z+w/2,(y-v.y)*v.z+h/2],worldAt=(x,y)=>[v.x+(x-w/2)/v.z,v.y+(y-h/2)/v.z];
 const wxRect=(r)=>{const[x,y]=sc(r[0],r[1]);return [x,y,r[2]*v.z,r[3]*v.z]};
 const viewport=()=>[v.x-w/(2*v.z)-170,v.y-h/(2*v.z)-170,w/v.z+340,h/v.z+340];
 function fit(animate=true){const top=w<768?54:106,bottom=w<768?100:78;let z=clamp(Math.min((w-46)/WW,(h-top-bottom)/WH),.019,.13),y=WH/2+(bottom-top)/(2*z);if(animate)animateTo(WW/2,y,z);else v={x:WW/2,y,z}}
 function animateTo(x,y,z){lastMotion=performance.now();if(reduced()){v={x,y,z};schedule();return}anim={start:performance.now(),from:{...v},to:{x,y,z}};schedule()}
 function zoom(z,sx=w/2,sy=h/2){lastMotion=performance.now();z=clamp(z,.018,3.5);const[x,y]=worldAt(sx,sy);v={x:x-(sx-w/2)/z,y:y-(sy-h/2)/z,z};anim=null;schedule()}
 function fly(p,z=1.24,inspect=true){if(!p)return;let shift=inspect&&w>=768?192:0;animateTo(p.x+shift/z,p.y+(inspect&&w<768?h*.20/z:0),z);if(inspect)select(p)}
 function match(p){if(spot==='All')return true;if(p.type!=='statement')return true;return spot==='Theorems'?['theorem','lemma','proposition','corollary'].includes(p.kind):spot==='Definitions'?p.kind==='definition':spot==='Examples'?p.kind==='example':spot==='Problems ★'?['problem','sproblem','dproblem'].includes(p.kind):spot==='Mastered'?isMastered(p):true}
 const isMastered=p=>master.get(p.id)==='understood'||masterCh.has(p.chapter);
 function colorOf(p){return p.type==='source'?colors.teal:['theorem','lemma','proposition','corollary'].includes(p.kind)?colors.theorem:p.kind==='definition'?colors.definition:p.kind==='example'?colors.example:['remark','remark*','moral'].includes(p.kind)?colors.remark:['problem','sproblem','dproblem'].includes(p.kind)?colors.problem:p.kind==='abuse'?colors.amber:colors.quiet}
 function neighborhood(){const f=selected||hovered;trace=traceCone(idx,f,selected?cone:1);if(f?.type==='chapter'){seen=new Set(idx.primary.filter(n=>n.chapter===f.chapter).map(n=>n.i));return}seen=new Set(trace.all);for(const e of idx.adj.get(f?.i)||[])if(e[6]&&layers[e[6]])seen.add(e[0]===f.i?e[1]:e[0])}
 const readingOrder=new Map(ctx.catalog.chapters.map((c,i)=>[c.n,i])),chapterMeta=new Map(ctx.catalog.chapters.map(c=>[c.n,c]));
 const shortChapter=n=>n==null?'':n<95?'Ch. '+n:chapterDisplay(chapterMeta.get(n)||{n,title:idx.plates.get(n)?.title}).split(' · ')[0];
 function rank(p){return p===selected?0:p===hovered||trace.direct.has(p.i)?1:p.landmark?2:3}
 function priority(a,b){return rank(a)-rank(b)||((b.inMath+b.outMath)-(a.inMath+a.outMath))||a.chapter-b.chapter||a.i-b.i}
 function isRelevant(p){return !(selected||hovered)||seen.has(p.i)}
 function opacity(p){return match(p)&&isRelevant(p)?1:.14}
 function roundPath(c,x,y,w0,h0,r=4){c.beginPath();c.roundRect?c.roundRect(x,y,w0,h0,Math.min(r,w0/2,h0/2)):c.rect(x,y,w0,h0)}
 const crisp=(n)=>Math.round(n)+.5;
 const textCache=new Map();
 function boxText(text,x,y,maxW,size=11,align='left',paint=colors.text){const font='600 '+Math.round(size*2)/2+'px "IBM Plex Sans",system-ui,sans-serif';cx.font=font;let t=String(text),mw=Math.floor(maxW/3)*3,k=font+'|'+mw+'|'+t,q=textCache.get(k);if(q===undefined){q=t;if(cx.measureText(t).width>mw){let lo=0,hi=t.length;while(lo<hi){let m=Math.ceil((lo+hi)/2);if(cx.measureText(t.slice(0,m)+'…').width<=mw)lo=m;else hi=m-1}q=t.slice(0,lo)+'…'}if(textCache.size>7000)textCache.clear();textCache.set(k,q)}cx.fillStyle=paint;cx.textAlign=align;cx.textBaseline='middle';cx.fillText(q,x,y);cx.textAlign='left'}
 function drawTerritories(view,lod,grid){
  const paintedLabels=[],suppressed=[],compact=lod===0&&w<768;activeCallouts=[];
  const rects=lod===0?layout.domains.map(d=>({owner:d.id,rect:wxRect(d.rect)})):[],allTerr=compact?[...rects,...layout.auxiliary.map(d=>({owner:d.title,rect:wxRect(d.rect)}))]:rects;
  const chapterRects=compact?layout.chapters.map(ch=>({owner:ch.domain>=0?layout.domains[ch.domain]?.id:layout.auxiliary[-3-ch.domain]?.title,rect:wxRect(ch.rect)})):[];
  const hitsDomain=r=>rects.filter(q=>rectIntersects(r,q.rect)).map(q=>q.owner);
  const clearCompact=(owner,r,ownPlates=false)=>r[0]>=2&&r[1]>=0&&r[0]+r[2]<=w-2&&r[1]+r[3]<=h&&!allTerr.some(q=>q.owner!==owner&&rectIntersects(r,q.rect))&&!chapterRects.some(q=>(!ownPlates||q.owner!==owner)&&rectIntersects(r,q.rect));
  // Only mobile LOD0 labels are priority-culled; the actual territory fills/dots all remain.
  const order=[...layout.domains.entries()];if(compact)order.sort((a,b)=>Number(b[1].entry)-Number(a[1].entry)||b[1].rect[2]*b[1].rect[3]-a[1].rect[2]*a[1].rect[3]||a[0]-b[0]);
  for(const [i,d] of order){if(!rectIntersects(d.rect,view))continue;let [x,y,W,H]=wxRect(d.rect);cx.globalAlpha=selected||hovered?.id?.length ? .38 : .88;cx.fillStyle=colors.wash[i%4];roundPath(cx,x,y,W,H,Math.max(2,11*v.z));cx.fill();cx.globalAlpha=.9;cx.strokeStyle=colors.border;cx.lineWidth=1;cx.stroke();cx.globalAlpha=1;let nm=shortDomain[d.id]||d.title;const font=lod===0?(compact?9.5:11):lod===1?13:15,pillH=compact?14:16;let ty=y-7;if(!compact&&ty<20)ty=y+7;
   cx.font='600 '+font+'px "IBM Plex Sans",system-ui,sans-serif';let tw=cx.measureText(nm).width+10,midX=x+W/2,r=[midX-tw/2,ty-pillH/2,tw,pillH],leader=null;
   let ok=compact?(clearCompact(d.id,r,true)&&grid.reserve(r)):grid.reserve(r);
   // Neon mobile entry callout: original above position first, then the exact
   // elevated gutter placement. Reserve the leader strip too, so subsequently
   // drawn mobile labels cannot cross it.
   if(compact&&!ok&&d.entry){
    const blockerTop=Math.min(Infinity,...paintedLabels.filter(q=>rectIntersects(r,q.rect)).map(q=>q.rect[1])),top=Math.min(y-pillH-24,blockerTop-pillH-6);
    const callout=[clamp(midX-tw/2,6,w-tw-6),top,tw,pillH],stem=[midX-1,top+pillH,2,y-(top+pillH)];
    const clear=top>=64&&callout[0]>=6&&callout[0]+tw<=w-6&&allTerr.every(q=>!rectIntersects(callout,q.rect))&&chapterRects.every(q=>!rectIntersects(callout,q.rect))&&paintedLabels.every(q=>!rectIntersects(stem,q.rect));
    if(clear&&grid.reserve(callout)){r=callout;leader=stem;ok=true;grid.add(stem);activeCallouts.push({owner:d.id,rect:r});cx.strokeStyle=document.documentElement.dataset.theme==='ink'?'rgba(196, 139, 212, 0.65)':'rgba(122, 40, 138, 0.55)';cx.fillStyle=cx.strokeStyle;cx.lineWidth=1;cx.beginPath();cx.moveTo(crisp(midX),stem[1]);cx.lineTo(crisp(midX),y);cx.stroke();cx.beginPath();cx.arc(midX,y,2,0,Math.PI*2);cx.fill()}
   }
   if(ok){paintedLabels.push({owner:d.id,rect:r,text:nm,...(leader?{leader}:{} )});roundPath(cx,...r,3);cx.fillStyle=colors.paper;cx.fill();cx.strokeStyle=colors.stroke;cx.stroke();boxText(nm,r[0]+r[2]/2,r[1]+r[3]/2,tw,font,'center',colors.text)}else if(compact)suppressed.push({owner:d.id,rect:r,reason:'mobile label collision'});
  }
  for(const d of layout.auxiliary){if(!rectIntersects(d.rect,view))continue;let [x,y,W,H]=wxRect(d.rect);cx.fillStyle=colors.paper;cx.globalAlpha=.72;roundPath(cx,x,y,W,H,3);cx.fill();cx.globalAlpha=1;cx.strokeStyle=colors.border;cx.setLineDash([4,3]);cx.stroke();cx.setLineDash([]);let nm=d.title;const font=lod===0?10.5:13;
   if(nm.startsWith('Probability (Part XI')){
    if(compact){
     const title='Probability (Ch. 40-42)',font=9.5;cx.font='600 '+font+'px "IBM Plex Sans",system-ui,sans-serif';const labelW=cx.measureText(title).width+8,left=clamp(x+W/2-labelW/2,4,w-labelW-4),above=[left,y-16,labelW,14],below=[left,y+H+2,labelW,14];
     const r=[above,below].find(q=>clearCompact(nm,q)&&grid.reserve(q));
     if(r){paintedLabels.push({owner:nm,rect:r,text:title});roundPath(cx,...r,3);cx.fillStyle=colors.paper;cx.fill();cx.strokeStyle=colors.stroke;cx.stroke();boxText(title,r[0]+r[2]/2,r[1]+r[3]/2,r[2]-2,font,'center')}
     else suppressed.push({owner:nm,above,below,reason:'compact mobile supplemental label collision',aboveHits:hitsDomain(above),belowHits:hitsDomain(below)});
    }else{
     const labelW=Math.max(150,Math.min(200,W));let left=Math.min(x+W-labelW,w-labelW-3),top=y-39,r=[left,top,labelW,36];
     if(lod===0&&hitsDomain(r).length){top=y+H+3;left=clamp(x+W/2-labelW/2,4,w-labelW-4);r=[left,top,labelW,36]}
     paintedLabels.push({owner:nm,rect:r});roundPath(cx,...r,4);cx.fillStyle=colors.paper;cx.fill();cx.strokeStyle=colors.stroke;cx.stroke();boxText('Probability (Part XI ·',left+labelW/2,top+7,labelW-6,10.5,'center');boxText('Ch. 40–42)',left+labelW/2,top+18,labelW-6,10.5,'center');boxText('Not mapped in digraph.tex',left+labelW/2,top+29,labelW-6,9,'center',colors.muted)
    }
   }else{
    const labelW=lod===0?150:180,labelH=lod===0?14:20;let left=x+2,top=y+1;const r0=[left,top,labelW,labelH];
    const clear=!layout.chapters.some(ch=>ch.domain===-4&&rectIntersects(wxRect(ch.rect),r0));if(!clear){top=y+H+2;left=Math.max(2,Math.min(x,w-labelW-2))}
    const r=[left,top,labelW,labelH],ok=!compact||(clearCompact(nm,r)&&grid.reserve(r));
    if(ok){paintedLabels.push({owner:nm,rect:r});roundPath(cx,...r,3);cx.fillStyle=colors.paper;cx.fill();cx.strokeStyle=colors.stroke;cx.stroke();boxText(nm,left+labelW/2,top+labelH/2,labelW-4,font,'center');if(lod>=1&&H>25)boxText(d.subtitle,x+7,y+labelH+10,W-15,10,'left',colors.muted)}
    else suppressed.push({owner:nm,rect:r,reason:'mobile label collision'})
   }
  }
  if(!anim){activeCallouts=lod===0?paintedLabels:[];root.dataset.panoramaTerritoryLabels=JSON.stringify(paintedLabels);root.dataset.panoramaTerritoryLabelsSuppressed=JSON.stringify(suppressed);root.dataset.panoramaTerritoryCamera=JSON.stringify({x:v.x,y:v.y,z:v.z,w,h});}
 }
 function drawChapters(view,lod,grid){const rects=new Path2D(),visible=[];for(const ch of layout.chapters){if(!rectIntersects(ch.rect,view))continue;let[x,y,W,H]=wxRect(ch.rect);rects.roundRect?rects.roundRect(x,y,W,H,Math.min(W/2,H/2,Math.max(1,3*v.z))):rects.rect(x,y,W,H);if(lod>=1)visible.push([ch,x,y,W,H])}
  cx.fillStyle=colors.surface;cx.globalAlpha=.62;cx.fill(rects);cx.strokeStyle=colors.stroke;cx.lineWidth=.75;cx.stroke(rects);cx.globalAlpha=1;
  for(const[ch,x,y,W,H]of visible){let t=ch.n<95?'Ch. '+ch.n+' · '+ch.title:ch.title;if(ch.n===0)t='Ch. 0 · Overview · 0 statements';let rw=Math.min(W-5,185);if(rw>25&&grid.reserve([x+3,y+3,rw,14]))boxText(t,x+5,y+10,rw,Math.min(13,10+v.z*2),'left',colors.text)}
 }
 function drawEdges(view,lod){
  const f=selected||hovered,macro=lod<=1&&!f,ink=document.documentElement.dataset.theme==='ink';
  const batches=new Map();let appendix=0;
  function batch(color,alpha,width,dash=false){
   const key=[color,alpha,width,+dash].join('/');
   if(!batches.has(key))batches.set(key,{color,alpha,width,dash,path:new Path2D()});
   return batches.get(key).path
  }
  if(macro && layers[0])for(const {from,to,k} of geo.rivers){
   const [x,y]=sc(...from.centroid),[X,Y]=sc(...to.centroid),dx=X-x,dy=Y-y,len=Math.hypot(dx,dy)||1;
   const [ox,oy]=sc(WW/2,WH/2),mx=(x+X)/2,my=(y+Y)/2;
   const off=Math.min(240,len*.16)*((mx-ox)*(-dy)+(my-oy)*dx>=0?1:-1)/len;
   const path=batch(colors.purple,overDomain?(from===overDomain||to===overDomain? .85:.06):ink?.34:.24,clamp(1.1+Math.log2(k)*.75,1.1,3.6));
   path.moveTo(x,y);path.quadraticCurveTo(mx-dy*off,my+dx*off,X,Y)
  }
  for(const {a,b,e,r,layer,river} of idx.edges){
   const high=trace.arcs.get(e);
   if((!high&&!layers[layer])||(macro&&river)||!rectIntersects(r,view))continue;
   if(layer===3)appendix++;
   const tone=layer===3||layer===1?colors.concept:layer===2?colors.teal:high===-1?(ink?'#63d4c5':'#1e7088'):high===1?(ink?'#d992f5':'#7a288a'):colors.purple;
   const path=batch(tone,high?.96:f?.07:lod===0?.10:.28,high?2:lod<2?.9:1.2,layer===3||layer===1);
   const [x,y]=sc(a.x,a.y),[X,Y]=sc(b.x,b.y),[u,t]=sc(e[2],e[3]),[U,T]=sc(e[4],e[5]);
   path.moveTo(x,y);path.bezierCurveTo(u,t,U,T,X,Y);
   if(high&&Math.hypot(X-x,Y-y)>18){
    const mx=(x+3*u+3*U+X)/8,my=(y+3*t+3*T+Y)/8,ang=Math.atan2(T+Y-y-t,U+X-x-u);
    path.moveTo(mx-6*Math.cos(ang-.62),my-6*Math.sin(ang-.62));path.lineTo(mx,my);path.lineTo(mx-6*Math.cos(ang+.62),my-6*Math.sin(ang+.62))
   }
  }
  root.dataset.appendixArcs=appendix;
  for(const {path,width,dash,color,alpha} of [...batches.values()].sort((a,b)=>a.alpha-b.alpha)){
   cx.strokeStyle=color;cx.globalAlpha=alpha;cx.lineWidth=width;cx.setLineDash(dash?[5,4]:[]);cx.stroke(path)
  }
  cx.setLineDash([]);cx.globalAlpha=1
 }
 function drawStudy(grid,lod){
  resumeRect=null;
  if(!study)return;
  for(const ch of layout.chapters){
   if(!masterCh.has(ch.n)&&!readingCh.has(ch.n)&&ch.n!==lastCh)continue;
   const [x,y,W,H]=wxRect(ch.rect);
   if(masterCh.has(ch.n)){cx.fillStyle=colors.remark;cx.globalAlpha=.15;cx.fillRect(x,y,W,H);cx.globalAlpha=1}
   if(readingCh.has(ch.n)||ch.n===lastCh){cx.lineWidth=1.6;cx.strokeStyle=colors.concept;cx.strokeRect(x,y,W,H)}
   if(ch.n===lastCh&&x+W>0&&y+H>0&&x<w&&y<h){
    const r=[clamp(x+W/2-25,4,w-54),clamp(y+H-9,58,h-90),50,17];
    if(!grid.reserve(r))continue;
    resumeRect=r;roundPath(cx,...r,7);cx.fillStyle=colors.paper;cx.fill();cx.stroke();
    boxText('Reading',r[0]+25,r[1]+8,46,10,'center',colors.concept)
   }
  }
 }
 function drawMarks(lod,grid){
  const labels=[];
  if(lod<2)for(const p of geo.landmarks){
   const [x,y]=sc(p.x,p.y);if(x<0||y<0||x>w||y>h)continue;
   cx.save();cx.strokeStyle=cx.fillStyle=colorOf(p);cx.globalAlpha=opacity(p);
   for(const r of [3,5.7]){cx.beginPath();cx.arc(x,y,r,0,Math.PI*2);cx.lineWidth=r===3?1.5:1;cx.stroke()}
   cx.beginPath();cx.arc(x,y,2.2,0,Math.PI*2);cx.fill();cx.restore();
   if(lod!==1)continue;
   const name=nodeName(p).replace(/^(.{25}).{2,}$/,'$1…');cx.font='600 10.5px "IBM Plex Sans",sans-serif';
   const W=Math.ceil(cx.measureText(name).width)+16;
   for(const [dx,dy] of [[10,-10],[-W-10,-10],[-W/2,12],[-W/2,-32]]){
    const r=[x+dx,y+dy,W,20];
    if(r[0]<4||r[0]+W>w-4||r[1]<60||r[1]>h-86||!grid.reserve([r[0]-2,r[1]-2,W+4,24]))continue;
    cx.beginPath();cx.moveTo(x,y);cx.lineTo(r[0]+W/2,r[1]+10);cx.strokeStyle=colorOf(p);cx.stroke();
    roundPath(cx,...r,7);cx.fillStyle=colors.paper;cx.fill();cx.stroke();boxText(name,r[0]+W/2,r[1]+10,W-8,10.5,'center',colors.text);
    labels.push({id:p.id,rect:r});break
   }
  }
  root.dataset.landmarks=JSON.stringify(labels)
 }
 function shape(p,x,y,r){let kind=p.kind;cx.beginPath();if(kind==='definition'){cx.moveTo(x,y-r*1.15);cx.lineTo(x+r*1.15,y);cx.lineTo(x,y+r*1.15);cx.lineTo(x-r*1.15,y);cx.closePath()}else if(['theorem','lemma','proposition','corollary'].includes(kind)){cx.roundRect?cx.roundRect(x-r*1.35,y-r*.8,r*2.7,r*1.6,r*.7):cx.rect(x-r,y-r,r*2,r*2)}else cx.arc(x,y,r,0,Math.PI*2);cx.fill()}
 function drawPoints(points,lod){const groups=new Map(),rings=new Map(),glints=new Path2D(),moralRings=new Path2D();
   for(const p of points){const[x,y]=sc(p.x,p.y);if(x<-20||y<-20||x>w+20||y>h+20)continue;if(lod===3&&cardRects.some(({r})=>x>=r[0]-6&&x<=r[0]+r[2]+6&&y>=r[1]-6&&y<=r[1]+r[3]+6))continue;
    const r=lod===3?3:lod===2?2.4:clamp(p.r*v.z,lod===0?1.2:1.7,lod===0?2.5:5),alpha=opacity(p)*(lod===2?.30:lod===3?.38:1),color=colorOf(p),key=color+'|'+alpha;let path=groups.get(key);if(!path){path=new Path2D();groups.set(key,path)}
    if(p.kind==='definition'){path.moveTo(x,y-r*1.15);path.lineTo(x+r*1.15,y);path.lineTo(x,y+r*1.15);path.lineTo(x-r*1.15,y);path.closePath()}
    else if(['theorem','lemma','proposition','corollary'].includes(p.kind)){path.roundRect?path.roundRect(x-r*1.35,y-r*.8,r*2.7,r*1.6,r*.7):path.rect(x-r,y-r,r*2,r*2)}
    else{path.moveTo(x+r,y);path.arc(x,y,r,0,Math.PI*2);path.closePath()}
    if((p.flags&1)&&lod>0){let rr=Math.max(1,r*.24);glints.moveTo(x+rr,y);glints.arc(x,y,rr,0,Math.PI*2)}
    if(study&&notes.has(p.id)){cx.beginPath();cx.arc(x+r+1,y-r-1,2.4,0,Math.PI*2);cx.fillStyle=colors.concept;cx.fill()}
    const state=study&&master.get(p.id);
    if((p.flags&2)||state==='understood'||state==='review'||selected?.id===p.id){const c=state==='understood'?colors.remark:state==='review'?colors.concept:color,rr=r+Math.max(1,1.5*v.z),k=c+'|'+alpha+'|'+(isMastered(p)?1.5:1);let ring=rings.get(k);if(!ring){ring=new Path2D();rings.set(k,ring)}ring.moveTo(x+rr,y);ring.arc(x,y,rr,0,Math.PI*2)}
   }
   for(const [k,path] of groups){let[color,a]=k.split('|');cx.fillStyle=color;cx.globalAlpha=+a;cx.fill(path)}
   cx.globalAlpha=1;cx.fillStyle=colors.paper;cx.fill(glints);for(const [k,path] of rings){let[color,a,l]=k.split('|');cx.strokeStyle=color;cx.lineWidth=+l;cx.globalAlpha=+a;cx.stroke(path)}cx.globalAlpha=1;
 }
 function miniRect(p){let [x,y]=sc(p.x,p.y),W=164,H=41;return [clamp(x-W/2,3,Math.max(3,w-W-3)),clamp(y-H/2,3,Math.max(3,h-H-3)),W,H]}
 function miniReserve(grid,r){return grid.reserve([r[0]-5,r[1]-5,r[2]+10,r[3]+10])}
 function prioritizedRects(ps,grid){const map=new Map();for(const p of [selected,hovered]){if(!p||p.type!=='statement'||!ps.some(n=>n.id===p.id)||map.has(p.id))continue;let r=miniRect(p),[x,y,W,H]=r;for(let [dx,dy] of [[0,0],[0,H+12],[0,-H-12],[W+12,0],[-W-12,0],[W+12,H+12],[-W-12,H+12]]){let b=[clamp(x+dx,3,Math.max(3,w-W-3)),clamp(y+dy,3,Math.max(3,h-H-3)),W,H];if(miniReserve(grid,b)){map.set(p.id,b);break}}}return map}
 function renderCanvasCard(p,grid,fixed){
  if(tiles.length>=36)return;
  const [sx,sy]=sc(p.x,p.y);if(sx<0||sy<0||sx>w||sy>h)return;
  const r=fixed||miniRect(p);if(!fixed&&!miniReserve(grid,r))return;
  tiles.push({p,r});let [x,y,W,H]=r;cx.globalAlpha=opacity(p);roundPath(cx,...r,5);
  cx.fillStyle=colors.surface;cx.fill();cx.strokeStyle=colors.border;cx.lineWidth=1;cx.stroke();
  cx.fillStyle=colorOf(p);cx.fillRect(x+1,y+3,3,H-6);
  const title=nodeName(p),num=p.number&&!title.includes(p.number)?p.number+' · ':'';
  boxText(num+title,x+9,y+12,W-15,11,'left',colors.text);
  const state=study?['○','◐','●','◉'][Math.max(0,statusCycle.indexOf(master.get(p.id)))]:'';
  boxText([p.inMath?'← '+p.inMath:'',p.outMath?p.outMath+' →':'',state].filter(Boolean).join('   |   ')||shortChapter(p.chapter),x+9,y+29,W-15,10,'left',colors.muted);cx.globalAlpha=1
 }
 function drawSources(view,lod){let a=layout.externalNodes;if(a.length){let xmin=Math.min(...a.map(x=>x[1]))-180,xmax=Math.max(...a.map(x=>x[1]))+180,ymin=Math.min(...a.map(x=>x[2]))-100,ymax=Math.max(...a.map(x=>x[2]))+100;let[x,y,W,H]=wxRect([xmin,ymin,xmax-xmin,ymax-ymin]);cx.fillStyle=colors.paper;cx.globalAlpha=.9;roundPath(cx,x,y,W,H,4);cx.fill();cx.strokeStyle=colors.teal;cx.lineWidth=1;cx.stroke();cx.globalAlpha=1;boxText('BIBLIOGRAPHY · 34 AUTHOR & COMMUNITY SOURCES',x+W/2,y-9,Math.max(W,170),lod===0?10:12,'center',colors.teal)}
  for(const p of idx.sources){if(!rectHit(view,p.x,p.y))continue;const[x,y]=sc(p.x,p.y),W=Math.max(9,Math.min(115,320*v.z)),H=Math.max(7,Math.min(56,125*v.z));cx.globalAlpha=opacity(p);roundPath(cx,x-W/2,y-H/2,W,H,2);cx.fillStyle=colors.paper;cx.fill();cx.strokeStyle=colors.teal;cx.lineWidth=lod===0?.65:1.2;cx.stroke();if(lod>=1)boxText(p.citation||displaySource(p).title,x,y,W-4,10,'center',colors.teal);cx.globalAlpha=1}
 }
 function drawMini(){if(!mini.width||!colors.bg)return;const sx=mini.width/WW,sy=mini.height/WH;mc.clearRect(0,0,mini.width,mini.height);mc.fillStyle=colors.paper;mc.fillRect(0,0,mini.width,mini.height);mc.fillStyle=colors.border;for(const d of layout.domains)mc.fillRect(d.rect[0]*sx,d.rect[1]*sy,d.rect[2]*sx,d.rect[3]*sy);mc.strokeStyle=colors.purple;mc.lineWidth=2;let vx=(v.x-w/(2*v.z))*sx,vy=(v.y-h/(2*v.z))*sy;mc.strokeRect(clamp(vx,2,mini.width-2),clamp(vy,2,mini.height-2),clamp(w/v.z*sx,2,mini.width-4),clamp(h/v.z*sy,2,mini.height-4))}
 function promotionCandidates(ps){let grid=new ScreenGrid(96),out=[],right=w-(selected&&w>=768?394:0);
 for(const p of [...ps].sort(priority)){if(out.length>=12)break;let [x,y]=sc(p.x,p.y),W=280,H=p===selected?260:215,r=[clamp(x-W/2,5,Math.max(5,right-W-5)),clamp(y-H/2,62,Math.max(62,h-H-84)),W,H];if(x<-5||y<-5||x>w+5||y>h+5)continue;
 if(!grid.reserve([r[0]-7,r[1]-7,W+14,H+14]))continue;out.push({p,r})}return out}
 function clearPromotions(){for(const el of promoted.values())el.remove();promoted.clear();promotion.replaceChildren()}
 function renderPromotions(ps,lod){if(lod!==3){if(promoted.size)clearPromotions();return}if(!deepIx){getDeep().then(schedule);return}let candidates=cardRects,want=new Set(candidates.map(a=>a.p.id));for(const[id,el]of promoted)if(!want.has(id)){el.remove();promoted.delete(id)}
 let moving=!!anim||!!drag||performance.now()-lastMotion<85,mounted=0;for(const {p,r} of candidates){let el=promoted.get(p.id);if(!el){if((moving||mounted>=3)&&p.id!==selected?.id){clearTimeout(promoteTimer);promoteTimer=setTimeout(schedule,90);continue}mounted++;const n=deepIx.stm[p.id],t=document.createElement('template');t.innerHTML=rich(n?.mathmlSnippetHtml||'');normalizeBibText(t.content,deepIx.sources);formatProse(t.content);el=document.createElement('article');el.className='np-promoted';el.dataset.node=p.id;el.setAttribute('aria-label',nodeName(p));el.innerHTML='<header><b>'+esc((KINDS[p.kind]||p.kind)+' '+(p.number||''))+'</b><span>'+esc(shortChapter(p.chapter))+'</span></header><div class="np-promoted-body">'+t.innerHTML+'</div><footer><a href="'+esc(ctx.chapterURL(p.chapter,p.anchor))+'">Read ↗</a><a href="/?lens=web&seed='+encodeURIComponent(p.id)+'">Web</a>'+b('pin:'+p.id,'Pin')+b('inspect:'+p.id,'Inspect')+'</footer>';promotion.append(el);promoted.set(p.id,el)}
 Object.assign(el.style,{width:r[2]+'px',height:r[3]+'px',transform:'translate3d('+r[0]+'px,'+r[1]+'px,0)',opacity:opacity(p)});el.style.setProperty('--np-card-accent',colorOf(p));el.classList.toggle('selected',p===selected);
 const body=el.querySelector('.np-promoted-body');if(!moving)body.classList.toggle('cut',body.scrollHeight>body.clientHeight+1)}
 }
 function draw(t=performance.now()){const drawStart=performance.now();raf=0;if(closed)return;if(anim){const dt=clamp((t-anim.start)/420,0,1),k=1-Math.pow(1-dt,3);v={x:anim.from.x+(anim.to.x-anim.from.x)*k,y:anim.from.y+(anim.to.y-anim.from.y)*k,z:anim.from.z+(anim.to.z-anim.from.z)*k};lastMotion=t;if(dt>=1)anim=null}
 let lod=lodOf(v.z,lastLOD);lastLOD=lod;if(lod===2&&!deepIx&&!deepPromise&&v.z>=.50){getDeep().then(schedule)}let view=viewport(),grid=new ScreenGrid(48),points=idx.tree.query(view).filter(p=>p.type==='statement');
 let fixedCards=lod===2?prioritizedRects(points,grid):new Map();cx.setTransform(dpr,0,0,dpr,0,0);cx.fillStyle=colors.bg;cx.fillRect(0,0,w,h);cx.globalAlpha=1;
 // Cartographic territories, chapter plates, actual bundled citation edges, then semantic nodes.
 drawTerritories(view,lod,grid);drawChapters(view,lod,grid);drawEdges(view,lod);drawStudy(grid,lod);tiles=[];cardRects=lod===3&&deepIx?promotionCandidates(points):[];
 drawPoints(points,lod);
 drawMarks(lod,grid);
 if(lod===2){for(const p of [...points].sort(priority))renderCanvasCard(p,grid,fixedCards.get(p.id))}
 if(selected&&selected.type==='context'){let [x,y]=sc(selected.x,selected.y);cx.fillStyle=colors.purple;cx.beginPath();cx.arc(x,y,5,0,Math.PI*2);cx.fill();cx.strokeStyle=colors.purple;cx.beginPath();cx.arc(x,y,10,0,Math.PI*2);cx.stroke()}
 drawSources(view,lod);renderPromotions(points,lod);drawMini();zoomUI();root.dataset.panoramaLod=String(lod);root.dataset.panoramaZoom=v.z.toFixed(4);root.dataset.panoramaViewX=String(v.x);root.dataset.panoramaViewY=String(v.y);root.dataset.panoramaSpotlight=spot;root.dataset.panoramaVisibleNodes=String(points.length);root.dataset.panoramaPromoted=String(promoted.size);root.dataset.panoramaSelected=selected?.id||'';root.dataset.panoramaNeighbors=[...seen].map(i=>idx.points[i]?.id).filter(Boolean).join('|');
 if(frameCount++===0){root.dataset.panoramaReady='true';root.dataset.panoramaFirstMs=String((performance.now()-begun).toFixed(2));root.dataset.panoramaAfterFetchMs=String((performance.now()-fetched).toFixed(2));performance.mark('napkin-panorama-first-frame');}
 root.dataset.panoramaLastDrawMs=(performance.now()-drawStart).toFixed(2);if(anim)schedule()
 }
 function schedule(){if(!raf&&!closed)raf=requestAnimationFrame(draw)}
 function getDeep(){return deepPromise??=Promise.all([ctx.deep(),ctx.sources(),ctx.db.all('externalBookmarks').catch(()=>[])]).then(([g,s,b])=>{deepIx=indexes(g,s,b);graphNodes=g;graphSources=s;return deepIx}).catch(e=>{deepPromise=null;return null})}
 function getN(id){return idx.byId.get(id)||null}
 const readURL=p=>ctx.chapterURL(p.chapter,p.anchor||'');
 function domainAt(x,y){const world=worldAt(x,y);return layout.domains.find(d=>rectHit(d.rect,...world)||activeCallouts.some(a=>a.owner===d.id&&rectHit(a.rect,x,y)))}
 function chooseAt(x,y){const tile=tiles.find(t=>rectHit(t.r,x,y));if(tile)return tile.p;let [X,Y]=worldAt(x,y),rad=clamp(7/v.z,5,90),t=performance.now(),p=idx.tree.nearest(X,Y,rad,p=>p.type==='statement'||p.type==='source');hoverTimes.push(performance.now()-t);if(hoverTimes.length>100)hoverTimes.shift();root.dataset.panoramaHoverMedian=String([...hoverTimes].sort((a,b)=>a-b)[hoverTimes.length>>1]||0);if(!p){let ch=layout.chapters.find(c=>rectHit(c.rect,X,Y));if(ch)return {id:'plate:'+ch.n,x:ch.rect[0]+ch.rect[2]/2,y:ch.rect[1]+ch.rect[3]/2,chapter:ch.n,type:'chapter',title:ch.title,plate:ch}}
 return p}
 function countLinks(p){let inc=(idx.incoming.get(p.i)||[]).filter(e=>e[6]===0),out=(idx.outgoing.get(p.i)||[]).filter(e=>e[6]===0);return {uses:inc.length,used:out.length}}
 function hoverAt(x,y){if(drag||pinch)return;let p=chooseAt(x,y);
  if(!selected&&lastLOD<2&&(lastLOD===0||!p||p.type==='chapter')){
   const domain=domainAt(x,y);
   if(domain){if(overDomain===domain)return;overDomain=domain;hovered=null;neighborhood();hoverBox.hidden=false;hoverBox.textContent=domain.title+' · '+domain.count+' statements · '+(geo.counts.get(domain)||0)+' cross-domain refs';hoverBox.style.left=clamp(x+13,6,w-240)+'px';hoverBox.style.top=clamp(y+12,8,h-78)+'px';schedule();return}
  }
  if(overDomain){overDomain=null;hoverBox.hidden=true;schedule()}
 if(p?.id===hovered?.id)return;hovered=p;if(!selected)neighborhood();if(p&&p.type!=='chapter'){let n=countLinks(p);hoverBox.hidden=false;hoverBox.innerHTML='<b>'+esc(nodeName(p))+'</b>'+(p.chapter!=null?' · '+esc(shortChapter(p.chapter)):'')+'<small>← '+n.uses+' Uses · '+n.used+' Used by →</small>';hoverBox.style.left=clamp(x+13,6,w-230)+'px';hoverBox.style.top=clamp(y+12,8,h-78)+'px'}else hoverBox.hidden=true;schedule()}
 function closeInspector(){selected=null;hovered=null;seen.clear();trace=traceCone(idx,null,1);stage.classList.remove('np-inspector-open');inspector.hidden=true;hoverBox.hidden=true;selectionSeq++;schedule()}
 async function select(p){if(!p){closeInspector();return}selected=p;hovered=null;overDomain=null;openFilters=false;layerUI();stage.classList.remove('np-searching');hoverBox.hidden=true;cone='1';neighborhood();stage.classList.add('np-inspector-open');inspector.hidden=false;let n=countLinks(p);status.textContent=nodeName(p)+(p.chapter!=null?' · '+shortChapter(p.chapter):'')+'; '+n.uses+' references used, '+n.used+' backlinks';
 let token=++selectionSeq;inspector.innerHTML=b('close-inspector','×','class="np-close" aria-label="Close Inspector"')+'<small>Panorama · '+esc(p.type==='source'?'Bibliography':p.type==='chapter'?'Chapter':KINDS[p.kind]||p.kind)+'</small><h2>'+esc(nodeName(p))+'</h2><p>Loading exact source context…</p>';schedule();const ix=await getDeep();if(closed||token!==selectionSeq)return;if(!ix){inspector.querySelector('p').textContent='Source context unavailable. You can still open the book.';return}renderInspector(p,ix);if(p.type==='statement')hydrateInspector(p,ix,token)}
 const fragmentCache=new Map();
 async function hydrateInspector(p,ix,token){try{let data=fragmentCache.get(p.chapter);if(!data){data=fetch('/semantic/ch-'+p.chapter+'.fragment.html').then(r=>{if(!r.ok)throw Error('Missing source fragment');return r.text()});fragmentCache.set(p.chapter,data)}let html=await data;if(closed||token!==selectionSeq)return;const t=document.createElement('template');t.innerHTML=html;const n=ix.stm[p.id],target=(n?.domId||p.anchor);let anchor=t.content.querySelector('#'+CSS.escape(target));if(!anchor)anchor=t.content.querySelector('#'+CSS.escape(p.anchor));const block=anchor?.closest('.statement')||anchor;if(!block)return;const panel=inspector.querySelector('.np-ins-math');if(panel){panel.innerHTML=rich(block.innerHTML);normalizeBibText(panel,ix.sources)}}catch{}}
 const relatedLabs=p=>{const ls=(ctx.labs||[]).filter(l=>l.chapters.includes(Number(p.chapter)));return ls.length?'<section class="related-labs"><h3>Related Labs</h3><div>'+ls.map(l=>'<a href="/labs/'+esc(l.id)+'">'+esc(l.title)+'</a>').join('')+'</div></section>':''};
 function renderInspector(p,ix){if(!selected||selected.id!==p.id)return;const source=ix.sources[p.id],via=ix.stm[p.id],n=via||source;let count=countLinks(p),prefix=b('close-inspector','×','class="np-close" aria-label="Close Inspector"');
 if(p.type==='chapter'){const list=idx.primary.filter(n=>n.chapter===p.chapter),c=idx.plates.get(p.chapter);inspector.innerHTML=prefix+'<small>Chapter · '+list.length+' primary statements</small><h2>'+esc(chapterDisplay({n:p.chapter,title:c.title,kind:'chapter'}))+'</h2><a class="np-main-cta" href="'+ctx.chapterURL(p.chapter)+'">Open in Reader</a>'+relatedLabs(p)+'<section><h3>Statements in reading order</h3>'+list.map(n=>b('inspect:'+n.id,esc(nodeName(n)))).join('')+'</section>';return}
 if(source){inspector.innerHTML=prefix+sourceCard(source,esc,ix.sources)+'<div class="np-ins-actions">'+b('pin:'+p.id,'Pin to My Board')+'</div><details open><summary>Cited by Napkin</summary>'+preferredEdges(ix.incoming[p.id]||[],ix).map(e=>ix.stm[e.from]?b('inspect:'+e.from,esc(nodeLabel(ix.stm[e.from]))):'').join('')+'</details>';return}
 if(!via)return;const t=document.createElement('template');t.innerHTML=rich(via.mathmlSnippetHtml||'');normalizeBibText(t.content,ix.sources);let displayTitle=esc(nodeName(p));if(via.kind==='section'||via.kind==='chapter'){const f=t.content.firstElementChild;if(f){const clone=f.cloneNode(true);clone.querySelectorAll('annotation').forEach(e=>e.remove());const norm=x=>String(x||'').replace(/\s+/g,'').replace(/\u2061/g,'');if(norm(clone.textContent)===norm(via.title)){displayTitle=f.innerHTML;f.remove()}}}let body=t.innerHTML,head=(KINDS[p.kind]||p.kind||'Statement')+(p.number?' '+p.number:''),st=master.get(p.id)||'unseen';let allExt=(ix.outgoing[p.id]||[]).filter(e=>ix.sources[e.to]);if(via.chapterSlug)for(const s of Object.values(ix.sources)){if(s.provenance==='explicit_source'&&(s.citedByChapters||[]).includes(via.chapterSlug)&&!allExt.some(e=>e.to===s.id))allExt.push({to:s.id,relation:'chapter_context'})}
 const describe=e=>e.provenance==='vocab_auto'?'Vocabulary match (auto)':e.relation==='cites_in_proof'?'In proof':e.relation==='cites_in_hint_sol'?'In hint/solution':e.relation==='cites_in_prose'?'In prose':'Explicit reference';
 const list=(name,arr,idfn)=>'<details open><summary>'+esc(name)+' ('+arr.length+')</summary>'+preferredEdges(arr,ix).map(e=>{let to=ix.stm[idfn(e)];return to?'<div class="np-link-item"><small>'+esc(describe(e))+' · '+esc(chapterDisplay({n:chapterN(to),title:to.chapterTitle,kind:'chapter'}))+'</small>'+b('inspect:'+to.id,esc(nodeLabel(to)))+(e.contextQuote?(/\\[A-Za-z]+/.test(e.contextQuote)?'<p>Open the original statement for its full mathematical reference context.</p>':'<p>'+esc(replaceBibTokens(e.contextQuote,ix.sources))+'</p>'):'')+'</div>':''}).join('')+'</details>';
 let uses=(ix.outgoing[p.id]||[]).filter(e=>ix.stm[e.to]&&e.provenance==='explicit_source'),used=(ix.incoming[p.id]||[]).filter(e=>ix.stm[e.from]&&e.provenance==='explicit_source');
 inspector.innerHTML=prefix+'<small>'+esc(head)+' · '+esc(chapterDisplay({n:p.chapter,title:via.chapterTitle,kind:'chapter'}))+'</small><h2>'+displayTitle+'</h2>'+(body?'<div class="np-ins-math">'+body+'</div>':'<div class="np-ins-math" hidden></div>')+'<div class="np-ins-actions"><a href="'+esc(readURL(p))+'">Open in Reader</a><a href="/?lens=web&seed='+encodeURIComponent(p.id)+'">Unfold in Theorem Web</a>'+b('pin:'+p.id,'Pin to My Board')+b('master:'+p.id,'Mastery: '+esc(st))+'</div>'+relatedLabs(p)+'<div class="np-cone" aria-label="Dependency cone">'+[['1','1-hop'],['2','2-hop'],['ancestor','Full DAG']].map(([key,t])=>b('cone:'+key,t,'aria-pressed="'+(cone===key)+'"')).join('')+'</div><small class="np-counts">← '+trace.up.size+' prerequisites · '+trace.down.size+' dependents →</small>'+list('Uses',uses,e=>e.to)+list('Used by',used,e=>e.from)+'<details open><summary>External sources & further reading ('+allExt.length+')</summary>'+allExt.map(e=>{const s=ix.sources[e.to];return '<div class="np-ins-source">'+(e.relation==='chapter_context'?'<small>Chapter further reading</small>':'')+sourceCard(s,esc,ix.sources)+b('pin:'+s.id,'Pin source')+'</div>'}).join('')+'</details>';
 }
 async function pin(id){let p=getN(id);if(!p&&deepIx?.sources[id]){await ctx.pin({sourceId:id,title:deepIx.sources[id].title,kind:'external_source'});return}if(!p)return;if(p.type==='source')await ctx.pin({sourceId:id,title:p.title,kind:'external_source'});else await ctx.pin({statementId:p.id,chapter:p.chapter,anchor:p.anchor,title:nodeName(p)})}
 async function mastery(p){let st=master.get(p.id)||'unseen',next=statusCycle[(statusCycle.indexOf(st)+1)%statusCycle.length];master.set(p.id,next);await ctx.db.set('statementMastery',p.id,{statementId:p.id,status:next,updatedAt:new Date().toISOString()});if(deepIx)renderInspector(p,deepIx);schedule()}
 function legend(){const el=q('.np-legend-popup');el.hidden=!el.hidden;el.innerHTML=b('legend','×','class="np-close" aria-label="Close legend"')+'<h3>Relationship provenance</h3><p class="np-legend-census">'+layout.stats.digraphDomains+' domains · '+layout.stats.numberedChapters+' chapters · '+Number(layout.stats.statementNodes).toLocaleString('en-US')+' statements · '+Number(layout.stats.explicitEdges).toLocaleString('en-US')+' explicit refs + '+layout.stats.supplementalTerritories+' supplemental territories</p><p><span class="np-purple">━━</span> '+geo.totals[0]+' math refs + '+geo.totals[3]+' hints & appendix = '+layout.stats.explicitEdges+' explicit references. Teal points into a selection, plum points out. Arrows follow prerequisite → dependent.</p><p><span class="np-amber">┄┄</span> Amber dashed: '+layout.stats.vocabEdges+' opt-in vocabulary matches — not logical proof dependencies.</p><p><span class="np-teal">···</span> Teal dotted: '+layout.stats.drawnShelfExternalEdges+' author & community shelf links.</p><p>'+layout.stats.inspectorOnlyExternalEdges+' image/inline URL links remain in the Statement Inspector and Sources; total '+layout.stats.externalEdges+' source edges. Probability and Book Framing are supplemental territories, not invented chart domains.</p>'}
 function directory(){const d=q('.np-directory');d.hidden=!d.hidden;if(d.hidden)return;d.innerHTML='<div class="np-dir-panel">'+b('directory','×','class="np-close" aria-label="Close directory"')+'<h2>Statement Directory</h2><p>All '+layout.stats.statementNodes+' statements, '+layout.stats.numberedChapters+' chapters & chart domains in source order.</p><label>Find by chapter, theorem, author <input type="search" class="np-dir-search" aria-label="Search statement directory"></label><div class="np-dir-tabs">'+b('dir:chapters','Chapters')+b('dir:domains','Domains')+b('dir:statements','Statements')+b('dir:sources','Sources')+'</div><div class="np-dir-list"></div></div>';renderDirectory('chapters');d.querySelector('input').focus()}
 function renderDirectory(kind=dirGroup,qry=''){dirGroup=kind;const box=q('.np-dir-list');if(!box)return;const norm=qry.toLowerCase();let pp=kind==='domains'?layout.domains.map(d=>({id:'domain:'+d.id,title:d.title})):kind==='chapters'?layout.chapters.filter(c=>c.n<95||c.count>0).map(c=>({id:'plate:'+c.n,title:chapterDisplay({n:c.n,title:c.title,kind:'chapter'})})):kind==='sources'?idx.sources:idx.primary;directoryList=pp.filter(p=>nodeName(p).toLowerCase().includes(norm)||p.id.toLowerCase().includes(norm));box.innerHTML=directoryList.map(p=>'<div><span>'+esc(nodeName(p))+'</span>'+b('dirjump:'+p.id,'Jump')+(p.id.startsWith('domain:')?'':b('dirinspect:'+p.id,'Inspect'))+'</div>').join('')}
 function entryFrom(id){let p=getN(id);if(p)return p;if(id.startsWith('plate:')){let c=idx.plates.get(+id.slice(6));if(c)return {id,type:'chapter',chapter:c.n,title:c.title,x:c.rect[0]+c.rect[2]/2,y:c.rect[1]+c.rect[3]/2,plate:c}}return null}
 function searchUI(){searchList=searchItems(idx,layout,search.value);results.hidden=!search.value.trim();results.innerHTML=searchList.map((p,i)=>b('result:'+i,'<b>'+esc(nodeName(p))+'</b><small>'+esc(p.type==='source'?'Source · '+(p.authors||''):p.chapter!=null?shortChapter(p.chapter):p.type)+'</small>')).join('')||'<p>No matching mathematical module.</p>'}
 function chooseResult(i){let p=searchList[i];if(p){results.hidden=true;search.blur();fly(p,p.type==='chapter'?.6:1.24)}}
 function focusDomain(d){if(!d)return;root.dataset.panoramaDomainFocus=d.id;animateTo(d.centroid[0],d.centroid[1],.30)}
 function action(a){const k=a.split(':')[0],id=a.slice(k.length+1),p=entryFrom(id);
 if(k==='study'){study=!study;studyTouched=true;studyUI();schedule();return}
 if(k==='search'){stage.classList.toggle('np-searching');openFilters=false;layerUI();if(stage.classList.contains('np-searching'))search.focus();return}
 if(k==='filters'){stage.classList.remove('np-searching');openFilters=!openFilters;layerUI();return}if(k==='spot'){spot=id;layerUI();schedule();return}if(k==='minus')return zoom(v.z/1.35);if(k==='plus')return zoom(v.z*1.35);if(k==='fit'){closeInspector();fit();return}
 if(k==='close-inspector')return closeInspector();if(k==='result')return chooseResult(+id);if(k==='inspect'&&p)return fly(p,1.24);if(k==='pin')return pin(id);if(k==='master'&&p)return mastery(p);if(k==='cone'){cone=id;neighborhood();if(deepIx&&selected)renderInspector(selected,deepIx);schedule();return}
 if(k==='legend')return legend();if(k==='directory')return directory();if(k==='dir')return renderDirectory(id);if(k==='dirjump'||k==='dirinspect'){q('.np-directory').hidden=true;if(id.startsWith('domain:')){let d=layout.domains.find(x=>x.id===id.slice(7));if(d)focusDomain(d);return}if(p)fly(p,p.type==='chapter'?.55:1.24,k==='dirinspect');return}}
 on(stage,'click',e=>{let a=e.target.closest('[data-pan]');if(a)action(a.dataset.pan);else if(!e.target.closest('.np-search,.np-flyout')){results.hidden=true;openFilters=false;stage.classList.remove('np-searching');layerUI()}});
 on(stage,'change',e=>{if(e.target.hasAttribute('data-layer')){layers[+e.target.dataset.layer]=e.target.checked;layerUI();neighborhood();schedule()}});
 on(stage,'input',e=>{if(e.target===search)searchUI();if(e.target.matches('.np-dir-search'))renderDirectory(dirGroup,e.target.value)});
 on(search,'keydown',e=>{if(e.key==='Enter'){e.preventDefault();chooseResult(0)}if(e.key==='Escape'){results.hidden=true;search.blur()}});
 function local(e){let r=cv.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
 on(cv,'wheel',e=>{e.preventDefault();let[x,y]=local(e);if(e.ctrlKey||e.metaKey||(!e.deltaX&&Math.abs(e.deltaY)>60&&!e.shiftKey))zoom(v.z*Math.exp(-e.deltaY*.0024),x,y);else{v.x+=e.deltaX/v.z;v.y+=e.deltaY/v.z;lastMotion=performance.now();schedule()}},{passive:false});
 on(cv,'pointerdown',e=>{if(e.button!==0&&e.button!==1)return;let[x,y]=local(e);pointers.set(e.pointerId,[x,y]);if(pointers.size===2){let [a,b]=[...pointers.values()];pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1]),z:v.z};drag=null;cv.setPointerCapture(e.pointerId);return}drag={id:e.pointerId,sx:x,sy:y,x:v.x,y:v.y,moved:false};anim=null;cv.setPointerCapture(e.pointerId)});
 on(cv,'pointermove',e=>{let[x,y]=local(e);if(pointers.has(e.pointerId))pointers.set(e.pointerId,[x,y]);if(pinch&&pointers.size===2){const[a,b]=[...pointers.values()];zoom(pinch.z*Math.hypot(a[0]-b[0],a[1]-b[1])/Math.max(2,pinch.d),(a[0]+b[0])/2,(a[1]+b[1])/2);return}if(drag?.id===e.pointerId){let dx=x-drag.sx,dy=y-drag.sy;if(Math.hypot(dx,dy)>3)drag.moved=true;v.x=drag.x-dx/v.z;v.y=drag.y-dy/v.z;lastMotion=performance.now();schedule()}else hoverAt(x,y)});
 function up(e){pointers.delete(e.pointerId);if(pinch){pinch=null;drag=null;return}if(drag?.id===e.pointerId){const[x,y]=local(e),was=drag.moved;drag=null;if(!was){if(resumeRect&&rectHit(resumeRect,x,y))return ctx.navigate(ctx.chapterURL(lastCh));if(lastLOD===0&&domainAt(x,y)){closeInspector();focusDomain(domainAt(x,y));return}const callout=activeCallouts.find(q=>rectHit(q.rect,x,y));if(callout){closeInspector();focusDomain(layout.domains.find(d=>d.id===callout.owner))}else select(chooseAt(x,y))}}}
 on(cv,'pointerup',up);on(cv,'pointercancel',e=>{pointers.delete(e.pointerId);drag=null;pinch=null});on(cv,'pointerleave',()=>{if(!drag){hovered=null;overDomain=null;hoverBox.hidden=true;if(!selected)neighborhood();schedule()}});
 on(mini,'click',e=>{let r=mini.getBoundingClientRect();v.x=(e.clientX-r.left)/r.width*WW;v.y=(e.clientY-r.top)/r.height*WH;anim=null;schedule()});
 on(window,'keydown',e=>{if(e.key==='Escape'&&(document.getElementById('edition-dialog')?.open||e.defaultPrevented))return;if(e.target.closest('input,textarea,button,a,select,[contenteditable]'))return;if(e.key==='/'){e.preventDefault();openFilters=false;stage.classList.add('np-searching');layerUI();search.focus()}else if(e.key==='+'||e.key==='=')zoom(v.z*1.35);else if(e.key==='-')zoom(v.z/1.35);else if(e.key==='0')fit();else if(e.key==='Escape'){if(openFilters||stage.classList.contains('np-searching')){openFilters=false;stage.classList.remove('np-searching');layerUI()}else if(!q('.np-directory').hidden)directory();else if(!q('.np-legend-popup').hidden)legend();else if(selected)closeInspector();else ctx.navigate('/?view=atlas')}else if(e.key.startsWith('Arrow')){e.preventDefault();v.x+=({'ArrowLeft':-100,'ArrowRight':100}[e.key]||0)/v.z;v.y+=({'ArrowUp':-100,'ArrowDown':100}[e.key]||0)/v.z;schedule()}});
 RO=new ResizeObserver(resize);RO.observe(stage);const themeObs=new MutationObserver(()=>{getColors();schedule()});themeObs.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});clean.push(()=>themeObs.disconnect(),()=>RO.disconnect());
 ctx.onCleanup(()=>{closed=true;cancelAnimationFrame(raf);clearTimeout(promoteTimer);anim=null;clearPromotions();for(const f of clean)f();root.classList.remove('np-root')});
 layerUI();censusUI();resize();draw();Promise.all(['statementMastery','progress','annotations'].map(k=>ctx.db.all(k).catch(()=>[]))).then(async([m,p,a])=>{
  master=new Map(m.map(s=>[s.statementId,s.status]));masterCh=new Set(p.filter(s=>s.status==='mastered').map(s=>+s.chapterId));
  for(const record of p)if(record.status==='reading')readingCh.add(+record.chapterId);
  if(!studyTouched)study=!!(m.length+p.length+a.length);
  if(a.length){const ix=await getDeep(),ids=new Set(a.flatMap(n=>[n.blockId,n.statementId,n.refId]).filter(Boolean));for(const node of idx.primary)if([node.id,node.anchor,ix?.stm[node.id]?.domId].some(k=>ids.has(k)))notes.add(node.id)}
  studyUI();schedule()
 });
  const params=new URLSearchParams(location.search),target=getN(params.get('node')),chapter=params.has('chapter')&&idx.plates.get(Number(params.get('chapter')));
 if(target)fly(target,.68);else if(chapter){const [x,y,W,H]=chapter.rect;animateTo(x+W/2,y+H/2,.32);root.dataset.chapter=chapter.n}
 const requested=params.get('seed');if(requested){const p=getN(requested);if(p)fly(p,1.24)}
}
