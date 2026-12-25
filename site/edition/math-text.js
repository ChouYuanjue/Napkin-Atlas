/** Visible mathematical text and sanitized rich math, shared by reading/study surfaces. */
export {rich} from './atlas/deep-model.js';
const binary=new Set(['=','<','>','+','-','−','|','≅','≇','≠','≤','≥','∈','∉','⊂','⊆','→','↦','⇒','⇔','×','⊕','⊗','⋆','∘']);
const opening=new Set(['(','[','{']),closing=new Set([')',']','}']);
function spaceOperator(mo){
 const t=mo.textContent.trim(),form=mo.getAttribute('form');
 if(!binary.has(t)||mo.getAttribute('fence')==='true'||form==='prefix'||form==='postfix')return false;
 if((t==='-'||t==='−')&&form!=='infix'){
  const prev=mo.previousElementSibling,next=mo.nextElementSibling;
  if(!prev||!next||prev.localName==='mo'&&(binary.has(prev.textContent.trim())||opening.has(prev.textContent.trim()))||next.localName==='mo'&&closing.has(next.textContent.trim()))return false
 }
 return true
}
export function plainMathText(nodeOrHtml){
 if(nodeOrHtml==null)return '';
 const tpl=document.createElement('template');
 if(typeof nodeOrHtml==='string')tpl.innerHTML=nodeOrHtml;
 else if(nodeOrHtml.cloneNode)tpl.content.append(nodeOrHtml.cloneNode(true));
 else return String(nodeOrHtml).replace(/\s+/g,' ').trim();
 tpl.content.querySelectorAll('annotation, annotation-xml, script, style').forEach(e=>e.remove());
 for(const mo of tpl.content.querySelectorAll('mo'))if(spaceOperator(mo))mo.textContent=' '+mo.textContent.trim()+' ';
 for(const e of tpl.content.querySelectorAll('p,div,li,dt,dd,td,th,tr,h1,h2,h3,mspace'))e.append(document.createTextNode(' '));
 return tpl.content.textContent.replace(/\s+/g,' ').trim()
}
