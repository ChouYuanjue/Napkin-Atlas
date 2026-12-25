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
