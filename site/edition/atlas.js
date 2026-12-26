import {displaySource,sourceExcerpt} from './url-display.js';
import {BASE,makeBoard,clamp,uid,pathOrder,pathChapters,level,dimensions,center,escapeHTML as esc,chapterRange,safeView,pinToBoard as v1Pin} from './atlas/model.js';
import {rich,sourceCard,sourceURL,indexes,preferredEdges,chapterN,label,pinTrail,pinToBoardV2,domainOf} from './atlas/deep-model.js';
import {chapterDisplay,replaceBibTokens,normalizeBibText} from './source-labels.js';
import {plainMathText} from './math-text.js';
import {boardMenuHTML} from './atlas/board-menu.js?v=neon-v6-1';
export {pinTrail};
const pinToBoard=(ctx,item)=>ctx.deep?pinToBoardV2(ctx,item):v1Pin(ctx,item);
export {pinToBoard};

const svgNS='http://www.w3.org/2000/svg', icons={select:'M4 3l14 9-7 1-3 7z',pan:'M8 12V6a1.4 1.4 0 0 1 2.8 0v5-7a1.4 1.4 0 0 1 2.8 0v7-5a1.4 1.4 0 0 1 2.8 0v6-3a1.4 1.4 0 0 1 2.8 0v5c0 5-2.5 7-6.5 7-2 0-3.5-.8-4.8-2.7l-4.1-5.8a1.5 1.5 0 0 1 2.5-1.5z',ink:'M3 21l1-5L16 4l4 4L8 20z M14 6l4 4',highlight:'M4 17l9-12 6 4-9 12z M3 21h6',note:'M4 3h16v12l-6 6H4z M14 21v-6h6',arrow:'M3 18c9 0 5-12 16-12 M15 2l5 4-5 4',erase:'M3 15L14 4l7 7-10 10H8z M8 10l7 7',lab:'M9 3h6 M10 3v7L4 19a1 1 0 0 0 1 2h14a1 1 0 0 0 1-2l-6-9V3 M7.5 15h9',fit:'M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6',atlas:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15',undo:'M8 4L3 9l5 5 M4 9h9a6 6 0 0 1 0 12',redo:'M16 4l5 5-5 5 M20 9h-9a6 6 0 0 0 0 12',path:'M4 19l6-6-4-4 7-7 M15 2h-3v3 M12 15l8-8 M17 7h3v3',up:'M6 14l6-6 6 6',down:'M6 10l6 6 6-6',minus:'M5 12h14',plus:'M5 12h14 M12 5v14',close:'M5 5l14 14 M19 5L5 19',map:'M3 5l6-2 6 3 6-2v15l-6 2-6-3-6 2z',crown:'M3 7l5 4 4-7 4 7 5-4-2 11H5z',link:'M4 18L18 4 M9 4h9v9'};
const I=(n)=>'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="'+(icons[n]||icons.select)+'"/></svg>';
const btn=(action,title,content='',extra='')=>'<button type="button" data-action="'+action+'" aria-label="'+esc(title)+'" title="'+esc(title)+'" '+extra+'>'+(content||esc(title))+'</button>';
const cssURL=new URL('./atlas.css',import.meta.url).href;
const labArray=ctx=>Array.isArray(ctx.labs)?ctx.labs:Object.values(ctx.labs||{});
const labId=l=>typeof l==='string'?l:l.id||l.labId;
const labTitle=l=>typeof l==='string'?l:l.title||l.name||labId(l);
const labCh=(l,n)=>[].concat(l.chapters??l.chapter??l.chapterIds??[]).some(k=>+k===n);
const paths={};
const htmlText=s=>{const d=document.createElement('span');d.textContent=s;return d.innerHTML;};
function listen(node,type,fn,opts,clean){node.addEventListener(type,fn,opts);clean.push(()=>node.removeEventListener(type,fn,opts));}
function readMarkup(markdown,ctx){
  const safe=esc(markdown||'');return safe.split(/(\$\$[\s\S]*?\$\$|\$[^$\n]*?\$)/g).map(part=>{if(part.startsWith('$')&&part.endsWith('$')){const k=part.startsWith('$$')?2:1;const code=part.slice(k,-k).replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');try{return ctx.math?.(code,k===2)||window.katex?.renderToString(code,{throwOnError:false,displayMode:k===2,trust:false})||part}catch{return part}}return part.replace(/\*\*([^\n*]+)\*\*/g,'<strong>$1</strong>').replace(/\*([^\n*]+)\*/g,'<em>$1</em>').replace(/\n/g,'<br>')}).join('');
}
function drawPath(pts){if(!pts?.length)return ''; if(pts.length===1)return 'M'+pts[0][0]+' '+pts[0][1]+'l.2 .2';return 'M'+pts.map(p=>p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' L');}
export async function mountAtlas(root,ctx){
  if(!document.querySelector('link[data-atlas-css]')){const l=document.createElement('link');l.rel='stylesheet';l.href=cssURL;l.dataset.atlasCss='';document.head.append(l);}
  const graph=await (paths.graph??=fetch(new URL('./atlas/graph.json',import.meta.url)).then(r=>{if(!r.ok)throw Error('Atlas graph unavailable');return r.json()}).catch(e=>{delete paths.graph;throw e}));
  const qp=new URLSearchParams(location.search), chs=ctx.catalog.chapters, byN=new Map(chs.map(c=>[c.n,c])), nodes=new Map(graph.nodes.map(n=>[n.id,n]));
  let clean=[],alive=true;const historyRows=(await ctx.db.all('progress').catch(()=>[]))||[], mastered=new Set(historyRows.filter(r=>r?.status==='mastered').map(r=>Number(r.chapterId)));
  const allLabs=labArray(ctx);const chapters=graph.chapters;
  const on=(t,k,f,o)=>listen(t,k,f,o,clean);ctx.onCleanup?.(()=>{alive=false;clean.splice(0).forEach(f=>f());root.classList.remove('napkin-atlas-root')});
  const jump=u=>ctx.navigate(u);
  if(matchMedia('(max-width:767px)').matches&&!qp.has('view')&&!qp.has('focus')&&!qp.has('path')&&!qp.has('pathTo')&&!qp.has('board')){
    const recent=historyRows.filter(r=>byN.has(+r.chapterId)&&r.status!=='unread').sort((a,b)=>String(b.updatedAt).localeCompare(String(a.updatedAt)))[0];
    const n=recent?+recent.chapterId:1,c=byN.get(n);
    root.innerHTML='<div class="at-home"><div class="at-eyebrow">Evan Chen · Interactive edition</div><h1>An Infinitely Large Napkin</h1><div class="at-continue"><small>'+ (recent?'Continue reading':'Start reading')+'</small><h2>'+esc(c.title)+'</h2><a href="'+esc(ctx.chapterURL(n,recent?.scrollAnchor||''))+'">'+(n<95?'Read chapter '+n+' →':'Continue reading →')+'</a></div><a class="at-mobile-cta" href="/?view=atlas">'+I('atlas')+' Open Topic Map <span>→</span></a><a class="at-full-home" href="/panorama"><strong>Full Napkin</strong><small>All 95 ch · 2,705 nodes</small><span aria-hidden="true">↗</span></a><div class="at-quick-grid"><a href="/labs">⚡ <span>Math Labs (12)</span></a><a href="/?lens=web">⌘ <span>Theorem Web</span></a><a href="/sources">↗ <span>External Sources</span></a><a href="/problems">✓ <span>Problem Bank</span></a></div><label class="at-mobile-path">Trace a path<select><option value="">Choose a destination…</option>'+graph.nodes.map(g=>'<option value="'+g.id+'">'+esc(g.label)+'</option>').join('')+'</select></label><h2>Browse the book</h2>'+ctx.catalog.parts.map(p=>'<details><summary>'+esc(p.roman? p.roman+' · '+p.title:p.title)+'</summary>'+p.chapters.filter(n=>byN.has(n)&&!(n>=201&&n<=223)).map(n=>'<a href="'+ctx.chapterURL(n)+'">'+(n<95?n+'. ':'')+esc(byN.get(n).title)+'</a>').join('')+'</details>').join('')+'</div>';
    on(root,'change',e=>{if(e.target.tagName==='SELECT'&&e.target.value)jump('/?view=atlas&pathTo='+encodeURIComponent(e.target.value))});return;
  }
  root.classList.add('napkin-atlas-root');
  root.innerHTML='<div class="at-orientation" hidden></div><section class="at-stage" aria-label="Infinite Napkin Canvas"><div class="at-field" tabindex="0" role="region" aria-label="Infinite canvas. Arrow keys to pan, plus or minus to zoom."><div class="at-world"><svg class="at-geometry" aria-hidden="true"><defs><marker id="nap-at-head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z"/></marker></defs><g class="at-edges"></g><g class="at-lines"></g><g class="at-ink"></g></svg><div class="at-islands"></div><div class="at-items"></div></div></div><div class="at-board-menu"></div><div class="at-path-control"></div><div class="at-inspector" hidden></div><div class="at-summary" hidden></div><div class="at-legend" aria-label="Map legend"></div><div class="at-tools" aria-label="Canvas tools"></div><div class="at-palette" hidden></div><div class="at-zoom"></div><div class="at-map"></div><div class="at-dialog" hidden></div></section>';
  const $=q=>root.querySelector(q), stage=$('.at-stage'),field=$('.at-field'),world=$('.at-world'),islands=$('.at-islands'),items=$('.at-items'),edges=$('.at-edges'),lineG=$('.at-lines'),inkG=$('.at-ink'),inspector=$('.at-inspector'),summary=$('.at-summary'),ctrl=$('.at-path-control'),dialog=$('.at-dialog');
  const orientation=$('.at-orientation'),legend=$('.at-legend');
  let deepIndex=null,deepPromise=null;
  const getDeep=()=>deepPromise??=(typeof ctx.deep==='function'?Promise.all([ctx.deep(),ctx.sources?.(),ctx.db.all('externalBookmarks').catch(()=>[])]).then(([g,s,b])=>{deepIndex=indexes(g,s,b);return deepIndex}).catch(()=>null):Promise.resolve(null));
  const webLink=(seed,ch)=>seed?('/?lens=web&seed='+encodeURIComponent(seed)):('/?lens=web&chapter='+ch);
  const domainMatch=(n,domain)=>n&&(domainOf(n)===domain.id||domain.chapters.includes(chapterN(n)));
  function appendRelated(domain,version){getDeep().then(ix=>{if(!ix||version!==insVersion||!alive)return;const host=inspector.querySelector('.at-web-inspector');if(!host)return;
    const cross=preferredEdges(ix.ed.filter(e=>e.provenance==='explicit_source'&&e.crossDomain&&ix.stm[e.from]&&ix.stm[e.to]&&(domainMatch(ix.stm[e.from],domain)||domainMatch(ix.stm[e.to],domain))),ix);
    const slugs=new Set(Object.values(ix.stm).filter(n=>domainMatch(n,domain)).map(n=>n.chapterSlug));
    const sourceList=Object.values(ix.sources).filter(s=>s.provenance==='explicit_source'&&s.id?.startsWith('ref:')&&((s.citedByDomains||[]).includes(domain.id)||(s.citedByChapters||[]).some(sl=>slugs.has(sl))));
    host.innerHTML='<details open><summary>Key Cross-Domain Bridges ('+cross.length+')</summary><div class="at-web-list">'+cross.slice(0,5).map(e=>{let a=ix.stm[e.from],b=ix.stm[e.to];return '<div class="at-web-item"><b>'+esc(chapterN(a)<95?'Ch. '+chapterN(a):chapterDisplay({n:chapterN(a),title:a.chapterTitle,kind:'chapter'}))+' '+esc(label(a))+' → '+esc(chapterN(b)<95?'Ch. '+chapterN(b):chapterDisplay({n:chapterN(b),title:b.chapterTitle,kind:'chapter'}))+' '+esc(label(b))+'</b>'+(e.contextQuote?'<p>'+esc(replaceBibTokens(e.contextQuote,ix.sources))+'</p>':'')+'<a href="'+webLink(e.from)+'">Unfold in Theorem Web</a><a href="'+esc(ctx.chapterURL(chapterN(b),b.anchorId||b.domId||b.id))+'">Jump ↗</a></div>'}).join('')+(cross.length?'':'<p>No explicit cross-domain links in this domain.</p>')+'</div></details><details open><summary>Author’s Further Reading ('+sourceList.length+')</summary><div class="at-web-list">'+sourceList.map(s=>'<div class="at-web-item">'+sourceCard(s,esc,ix.sources)+btn('source-pin:'+s.id,'Pin source to Napkin','Pin')+'</div>').join('')+(sourceList.length?'':'<p>No author-cited external works attached to this domain.</p>')+'</div></details>';
  })}
  const pinFragmentCache=new Map();
  const titleKey=value=>plainMathText(value).normalize('NFC').replace(/[\s\u2061\p{P}]+/gu,'');
  async function hydratePin(it,el){let ix=await getDeep();if(!ix||!el.isConnected)return;
    if(it.kind==='external_source'){const n=ix.sources[it.sourceId];if(n)el.innerHTML=sourceCard(n,esc,ix.sources);return}
    const key=it.statementId||it.anchor||'',n=ix.stm[ix.aliases[key]||key]||Object.values(ix.stm).find(a=>chapterN(a)===+it.chapter&&(a.domId===key||a.id===key));if(n?.mathmlSnippetHtml){el.innerHTML=rich(n.mathmlSnippetHtml)}else if(it.snippetHtml){el.innerHTML=rich(it.snippetHtml)}
    // Structural context snippets may consist solely of their own heading. Remove only
    // an exactly matching leading title and show source opening body, never a duplicate.
    const first=el.firstElementChild;
    if((n?.kind==='section'||n?.kind==='chapter')&&first&&titleKey(first)&&titleKey(first)===titleKey(it.title)){
      first.remove();if(!plainMathText(el).trim()){
        const cn=chapterN(n);try{if(!pinFragmentCache.has(cn))pinFragmentCache.set(cn,fetch('/semantic/ch-'+cn+'.fragment.html').then(r=>{if(!r.ok)throw Error('Missing source');return r.text()}));
          const html=await pinFragmentCache.get(cn);if(!el.isConnected)return;const t=document.createElement('template');t.innerHTML=html;
          const hd=[n.domId,n.anchorId,n.id].filter(Boolean).map(id=>t.content.querySelector('#'+CSS.escape(id))).find(Boolean);
          let body=hd?.nextElementSibling;while(body&&!/^H[1-6]$/.test(body.tagName)&&!plainMathText(body).trim())body=body.nextElementSibling;
          if(body&&!/^H[1-6]$/.test(body.tagName))el.innerHTML=rich(body.outerHTML);
        }catch{pinFragmentCache.delete(cn)}
      }
    }
    normalizeBibText(el,ix.sources)
  }
  let bid=qp.get('board')||BASE, board=await ctx.db.get('napkinBoards',bid)||makeBoard(BASE),boards=await ctx.db.all('napkinBoards')||[];bid=board.id;
  let pinFocusRAF=0,sketchMode=false,legendOpen=false,orientationKind='',v={x:0,y:0,z:.4},bounds,selected='',chosen=null,target='',targetN=null,optional=false,skip=true,pathOpen=false,path=[],plen=[],tool='select',color='#26313c',width=3,hideMap=false,space=false,raf=0,lastL=-1,struct='',selectedItem='',pointer=new Map(),act=null,history=[],redo=[],staged=false,persistTimer,saveQueue=Promise.resolve(),needInk=true,needItems=true,renderedItems='',zoomTouch=null,editSticky='',adapterDisposers=[],insVersion=0,disposeGesture=false;
  function snap(){return JSON.parse(JSON.stringify({items:board.items,strokes:board.strokes,connectors:board.connectors}));}
  function hist(){history.push(snap());if(history.length>60)history.shift();redo=[];}
  function undo(re=false){let from=re?redo:history,to=re?history:redo;if(!from.length)return;to.push(snap());Object.assign(board,from.pop());needItems=needInk=true;save();frame();}
  function save(immediate=false){clearTimeout(persistTimer);const write=()=>{board.viewport={...v};board.orientationHeight=orientationKind?44:0;board.updatedAt=Date.now();let record=structuredClone(board);saveQueue=saveQueue.then(()=>ctx.db.set('napkinBoards',record.id,record)).catch(()=>ctx.toast?.('Could not save this napkin. Please export your workspace.'));return saveQueue};if(immediate)return write();persistTimer=setTimeout(write,150)}
  clean.push(()=>{cancelAnimationFrame(raf);cancelAnimationFrame(pinFocusRAF);if(staged)save(true);adapterDisposers.forEach(f=>{try{f()}catch{}})});on(window,'napkin:mathready',()=>{for(const e of items.children)if(e.classList.contains('at-sticky_note'))delete e.dataset.sig;needItems=true;frame()});on(window,'pagehide',()=>{if(staged)save(true)});
  function box(){const r=field.getBoundingClientRect();return {width:r.width,height:r.height,left:r.left,top:r.top}}
  const boundsFor=l=>{const a=graph.nodes.map(n=>{const[x,y]=center(n,l),[w,h]=dimensions(n,l);return [x-w/2,y-h/2,x+w/2,y+h/2]});return [Math.min(...a.map(p=>p[0])),Math.min(...a.map(p=>p[1])),Math.max(...a.map(p=>p[2])),Math.max(...a.map(p=>p[3]))]};
  function fit(){const b=box();if(!b.width)return;if(bid===BASE){const [x,y,X,Y]=boundsFor(0),top=68,bottom=window.innerWidth>=1024?111:73,z=clamp(Math.min((b.width-64)/(X-x),(b.height-top-bottom)/(Y-y)),.15,.99);v={x:(x+X)/2,y:(y+Y)/2+(bottom-top)/(2*z),z}}else{if(!board.items.length&&!board.strokes.length)v={x:0,y:0,z:1};else{let pts=board.items.flatMap(i=>[[i.x,i.y],[i.x+i.w,i.y+i.h]]).concat(board.strokes.flatMap(s=>s.points));let x=Math.min(...pts.map(p=>p[0])),X=Math.max(...pts.map(p=>p[0])),y=Math.min(...pts.map(p=>p[1])),Y=Math.max(...pts.map(p=>p[1]));v={x:(x+X)/2,y:(y+Y)/2,z:clamp(Math.min((b.width-100)/Math.max(X-x,1),(b.height-140)/Math.max(Y-y,1)),.15,1.2)}}}frame()}
  function point(cx,cy){let b=box();return [v.x+(cx-b.left-b.width/2)/v.z,v.y+(cy-b.top-b.height/2)/v.z]}
  function zoom(z,cx,cy){let b=box();cx??=b.left+b.width/2;cy??=b.top+b.height/2;let [x,y]=point(cx,cy),l=level(v.z);z=clamp(z,.15,3);const nl=level(z);if(nl!==l&&bid===BASE){/* fixed source-derived geometry across levels */}v={z,x:x-(cx-b.left-b.width/2)/z,y:y-(cy-b.top-b.height/2)/z};frame();save()}
  function focus(n,z=1){cancelAnimationFrame(pinFocusRAF);const [x,y]=center(n,level(z));v={x,y,z};selected=n.id;frame();save()}
  function focusCards(ids){const cards=board.items.filter(x=>ids.includes(x.id));if(!cards.length)return;const minX=Math.min(...cards.map(x=>x.x)),minY=Math.min(...cards.map(x=>x.y)),maxX=Math.max(...cards.map(x=>x.x+x.w)),maxY=Math.max(...cards.map(x=>x.y+x.h));const it={x:minX,y:minY,w:maxX-minX,h:maxY-minY};
    cancelAnimationFrame(pinFocusRAF);selected='';selectedItem=cards.length===1?cards[0].id:'';needItems=true;
    // Fit the card into the actual clear canvas region between the measured chrome bands,
    // independent of orientation bar, viewport width, or board type.
    const b=box(),visible=q=>[...stage.querySelectorAll(q)].filter(e=>!e.hidden&&e.getClientRects().length&&getComputedStyle(e).display!=='none');
    const top=Math.max(0,...visible('.at-board-menu,.at-path-control').map(e=>e.getBoundingClientRect().bottom-b.top))+14;
    const bottom=Math.min(b.height,...visible('.at-tools,.at-zoom,.at-map,.at-legend,.at-palette').map(e=>e.getBoundingClientRect().top-b.top))-14;
    const z=clamp(Math.min(1.2,(b.width-28)/it.w,Math.max(40,bottom-top)/it.h),.15,1.2),sy=(top+bottom)/2;
    const dst={x:it.x+it.w/2,y:it.y+it.h/2-(sy-b.height/2)/z,z},from={...v},start=performance.now();
    const done=()=>{v=dst;frame();save(true);if(ids.length===1)stage.dataset.focusedPin=ids[0];else stage.dataset.focusedCluster=ids.join(',')};
    if(matchMedia('(prefers-reduced-motion: reduce)').matches){done();return}
    const animate=t=>{if(!alive)return;let u=clamp((t-start)/360,0,1),k=1-Math.pow(1-u,3);v={x:from.x+(dst.x-from.x)*k,y:from.y+(dst.y-from.y)*k,z:from.z+(dst.z-from.z)*k};frame();if(u<1)pinFocusRAF=requestAnimationFrame(animate);else done()};
    pinFocusRAF=requestAnimationFrame(animate);
  }
  function nodeFor(ref){if(nodes.has(ref))return nodes.get(ref);const norm=String(ref||'').replace(/^atlas:/,'');if(nodes.has(norm))return nodes.get(norm);let m=String(ref||'').match(/^(?:(?:ch(?:apter)?[-:]?))?(\d+)(?:-|$)/);if(m)return graph.nodes.find(g=>g.chapters.includes(+m[1]));return graph.nodes.find(g=>g.part===ref||g.label.toLowerCase()===norm.toLowerCase())}
  function setPath(id,n=null){pathOpen=true;target=id;targetN=n;path=target?pathOrder(graph,target,optional):[];plen=pathChapters(graph,path,n,mastered,skip);pathUI();struct='';frame()}
  function pathUI(){ctrl.hidden=!pathOpen;summary.hidden=!target||!pathOpen;if(!pathOpen)return;
    ctrl.innerHTML='<label>Target <select aria-label="Path destination"><option value="">Choose a destination…</option><optgroup label="Domains">'+graph.nodes.map(g=>'<option value="'+g.id+'">'+esc(g.label)+'</option>').join('')+'</optgroup><optgroup label="Chapters">'+chs.filter(c=>c.n<95&&nodeFor(c.n)).map(c=>'<option value="ch-'+c.n+'">'+c.n+'. '+esc(c.title)+'</option>').join('')+'</optgroup></select></label><details class="at-path-options"><summary>Options</summary><label><input type="checkbox" data-path-optional '+(optional?'checked':'')+'> Include optional prerequisites</label><label><input type="checkbox" data-path-skip '+(skip?'checked':'')+'> Skip mastered chapters</label></details>'+btn('close-path','Close path finder',I('close'));
    ctrl.querySelector('select').value=targetN!=null?'ch-'+targetN:target;
    if(target){const total=plen.reduce((a,n)=>a+(chapters[n]?.mins||0),0);summary.innerHTML='<small>Reading path · '+path.length+' domains</small><h3>'+esc(targetN!=null?byN.get(targetN)?.title:nodes.get(target)?.label)+'</h3><p>'+plen.length+' chapters · ~'+total+' min</p><ol>'+plen.map(n=>'<li><a href="'+ctx.chapterURL(n)+'">'+esc(byN.get(n).title)+'</a></li>').join('')+'</ol>'+(plen.length?'<a class="at-primary" href="'+ctx.chapterURL(plen[0])+'">Start Reading Path →</a>':'<p>All chapters on this path are mastered.</p>');}}
  function boardMenu(){const host=$('.at-board-menu');host.innerHTML=boardMenuHTML(boards,bid,false)}
  function orientationUI(force=false){
    const visited=historyRows.some(r=>r?.status&&r.status!=='unread'),last=localStorage.getItem('napkin-last-reader'),recall=force||sessionStorage.getItem('napkin_welcome_recall')==='1';
    let welcome=recall||(!visited&&!last&&localStorage.getItem('napkin_welcome_dismissed')!=='1');
    let resume=!welcome&&last&&sessionStorage.getItem('napkin_resume_dismissed')!=='1';
    if(!matchMedia('(min-width:768px)').matches){welcome=resume=false}
    orientationKind=welcome?'welcome':resume?'resume':'';orientation.hidden=!orientationKind;root.classList.toggle('at-with-orientation',!!orientationKind);
    if(!orientationKind){orientation.innerHTML='';return}
    const close=btn('dismiss-orientation','Dismiss orientation strip','×','class="at-orient-dismiss"');
    if(welcome){orientation.innerHTML='<div class="at-orient-content"><span class="at-orient-book"><strong>An Infinitely Large Napkin</strong> <em>by Evan Chen</em></span><span class="at-orient-desc">· Click any topic to preview & trace prerequisites, or jump in:</span><span class="at-orient-actions"><a href="'+esc(ctx.chapterURL(0))+'">Ch. 0: Sales Pitches</a><a href="'+esc(ctx.chapterURL(1))+'">Ch. 1: Groups</a><a href="/?lens=web">Theorem Web</a><a href="/labs">12 Math Labs</a></span></div>'+close;return}
    let c=ctx.chapterFromSlug?.(new URL(last,location.origin).pathname.split('/').filter(Boolean).at(-1));if(typeof c!=='object'||!c){let m=last.match(/ch-(\d+)/);c=m?byN.get(+m[1]):null}const n=c?.n??c?.chapterNumber;let t=c?((n<95?'Ch. '+n+': ':'')+c.title):'your last chapter';
    const saved=boards.reduce((a,b)=>a+(b.items?.length||0),0);orientation.innerHTML='<div class="at-orient-content"><span>Pick up where you left off:</span><span class="at-orient-actions"><a href="'+esc(last)+'">Continue '+esc(t)+' →</a>'+(saved?'<button data-action="my-board">My Board ('+saved+(saved===1?' item':' items')+')</button>':'')+'</span></div>'+btn('dismiss-orientation','Dismiss resume strip','×','class="at-orient-dismiss"')
  }
  function legendUI(){legend.innerHTML='<button class="at-legend-toggle" type="button" data-action="legend" aria-label="Map legend" aria-expanded="'+legendOpen+'">?</button><div class="at-legend-content"><span><i></i> Required</span><span><i class="optional"></i> Optional</span><span>● Start here</span><span>⚡ Math lab</span><span>Click to inspect · Double-click to read</span></div>';legend.classList.toggle('at-legend-open',legendOpen);legend.hidden=bid!==BASE}
  async function changeBoard(id){await save(true);boards=await ctx.db.all('napkinBoards');let b=await ctx.db.get('napkinBoards',id)||makeBoard();board=b;bid=b.id;try{localStorage.setItem('napkin-active-board',bid)}catch{};history=[];redo=[];selected='';selectedItem='';editSticky='';target='';path=[];pathOpen=false;pathUI();inspector.hidden=true;needInk=needItems=true;struct='';sketchMode=bid!==BASE;setTool('select',true);if(safeView(b.viewport))v={...b.viewport};else fit();boardMenu();legendUI();frame();routeState();}
  function routeState(){const q=new URLSearchParams(location.search);q.set('view',bid===BASE?'atlas':'board');if(bid!==BASE)q.set('board',bid);else q.delete('board');q.delete('pathTo');q.delete('focus');q.delete('pin');q.delete('cluster');historyReplace(q)}
  function historyReplace(q){window.history.replaceState(window.history.state,'',location.pathname+'?'+q)}
  const toolInfo=[['select','Select','V'],['pan','Pan','H'],['ink','Pen','D'],['highlight','Highlighter','M'],['note','Sticky Note','N'],['arrow','Arrow','A'],['erase','Eraser','E']];
  function setTool(t,quiet=false){tool=t;field.dataset.tool=t;if(!quiet&&t!=='select')sketchMode=true;const dock=$('.at-tools');dock.classList.toggle('at-sketch-open',sketchMode);dock.innerHTML=sketchMode?toolInfo.map(([k,label,key])=>btn('tool:'+k,label+' ('+key+')',I(k)+'<span class="at-tool-visible">'+esc(label)+'</span>','aria-pressed="'+(t===k)+'"')).join('')+'<i></i>'+btn('undo','Undo',I('undo'))+btn('redo','Redo',I('redo'))+btn('done-sketch','Done','Done','class="at-sketch-done"'):btn('sketch','Sketch & Pin',I('ink')+'<span>Sketch & Pin</span>')+btn('path','Reading Path',I('path')+'<span>Reading Path</span>')+btn('pick-lab','Drop Math Lab','<strong>⚡</strong><span>Drop Math Lab</span>');const p=$('.at-palette');p.hidden=!sketchMode||!['ink','highlight'].includes(t);if(!p.hidden){p.innerHTML=['#26313c','#2459a9','#b4232c','#247341','#7a288a'].map((c,i)=>btn('color:'+c,['Charcoal','Royal Blue','Crimson','Forest Green','Plum'][i],'<b style="background:'+c+'"></b>','aria-pressed="'+(color===c)+'"')).join('')+'<i></i>'+[2,3,6].map(w=>btn('width:'+w,'Stroke width '+w,'<b style="width:'+w*2+'px;height:'+w*2+'px"></b>','aria-pressed="'+(width===w)+'"')).join('')}}

  function zoomUI(){const z=$('.at-zoom');if(!z.children.length)z.innerHTML=btn('minus','Zoom out',I('minus'))+'<output aria-label="Zoom"></output>'+btn('plus','Zoom in',I('plus'))+btn('fit','Fit to view',I('fit'));z.querySelector('output').textContent=Math.round(v.z*100)+'%'}
  function inspectorFor(n){selected=n.id;chosen=n;inspector.hidden=false;insVersion++;const first=n.chapters.find(k=>!mastered.has(k))??n.chapters[0];
    inspector.innerHTML=btn('close-ins','Close inspector',I('close'),'class="at-x"')+'<small>'+(n.entry?'Entry point':'Domain')+' · Ch. '+chapterRange(n.chapters)+'</small><h2>'+esc(n.label)+'</h2>'+(n.pitch?'<blockquote>'+esc(n.pitch)+'</blockquote>':'')+'<div class="at-buzz">'+n.motif.split(' · ').map(t=>'<span>'+esc(t)+'</span>').join('')+'</div><div class="at-chlinks">'+n.chapters.map(k=>'<div><a href="'+ctx.chapterURL(k)+'"><span>'+String(k).padStart(2,'0')+'</span>'+esc(byN.get(k)?.title)+' <em>↗</em></a><div class="at-chlinks-actions"><small>~'+(chapters[k]?.mins||0)+' min '+(allLabs.some(l=>labCh(l,k))?'· ⚡ Lab':'')+'</small><button type="button" data-blue="'+k+'" aria-label="Inspect sections of Ch. '+k+' · '+esc(byN.get(k)?.title)+'" title="Inspect sections &amp; landmarks">§ Sections</button>'+btn('master:'+k,mastered.has(k)?'Mark unread':'Mark mastered',mastered.has(k)?'✓ Mastered':'○ Master')+' <a class="at-ch-web" href="'+webLink('',k)+'" title="Open Chapter in Theorem Web">⚬ Web</a></div></div>').join('')+'</div><div class="at-web-inspector"><p>Loading source-linked context…</p></div><div class="at-ins-buttons"><a class="at-primary" href="'+ctx.chapterURL(first)+'">Open Chapter</a>'+btn('trace:'+n.id,'Trace Shortest Path Here','Trace Shortest Path Here')+btn('detail:'+n.id,'Zoom to Island','Zoom to Island')+'</div>';appendRelated(n,insVersion);struct='';frame()}
  async function blueprint(k){const my=++insVersion,c=byN.get(k),s=chapters[k]||{},dom=nodeFor(k);inspector.hidden=false;inspector.innerHTML=btn('close-ins','Close chapter blueprint',I('close'),'class="at-x"')+(dom?'<button type="button" class="at-back" data-node="'+esc(dom.id)+'">← '+esc(dom.label)+'</button>':'')+'<small>Chapter blueprint · Ch. '+k+'</small><h2>'+esc(c.title)+'</h2><div class="at-blue"><p>Sections</p>'+s.s.map(([id,t])=>'<div><b>'+esc(t)+'</b><a href="'+ctx.chapterURL(k,id)+'">Read</a>'+btn('pin', 'Pin to Napkin','Pin','data-pin-ch="'+k+'" data-pin-anchor="'+esc(id)+'" data-pin-title="'+esc(t)+'"')+btn('peek:'+k,'Peek section','Peek','data-section-anchor="'+esc(id)+'"')+'</div>').join('')+'<p>Landmarks</p>'+Object.entries(s.m||{}).map(([id,t])=>'<div>'+esc(t)+'<a href="'+ctx.chapterURL(k,id)+'">Read</a>'+btn('pin','Pin to Napkin','Pin','data-pin-ch="'+k+'" data-pin-anchor="'+esc(id)+'" data-pin-title="'+esc(t)+'"')+'</div>').join('')+'<div class="at-blueproto"></div></div><a class="at-primary" href="'+ctx.chapterURL(k)+'">Read chapter →</a>';
    try{const f=await (await fetch('/semantic/ch-'+k+'.fragment.html')).text();if(my!==insVersion||!alive)return;let t=document.createElement('template');t.innerHTML=f;let p=[...t.content.querySelectorAll('p')].find(p=>p.firstElementChild?.tagName==='STRONG'&&p.firstElementChild.textContent.startsWith('Prototypical example'));if(p){p.querySelectorAll('annotation').forEach(v=>v.remove());const ele=inspector.querySelector('.at-blueproto');if(ele)ele.textContent=p.textContent.trim().slice(0,340)}}catch{}}
  async function peek(k,id=''){const my=++insVersion;inspector.hidden=false;inspector.innerHTML=btn('close-ins','Close preview',I('close'),'class="at-x"')+'<button type="button" class="at-back" data-blue="'+k+'">← Ch. '+k+' Sections</button><small>Inline peek · Chapter '+k+'</small><h2>'+esc(byN.get(k)?.title)+'</h2><div class="at-peek">Loading…</div><a class="at-primary" href="'+ctx.chapterURL(k,id)+'">Open Fluid Reader →</a>';try{let r=await fetch('/semantic/ch-'+k+'.fragment.html');if(!r.ok)throw Error();const t=document.createElement('template');t.innerHTML=await r.text();if(my!==insVersion||!alive)return;const out=$('.at-peek');out.replaceChildren();let anchor=id?t.content.querySelector('#'+CSS.escape(id)):null;let start=anchor||t.content.querySelector('h1')||t.content.firstElementChild;for(let i=0;start&&i<6;i++,start=start.nextElementSibling){let clone=start.cloneNode(true);if(i===0&&clone.tagName==='H1')continue;clone.querySelectorAll('img').forEach(im=>{let s=im.getAttribute('src');if(s&&!s.startsWith('/')&&!s.includes(':'))im.src='/semantic/'+s});clone.querySelectorAll('a').forEach(a=>{a.removeAttribute('href')});out.append(clone)}if(deepIndex?.sources)normalizeBibText(out,deepIndex.sources);else getDeep().then(ix=>{if(ix?.sources&&alive&&my===insVersion&&out.isConnected)normalizeBibText(out,ix.sources)})}catch{if(my===insVersion) $('.at-peek').textContent='Open the reader for the complete section.'}}
  function frame(){if(!raf&&alive)raf=requestAnimationFrame(render)}
  function render(){raf=0;if(!alive)return;bounds=box();let b=bounds,l=level(v.z),left=v.x-b.width*.6/v.z,top=v.y-b.height*.6/v.z,right=v.x+b.width*.6/v.z,bottom=v.y+b.height*.6/v.z;
    world.style.transform='translate3d('+(b.width/2-v.x*v.z)+'px,'+(b.height/2-v.y*v.z)+'px,0) scale('+v.z+')';
    field.style.backgroundPosition=(b.width/2-v.x*v.z)+'px '+(b.height/2-v.y*v.z)+'px';field.style.backgroundSize=clamp(26*v.z,10,60)+'px '+clamp(26*v.z,10,60)+'px';
    let vis=bid!==BASE?[]:graph.nodes.filter(n=>{let[x,y]=center(n,l),[w,h]=dimensions(n,l);return x+w/2>left&&x-w/2<right&&y+h/2>top&&y-h/2<bottom});
    const key=l+':'+vis.map(n=>n.id).join(',')+':'+selected+':'+path.join(':');if(key!==struct){struct=key;islands.innerHTML=vis.map(n=>nodeHTML(n,l)).join('');
      edges.innerHTML=bid===BASE?graph.edges.map(([a,b,k,bend])=>{let n=nodes.get(a),m=nodes.get(b);let[x,y]=center(n,l),[X,Y]=center(m,l),[w,h]=dimensions(n,l),[W,H]=dimensions(m,l);let dx=X-x,dy=Y-y,t1=Math.min(w/2/Math.max(.01,Math.abs(dx)),h/2/Math.max(.01,Math.abs(dy))),t2=Math.min(W/2/Math.max(.01,Math.abs(dx)),H/2/Math.max(.01,Math.abs(dy)));let sx=x+dx*t1,sy=y+dy*t1,ex=X-dx*t2,ey=Y-dy*t2,d=Math.hypot(dx,dy);return '<path class="'+k+(path.length?(path.includes(a)&&path.includes(b)&&(k==='required'||optional)?' route':' dim'):(selected?(a===selected||b===selected?' near':' unrelated-edge'):''))+'" d="M'+sx+' '+sy+' Q'+((ex+sx)/2-dy/d*bend)+' '+((ey+sy)/2+dx/d*bend)+' '+ex+' '+ey+'" marker-end="url(#nap-at-head)"/>'}).join(''):'';}
    const show=board.items.filter(i=>i.x+i.w>=left&&i.y+i.h>=top&&i.x<=right&&i.y<=bottom);
    const ik=show.map(i=>i.id).join(':');if(needItems||ik!==renderedItems){renderedItems=ik;renderBoardItems(show);needItems=false}
    for(const el of items.children){let it=board.items.find(i=>i.id===el.dataset.item);if(it)Object.assign(el.style,{transform:'translate('+it.x+'px,'+it.y+'px)',width:it.w+'px',height:it.h+'px'})}
    if(needInk||lastL!==l){renderDrawing(l);needInk=false}
    zoomUI();mapUI(l);lastL=l;
  }
  function nodeHTML(n,l){let[x,y]=center(n,l),[w,h]=dimensions(n,l),pr=n.chapters.filter(k=>mastered.has(k)).length,ls=allLabs.filter(lb=>n.chapters.some(k=>labCh(lb,k)));let styl='left:'+(x-w/2)+'px;top:'+(y-h/2)+'px;width:'+w+'px;height:'+h+'px;--pct:'+pr/n.chapters.length*100+'%;',dim=path.length&&!path.includes(n.id)?' at-dim':'';
    const near=selected&&(n.id===selected||graph.edges.some(([a,b])=>(a===selected&&b===n.id)||(b===selected&&a===n.id)));const cls=dim+(!path.length&&selected&&!near?' at-unrelated':'')+(n.id===selected?' chosen':'');
    const short={'alg-nt-1':'Algebraic NT I','alg-nt-2':'Algebraic NT II','alg-top-1':'Alg. Topology I','alg-top-2':'Alg. Topology II','rep-th':'Rep. Theory','diff-geo':'Differential Geo.','measure-pr':'Measure & Prob.','alg-geo-1':'Algebraic Geo I','grp-classif':'Group Classification'}[n.id]||n.label;
    if(!l)return '<button class="at-island at-overview'+cls+'" style="'+styl+'" data-node="'+n.id+'" aria-label="'+esc(n.label)+', '+n.chapters.length+' chapters"><strong>'+esc(short)+'</strong><div class="at-range">Ch. '+chapterRange(n.chapters)+(ls.length?' · ⚡'+ls.length:'')+(n.entry?' <span>● Start</span>':'')+'</div><i class="at-progress"></i>'+(path.includes(n.id)?'<b class="at-step">'+(path.indexOf(n.id)+1)+'</b>':'')+'</button>';
    return '<section class="at-island at-cluster'+cls+'" style="'+styl+'" data-cluster="'+n.id+'"><button class="at-clustitle" data-node="'+n.id+'">'+esc(short)+' <small>'+pr+'/'+n.chapters.length+'</small></button><div class="at-pills">'+n.chapters.slice(0,3).map(k=>'<button data-ch="'+k+'" data-blue="'+k+'" title="Inspect Sections: '+esc(byN.get(k).title)+'">Ch. '+k+' · '+esc(byN.get(k).title)+'</button><a class="at-web-pill" href="'+webLink('',k)+'" aria-label="Chapter '+k+' Web">⚬ Web</a>').join('')+(n.chapters.length>3?'<button data-node="'+n.id+'">+'+(n.chapters.length-3)+' more</button>':'')+(ls.length?'<a href="/labs/'+esc(labId(ls[0]))+'">⚡ Lab</a>':'')+'</div><i class="at-progress"></i></section>';

  }
  function mapUI(l){const el=$('.at-map');if(hideMap){if(!el.querySelector('[data-action="open-map"]'))el.innerHTML=btn('open-map','Open minimap',I('map'));return}
    const b=box(),bb=bid===BASE?boundsFor(l):[v.x-700,v.y-500,v.x+700,v.y+500];for(const i of board.items){bb[0]=Math.min(bb[0],i.x);bb[1]=Math.min(bb[1],i.y);bb[2]=Math.max(bb[2],i.x+i.w);bb[3]=Math.max(bb[3],i.y+i.h)}
    bb[0]=Math.min(bb[0],v.x-b.width/2/v.z);bb[1]=Math.min(bb[1],v.y-b.height/2/v.z);bb[2]=Math.max(bb[2],v.x+b.width/2/v.z);bb[3]=Math.max(bb[3],v.y+b.height/2/v.z);const [x,y,X,Y]=bb,ww=Math.max(X-x,20),hh=Math.max(Y-y,20);let view=[x-ww*.04,y-hh*.04,ww*1.08,hh*1.08].join(' ');
    if(!el.querySelector('.at-mini'))el.innerHTML='<div><small>Minimap</small>'+btn('hide-map','Collapse minimap',I('down'))+'</div><svg class="at-mini" aria-label="Map overview"></svg>';
    const m=el.querySelector('.at-mini');m.setAttribute('viewBox',view);const w1=b.width/v.z,h1=b.height/v.z;
    if(m.dataset.g!==bid+':'+l+':'+board.items.length){m.dataset.g=bid+':'+l+':'+board.items.length;m.innerHTML=(bid===BASE?graph.nodes.map(n=>{let[x,y]=center(n,l),[w,h]=dimensions(n,l);return '<rect class="at-mini-isle" x="'+(x-w/2)+'" y="'+(y-h/2)+'" width="'+w+'" height="'+h+'"/>'}).join(''):'')+'<rect class="at-viewbox"/>'}let rect=m.querySelector('.at-viewbox');for(const[k,val]of Object.entries({x:v.x-w1/2,y:v.y-h1/2,width:w1,height:h1}))rect.setAttribute(k,val);
  }

  function renderBoardItems(show){
    const wanted=new Set(show.map(i=>i.id));for(const e of [...items.children])if(!wanted.has(e.dataset.item)){e._labDispose?.();e.remove()}
    for(const it of show){let el=[...items.children].find(a=>a.dataset.item===it.id),sig=JSON.stringify([it.kind,it.title,it.text,it.snippet,editSticky===it.id,selectedItem===it.id,it.labId]);
      if(el&&el.dataset.sig===sig)continue;if(!el){el=document.createElement('article');el.dataset.item=it.id;items.append(el)}else{el._labDispose?.();el._labDispose=null}el.dataset.sig=sig;el.className='at-personal '+(selectedItem===it.id?'at-selected ':'')+'at-'+it.kind;
      const hdr='<div class="at-grip" data-grip><small>'+esc(it.kind==='sticky_note'?'Sticky note':it.kind==='lab_widget'?'Interactive lab':it.kind==='external_source'?'External source':'Book pin')+'</small>'+btn('remove:'+it.id,'Remove card',I('close'))+'</div>';
      if(it.kind==='sticky_note'){
        el.innerHTML=hdr+(editSticky===it.id?'<textarea class="at-note-edit" aria-label="Edit sticky note" placeholder="Write a note… Use $…$ for mathematics."></textarea>'+btn('finish-note','Render sticky note','Done'):'<div class="at-note-body" tabindex="0" data-note-edit="'+it.id+'" aria-label="Edit note">'+(readMarkup(it.text,ctx)||'<i>Double-click to write…</i>')+'</div>');if(editSticky===it.id){const t=el.querySelector('textarea');t.value=it.text||'';requestAnimationFrame(()=>t.focus());}
      }else if(it.kind==='lab_widget'){el.innerHTML=hdr+'<strong>'+esc(it.title)+'</strong><div class="at-live-lab"></div>'; const host=el.querySelector('.at-live-lab');try{let dispose=ctx.mountLab?.(host,it.labId,{mode:'canvas',initialState:it.state||{},onStateChange:s=>{it.state=s;save()}});Promise.resolve(dispose).then(f=>{if(typeof f==='function'){if(!host.isConnected)f();else{el._labDispose=f;adapterDisposers.push(f)}}}).catch(()=>{host.textContent='Open this lab in the full view.'})}catch{host.innerHTML='<a href="/labs/'+esc(it.labId)+'">Open lab →</a>'}}
      else if(it.kind==='external_source'){el.innerHTML=hdr+'<div class="at-snippet"><h3>'+esc(displaySource({title:it.title,url:it.externalURL}).title)+'</h3></div>';hydratePin(it,el.querySelector('.at-snippet'))}
      else{el.innerHTML=hdr+'<h3>'+esc(it.title||'Book pin')+'</h3><div class="at-snippet">'+(it.snippetHtml?rich(it.snippetHtml):esc(it.snippet||''))+'</div><a href="'+esc(ctx.chapterURL(it.chapter,it.anchor||''))+'">Open in Reader ↗</a>';hydratePin(it,el.querySelector('.at-snippet'))}
      el.insertAdjacentHTML('beforeend','<button class="at-handle" data-handle="'+it.id+'" aria-label="Connect this card" title="Connect this card"></button><button class="at-resize" title="Resize card" aria-label="Resize card" data-resize="'+it.id+'"></button>');
    }
  }
  function ep(id,l){if(id?.startsWith('@')){let n=nodes.get(id.slice(1));if(n)return center(n,l)}const it=board.items.find(i=>i.id===id);return it?[it.x+it.w/2,it.y+it.h/2]:null}
  function renderDrawing(l){
    let strokes=board.strokes.slice();if(act?.kind==='draw')strokes.push(act.stroke);
    inkG.innerHTML=strokes.map(s=>'<path data-stroke="'+esc(s.id)+'" class="'+(s.tool==='highlight'?'at-marker':'')+'" d="'+drawPath(s.points)+'" vector-effect="none" stroke="'+esc(s.color)+'" stroke-width="'+(s.width*(s.tool==='highlight'?5:1)*(s.pressure||1))+'" />').join('');
    let links=board.connectors.slice();if(act?.kind==='connect')links.push({id:'draft',from:act.from,point:act.to});
    lineG.innerHTML=links.map(c=>{const a=ep(c.from,l),b=c.point||ep(c.to,l);if(!a||!b)return '';let dx=Math.max(45,Math.abs(b[0]-a[0])*.4),dir=b[0]>=a[0]?1:-1;return '<path data-connector="'+esc(c.id)+'" d="M'+a.join(' ')+' C'+(a[0]+dx*dir)+' '+a[1]+' '+(b[0]-dx*dir)+' '+b[1]+' '+b.join(' ')+'" marker-end="url(#nap-at-head)"/>'+(c.label?'<text text-anchor="middle" x="'+(a[0]+b[0])/2+'" y="'+((a[1]+b[1])/2-9)+'">'+esc(c.label)+'</text>':'')}).join('');
  }
  function promptText(title,initial,answer,label='Save'){
    dialog.innerHTML='<form><h3>'+esc(title)+'</h3><input aria-label="'+esc(title)+'" autocomplete="off" maxlength="150"><div>'+btn('close-dialog','Cancel','Cancel')+'<button type="submit" class="at-primary">'+esc(label)+'</button></div></form>';dialog.hidden=false;const t=dialog.querySelector('input');t.value=initial;t.focus();t.select();
    dialog.querySelector('form').onsubmit=e=>{e.preventDefault();dialog.hidden=true;answer(t.value.trim());field.focus({preventScroll:true})};
  }
  function eraseFrom(target){const el=target?.closest?.('[data-stroke],[data-connector]');if(!el)return;const k=el.dataset.stroke?'strokes':'connectors',id=el.dataset.stroke||el.dataset.connector;if(!board[k].some(s=>s.id===id))return;if(act&&!act.changed){hist();act.changed=true}board[k]=board[k].filter(s=>s.id!==id);needInk=true;frame();save()}
  function refUnder(el){const p=el?.closest?.('[data-handle],[data-item],[data-node],[data-cluster]');return p?.dataset.handle||p?.dataset.item||(p?.dataset.node?'@'+p.dataset.node:p?.dataset.cluster?'@'+p.dataset.cluster:null)}
  function addNote(x,y){hist();const it={id:uid(),kind:'sticky_note',text:'',x,y,w:285,h:170};board.items.push(it);editSticky=selectedItem=it.id;setTool('select');needItems=true;frame();save()}
  function addLab(id){const l=allLabs.find(x=>labId(x)===id);if(!l)return;hist();board.items.push({id:uid(),kind:'lab_widget',labId:id,title:labTitle(l),x:v.x-210,y:v.y-170,w:420,h:385,state:{}});dialog.hidden=true;needItems=true;frame();save()}
  function labPicker(){dialog.hidden=false;dialog.innerHTML='<div class="at-picker">'+btn('close-dialog','Close lab picker',I('close'),'class="at-x"')+'<small>My Board</small><h3>Drop a Math Lab</h3><input type="search" class="at-lab-search" aria-label="Search math labs" placeholder="Search 12 Math Labs…"><div>'+allLabs.map(l=>btn('drop:'+labId(l),labTitle(l),'<strong>⚡</strong>'+esc(labTitle(l)),'data-lab-title="'+esc(labTitle(l).toLowerCase())+'"')).join('')+'</div></div>';$('.at-lab-search')?.focus()}
  function closeIns(){insVersion++;inspector.hidden=true;selected='';struct='';frame()}
  function closePath(){pathOpen=false;target='';path=[];pathUI();struct='';frame()}
  function action(a){let [k,...rest]=a.split(':'),id=rest.join(':');switch(k){
    case 'export-board':ctx.exportBackup?.();return;case 'my-board':sketchMode=true;setTool('select',true);$('.at-board-dropdown').open=true;return;case 'legend':legendOpen=!legendOpen;legendUI();return;case 'dismiss-orientation':if(orientationKind==='welcome'){localStorage.setItem('napkin_welcome_dismissed','1');sessionStorage.removeItem('napkin_welcome_recall')}else sessionStorage.setItem('napkin_resume_dismissed','1');orientationUI();fit();return;case 'sketch':sketchMode=true;setTool('select',true);return;case 'done-sketch':sketchMode=false;setTool('select',true);return;case 'pick-lab':return labPicker();case 'tool':if(id==='lab'){labPicker();return}setTool(id);return;
    case 'undo':return undo();case 'redo':return undo(true);case 'color':color=id;return setTool(tool);case 'width':width=+id;return setTool(tool);
    case 'fit':fit();save();return;case 'plus':zoom(v.z*1.35);return;case 'minus':zoom(v.z/1.35);return;case 'open-map':hideMap=false;return frame();case 'hide-map':hideMap=true;return frame();
    case 'source-pin':save(true).then(()=>ctx.pin({sourceId:id,kind:'external_source'}));return;
    case 'path':if(bid!==BASE){changeBoard(BASE).then(()=>setPath('',null))}else setPath(target,targetN);return;
    case 'master':{let k=+id,st=mastered.has(k)?'unread':'mastered';if(st==='mastered')mastered.add(k);else mastered.delete(k);ctx.db.get('progress',String(k)).then(old=>ctx.db.set('progress',String(k),{...old,chapterId:String(k),status:st,updatedAt:new Date().toISOString()}));inspectorFor(chosen);return}case 'trace':return setPath(id);case 'detail':closeIns();focus(nodes.get(id),1.35);return;case 'close-path':return closePath();case 'close-ins':return closeIns();case 'peek':return peek(+id);case 'close-dialog':dialog.hidden=true;return;
    case 'drop':return addLab(id);case 'finish-note':editSticky='';needItems=true;frame();save(true);return;
    case 'remove':hist();board.items=board.items.filter(i=>i.id!==id);board.connectors=board.connectors.filter(c=>c.from!==id&&c.to!==id);needInk=needItems=true;frame();save();return;
  }}
  let suppressClickUntil=0,suppressXY=[-1000,-1000];
  on(stage,'click',e=>{if(e.target.closest('.at-lenses a')){save(true);return}if(performance.now()<suppressClickUntil && Math.hypot(e.clientX-suppressXY[0],e.clientY-suppressXY[1])<5 && !(e.target.closest('[data-action],a,textarea'))){e.preventDefault();return}let blue=e.target.closest('[data-blue]');if(blue){blueprint(+blue.dataset.blue);return}let actEl=e.target.closest('[data-action]');if(actEl){if(actEl.dataset.action==='pin'){save(true).then(()=>ctx.pin({chapter:+actEl.dataset.pinCh,anchor:actEl.dataset.pinAnchor,title:actEl.dataset.pinTitle}));return}if(actEl.hasAttribute('data-section-anchor')){peek(+actEl.dataset.action.split(':')[1],actEl.dataset.sectionAnchor);return}action(actEl.dataset.action);return}
    let peekEl=e.target.closest('[data-peek]');if(peekEl){peek(+peekEl.dataset.peek,peekEl.dataset.anchor);return}
    let card=e.target.closest('[data-node]');if(card){inspectorFor(nodes.get(card.dataset.node));return}
    if(e.target===field){closeIns()}let mini=e.target.closest('.at-mini');if(mini){const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(mini.getScreenCTM().inverse());v.x=p.x;v.y=p.y;frame();save()}
  });
  on(stage,'dblclick',e=>{if(e.target.closest('textarea,input,.at-live-lab'))return;let note=e.target.closest('[data-note-edit]');if(note){hist();editSticky=note.dataset.noteEdit;needItems=true;frame();return}
    let con=e.target.closest('[data-connector]');if(con){const c=board.connectors.find(x=>x.id===con.dataset.connector);if(c)promptText('Connector label',c.label||'',val=>{hist();c.label=val;needInk=true;frame();save()});return}
    let ch=e.target.closest('[data-ch]');if(ch){jump(ctx.chapterURL(+ch.dataset.ch));return}let node=e.target.closest('[data-node]');if(node){const n=nodes.get(node.dataset.node),k=n.chapters.find(k=>!mastered.has(k))??n.chapters[0];save(true).then(()=>jump(ctx.chapterURL(k)))}});
  let hoverTimer,hoverTip;function endHover(){clearTimeout(hoverTimer);hoverTip?.remove();hoverTip=null;edges.querySelectorAll('.at-hover-edge').forEach(e=>e.classList.remove('at-hover-edge'))}
  on(stage,'pointerover',e=>{const el=e.target.closest('.at-overview');if(!el||e.pointerType==='touch'||el.contains(e.relatedTarget))return;endHover();hoverTimer=setTimeout(()=>{if(!alive||!el.isConnected)return;const n=nodes.get(el.dataset.node),r=el.getBoundingClientRect(),vr=stage.getBoundingClientRect();hoverTip=document.createElement('div');hoverTip.className='at-hover-tip';hoverTip.textContent=n.label+' · '+n.chapters.length+' chapters · '+n.chapters.filter(k=>mastered.has(k)).length+' mastered · Click to inspect · Double-click to read';hoverTip.style.left=clamp(r.left-vr.left,6,Math.max(6,vr.width-245))+'px';hoverTip.style.top=clamp(r.bottom-vr.top+6,5,vr.height-32)+'px';stage.append(hoverTip);graph.edges.forEach(([a,b],i)=>{if(a===n.id||b===n.id)edges.children[i]?.classList.add('at-hover-edge')})},350)});
  on(stage,'pointerout',e=>{if(e.target.closest('.at-overview')&&!e.target.closest('.at-overview').contains(e.relatedTarget))endHover()});clean.push(endHover);
  on(stage,'contextmenu',e=>{let n=e.target.closest('[data-node],[data-cluster]');if(n){e.preventDefault();setPath(n.dataset.node||n.dataset.cluster)}});
  on(stage,'input',e=>{if(e.target.matches('.at-lab-search')){const q=e.target.value.trim().toLowerCase();dialog.querySelectorAll('[data-lab-title]').forEach(b=>b.hidden=!b.dataset.labTitle.includes(q));return}if(e.target.matches('.at-note-edit')){const i=board.items.find(v=>v.id===editSticky);if(i){i.text=e.target.value;save()}}});
  on(stage,'change',async e=>{const t=e.target;if(t.matches('.at-board-menu select')){if(t.value==='+'){t.value=bid;promptText('New blank napkin board','',async name=>{if(!name)return;const b=makeBoard(uid(),name);await ctx.db.set('napkinBoards',b.id,b);await changeBoard(b.id)},'Create board')}else await changeBoard(t.value)}
    else if(t.matches('.at-path-control select')){let n=nodeFor(t.value);if(n)setPath(n.id,t.value.startsWith('ch-')?+t.value.slice(3):null);else setPath('')}
    else if(t.hasAttribute('data-path-optional')){optional=t.checked;setPath(target,targetN)}else if(t.hasAttribute('data-path-skip')){skip=t.checked;setPath(target,targetN)}});
  on(field,'wheel',e=>{cancelAnimationFrame(pinFocusRAF);if(e.target.closest('.at-note-body,.at-note-edit,.at-live-lab,.at-tile-scroll'))return;e.preventDefault();let x=e.deltaX,y=e.deltaY;if(e.deltaMode===1){x*=16;y*=16}let isWheel=e.ctrlKey||e.metaKey||(!x&&!e.shiftKey&&(Math.abs(y)>=80||e.deltaMode===1));
    if(isWheel){zoom(v.z*Math.exp(-y*(e.ctrlKey?.012:.0027)),e.clientX,e.clientY)}else{v.x+=(e.shiftKey?y:x)/v.z;v.y+=(e.shiftKey?0:y)/v.z;frame();save()}},{passive:false});
  on(field,'pointerdown',e=>{cancelAnimationFrame(pinFocusRAF);if(e.button!==0&&e.button!==1)return;const t=e.target;pointer.set(e.pointerId,[e.clientX,e.clientY]);
    if(pointer.size===2){let a=[...pointer.values()],cx=(a[0][0]+a[1][0])/2,cy=(a[0][1]+a[1][1])/2;zoomTouch={d:Math.hypot(a[0][0]-a[1][0],a[0][1]-a[1][1]),z:v.z,cx,cy};act=null;field.setPointerCapture(e.pointerId);return}
    let [x,y]=point(e.clientX,e.clientY),kind=null,at=t.closest('[data-item]'),it=at&&board.items.find(i=>i.id===at.dataset.item);
    if(space||e.button===1||tool==='pan')kind='pan';
    else if(tool==='erase'){act={kind:'erase',changed:false};eraseFrom(t);kind='erase'}
    else if(tool==='arrow'||t.closest('[data-handle]')){let ref=refUnder(t);if(!ref)return;act={kind:'connect',from:ref,to:[x,y]};kind='connect'}
    else if(tool==='ink'||tool==='highlight'){act={kind:'draw',stroke:{id:uid(),tool,color,width,pressure:e.pointerType==='pen'?clamp(.55+e.pressure, .55,1.55):1,points:[[x,y]]}};kind='draw';needInk=true}
    else if(tool==='note'){addNote(x,y);suppressXY=[e.clientX,e.clientY];suppressClickUntil=performance.now()+150;return}
    else if(it&&t.closest('[data-resize]')){hist();act={kind:'resize',it,w:it.w,h:it.h};kind='resize'}
    else if(it&&t.closest('[data-grip]')&&!t.closest('button')){hist();act={kind:'move',it,x:it.x,y:it.y};kind='move';selectedItem=it.id}
    else if(t.closest('button,a,input,textarea,select,.at-live-lab,.at-note-body,.at-tile-scroll,[data-ch]'))return;
    else kind='pan';
    if(kind==='pan'){act={kind:'pan',x:v.x,y:v.y}}
    act.sx=e.clientX;act.sy=e.clientY;act.pid=e.pointerId;field.setPointerCapture(e.pointerId);field.classList.add('at-dragging');e.preventDefault();frame();
  });
  on(field,'pointermove',e=>{if(!pointer.has(e.pointerId))return;pointer.set(e.pointerId,[e.clientX,e.clientY]);if(zoomTouch&&pointer.size>=2){const [a,b]=[...pointer.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]),cx=(a[0]+b[0])/2,cy=(a[1]+b[1])/2;zoom(zoomTouch.z*d/Math.max(4,zoomTouch.d),cx,cy);v.x-=(cx-zoomTouch.cx)/v.z;v.y-=(cy-zoomTouch.cy)/v.z;zoomTouch.cx=cx;zoomTouch.cy=cy;frame();return}
    if(!act||act.pid!==e.pointerId)return;let dx=(e.clientX-act.sx)/v.z,dy=(e.clientY-act.sy)/v.z;if(Math.hypot(e.clientX-act.sx,e.clientY-act.sy)>4)act.moved=true;
    if(act.kind==='pan'){v.x=act.x-dx;v.y=act.y-dy}
    if(act.kind==='draw'){const evs=e.getCoalescedEvents?.()||[];for(const ev of(evs.length?evs:[e]))act.stroke.points.push(point(ev.clientX,ev.clientY));needInk=true}
    if(act.kind==='move'){act.it.x=act.x+dx;act.it.y=act.y+dy;needInk=true}
    if(act.kind==='resize'){act.it.w=clamp(act.w+dx,210,1300);act.it.h=clamp(act.h+dy,115,1200);needInk=true}
    if(act.kind==='connect'){act.to=point(e.clientX,e.clientY);needInk=true}
    if(act.kind==='erase'){eraseFrom(document.elementFromPoint(e.clientX,e.clientY))}
    frame();
  });
  function up(e){pointer.delete(e.pointerId);if(zoomTouch){if(pointer.size<2)zoomTouch=null;suppressClickUntil=performance.now()+230;act=null;field.classList.remove('at-dragging');save();return}
    if(!act||act.pid!==e.pointerId)return;
    if(act.kind==='draw'&&act.stroke.points.length){hist();board.strokes.push(act.stroke);needInk=true}
    if(act.kind==='connect'){const a=act.from,b=refUnder(document.elementFromPoint(e.clientX,e.clientY));if(b&&b!==a){hist();board.connectors.push({id:uid(),from:a,to:b,label:''});ctx.toast?.('Connected. Double-click the arrow to label it.')}needInk=true}
    if(act.moved||['connect','draw','erase'].includes(act.kind)){suppressXY=[e.clientX,e.clientY];suppressClickUntil=performance.now()+180;}
    act=null;field.classList.remove('at-dragging');frame();save();
  }
  on(field,'pointerup',up);on(field,'pointercancel',up);
  on(window,'blur',()=>{pointer.clear();space=false;act=null;zoomTouch=null;field.classList.remove('at-dragging')});
  on(window,'keyup',e=>{if(e.code==='Space')space=false});
  on(window,'keydown',e=>{if(!alive||e.isComposing||e.defaultPrevented||e.target.closest('input,textarea,select,[contenteditable="true"]'))return;let k=e.key.toLowerCase();if(e.code==='Space'&&!e.target.closest('button,a')){space=true;e.preventDefault();return}
    if(k==='escape'){if(!dialog.hidden)dialog.hidden=true;else if(!inspector.hidden)closeIns();else closePath();return}
    if(e.metaKey||e.ctrlKey){if(k==='z'){e.preventDefault();undo(e.shiftKey)}return}
    let toolMap={v:'select',h:'pan',d:'ink',m:'highlight',n:'note',a:'arrow',e:'erase'};if(toolMap[k]){setTool(toolMap[k]);return}
    if(['=','+','-','0','arrowleft','arrowright','arrowup','arrowdown'].includes(k)){e.preventDefault();if(k==='='||k==='+')zoom(v.z*1.35);else if(k==='-')zoom(v.z/1.35);else if(k==='0')fit();else{v.x+=({arrowleft:-110,arrowright:110}[k]||0)/v.z;v.y+=({arrowup:-110,arrowdown:110}[k]||0)/v.z;frame()}save()}
  });
  on(window,'napkin-board-updated',async e=>{if(e.detail!==bid)return;const b=await ctx.db.get('napkinBoards',bid);if(b){board=b;needItems=needInk=true;frame()}});
  on(stage,'keydown',e=>{if(e.key==='Enter'&&e.target.hasAttribute('data-note-edit')){hist();editSticky=e.target.dataset.noteEdit;needItems=true;frame()}});
  on(orientation,'click',e=>{const b=e.target.closest('[data-action]');if(b)action(b.dataset.action)});on(window,'napkin:show-orientation',()=>{sessionStorage.setItem('napkin_welcome_recall','1');orientationUI(true);fit()});
  const ro=new ResizeObserver(frame);ro.observe(field);clean.push(()=>ro.disconnect());
  orientationUI();legendUI();if(orientationKind&&!qp.has('focus')&&bid===BASE&&board.orientationHeight!==44)fit();else if(safeView(board.viewport))v={...board.viewport};else fit();
  if(qp.has('x')&&qp.has('y')&&qp.has('z')){const raw={x:+qp.get('x'),y:+qp.get('y'),z:+qp.get('z')};if(safeView(raw))v=raw}
  sketchMode=bid!==BASE;setTool('select',true);boardMenu();if(qp.has('newBoard'))promptText('New blank napkin board','',async name=>{if(!name)return;const b=makeBoard(uid(),name);await ctx.db.set('napkinBoards',b.id,b);await changeBoard(b.id)},'Create board');if(qp.has('focus')){const f=nodeFor(qp.get('focus'));if(f)focus(f,1.25)}
  if(qp.has('pathTo')||qp.has('path')){const val=qp.get('pathTo'),node=nodeFor(val);setPath(node?.id||'',val?.startsWith('ch-')?+val.slice(3):null)}else pathUI();
  try{localStorage.setItem('napkin-active-board',bid)}catch{}staged=true;frame();if(qp.has('pin')||qp.has('cluster'))requestAnimationFrame(()=>{if(alive)focusCards(qp.has('pin')?[qp.get('pin')]:qp.get('cluster').split(','))});
}
