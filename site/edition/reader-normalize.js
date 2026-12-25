// The prototype split positions are generated from balanced source arguments, verified
// against the pinned HTML edition by scripts/reader_prototypes.py, never heuristic prose cuts.
export function boundPrototype(ribbon,prefix){
 if(!prefix)return false;
 const units=[];let out='',pending=null;
 function visit(node){if(node.nodeType===1&&node.matches('math,img')){if(pending&&out){out+=' ';units.push(pending)}pending=null;out+='\ufffc';units.push({node,element:true});return}
  if(node.nodeType===3){for(let i=0;i<node.length;i++){const c=node.data[i],pos={node,offset:i+1};if(/\s/.test(c)){if(out)pending=pos;continue}if(pending&&out){out+=' ';units.push(pending)}pending=null;out+=c;units.push(pos)}return}
  for(const child of node.childNodes)visit(child)
 }
 visit(ribbon);if(out===prefix)return true;if(!out.startsWith(prefix)||!units[prefix.length-1])return false;
 const pos=units[prefix.length-1],range=document.createRange();if(pos.element)range.setStartAfter(pos.node);else range.setStart(pos.node,pos.offset);range.setEnd(ribbon,ribbon.childNodes.length);const tail=document.createElement('p');tail.append(range.extractContents());if(tail.firstChild?.nodeType===3)tail.firstChild.data=tail.firstChild.data.trimStart();ribbon.after(tail);return true
}
// All raster figures retain their original caption/attribution links and never
// inherit the inversion of TeX/Asymptote vector diagrams.
export function normalizeRaster(root){
 for(const im of root.querySelectorAll('img[src$=".jpg" i],img[src$=".jpeg" i],img[src$=".png" i]')){
  const old=im.closest('figure'),p=im.closest('p');if(old){old.classList.add('nr-raster');const cap=[...old.querySelectorAll('.illustration-credit')].filter(a=>!a.closest('figcaption'));if(cap.length){let f=old.querySelector('figcaption')||document.createElement('figcaption');for(let a of cap)f.append(a);old.append(f)}continue}
  if(!p||!p.querySelector('.illustration-credit,a[href*="citation-img"]'))continue;
  // Existing figure paragraphs put the raster first, followed only by its caption.
  if(p.firstElementChild!==im||p.querySelectorAll('img').length!==1||p.firstChild!==im&&p.firstChild?.textContent.trim())continue;
  const figure=document.createElement('figure'),caption=document.createElement('figcaption');figure.className='source-figure nr-raster';if(p.id)figure.id=p.id;im.remove();figure.append(im);caption.append(...p.childNodes);figure.append(caption);p.replaceWith(figure)
 }
}


// The pinned source book uses PDF includegraphics images in addition to the
// Asymptote/TeX SVGs. Pandoc emits these as <embed>, which browsers otherwise
// resolve relative to the Reader route and try to open as PDF plug-ins.
// Only the locally generated and source-hash-verified mapping is allowed.
// This runs on template.content, before any node enters the live document.
export function normalizeFigureAssets(content,sourceMap,chapter){
 const doc=content.ownerDocument,occurrences=new Map();
 for(const im of content.querySelectorAll('img[src]')){
  const src=im.getAttribute('src');
  if(src.startsWith('figures/'))im.setAttribute('src','/semantic/'+src);
 }
 const embeds=[...content.querySelectorAll('embed[src]')];
 if(!embeds.length)return;
 if(sourceMap?.schema!==1||!sourceMap.figures)throw Error('Verified source PDF figure map unavailable.');
 for(const embed of embeds){
  const raw=embed.getAttribute('src'),record=Object.hasOwn(sourceMap.figures,raw)?sourceMap.figures[raw]:null;
  if(!record||record.sourcePath!==raw||!Array.isArray(record.chapterIds)||!record.chapterIds.some(n=>Number(n)===Number(chapter))||!/^\/semantic\/figures\/source-pdf-[a-f0-9]+\.svg$/.test(record.src||'')||!(/^[a-f0-9]{64}$/.test(record.sourceSha256||'')&&/^[a-f0-9]{64}$/.test(record.svgSha256||''))||!(Number.isFinite(record.widthPt)&&record.widthPt>0&&Number.isFinite(record.heightPt)&&record.heightPt>0))throw Error('Verified source PDF figure unavailable: '+raw);
  const img=doc.createElement('img');
  for(const attr of ['id','class','style','width','height','alt','title','aria-label','aria-describedby'])if(embed.hasAttribute(attr))img.setAttribute(attr,embed.getAttribute(attr));
  if(!img.hasAttribute('alt'))img.setAttribute('alt',embed.getAttribute('title')||'Book diagram');
  img.setAttribute('loading','lazy');img.dataset.sourcePdf=raw;img.dataset.sourcePath=raw;img.dataset.sourceSha256=record.sourceSha256;img.dataset.svgSha256=record.svgSha256;
  // src is set only after its canonical local URL has been validated.
  img.setAttribute('src',record.src);
  const number=(occurrences.get(raw)||0)+1;occurrences.set(raw,number);
  const stableId='fig-source-pdf-'+chapter+'-'+raw.replace(/[^A-Za-z0-9_-]/g,'-')+(number>1?'-'+number:'');
  const p=embed.parentElement,old=embed.closest('figure');
  if(old){old.classList.add('nr-raster');if(!old.id)old.id=stableId;embed.replaceWith(img);continue}
  // In the pinned source all 12 embeds are initial children of centered
  // paragraphs. Promote that existing image/caption, retaining its original
  // enclosing center and any attribution nodes; never synthesize a caption.
  if(p?.matches('p')&&p.firstElementChild===embed&&p.querySelectorAll('embed,img').length===1&&(!p.firstChild||p.firstChild===embed||!p.firstChild.textContent.trim())){
   const fig=doc.createElement('figure'),cap=doc.createElement('figcaption');fig.className='source-figure nr-raster';fig.id=p.id||stableId;
   embed.remove();fig.append(img);cap.append(...p.childNodes);
   while(cap.firstChild&&(cap.firstChild.nodeType===3&&!cap.firstChild.textContent.trim()||cap.firstChild.nodeType===1&&cap.firstChild.matches('br')))cap.firstChild.remove();
   if(cap.textContent.trim()||cap.childElementCount)fig.append(cap);
   p.replaceWith(fig)
  }else embed.replaceWith(img)
 }
}
