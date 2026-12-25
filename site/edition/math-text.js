/** Visible mathematical text and sanitized rich math, shared by reading/study surfaces. */
export {rich} from './atlas/deep-model.js';
export function plainMathText(nodeOrHtml){
 if(nodeOrHtml==null)return '';
 const tpl=document.createElement('template');
 if(typeof nodeOrHtml==='string')tpl.innerHTML=nodeOrHtml;
 else if(nodeOrHtml.cloneNode)tpl.content.append(nodeOrHtml.cloneNode(true));
 else return String(nodeOrHtml).replace(/\s+/g,' ').trim();
 tpl.content.querySelectorAll('annotation, annotation-xml, script, style').forEach(e=>e.remove());
 return tpl.content.textContent.replace(/\s+/g,' ').trim()
}
