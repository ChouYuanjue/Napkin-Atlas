// Lab thumbnails are intentional mathematical schematics, not screenshots or remote images.
import {el,action} from './reader-paper.js';
import {labSketch} from './lab-sketches.js';
export function mountInlineLabCard(ctx,lab,chapter){
 const section=el('section','nr-lab-embed nr-expandable-lab');section.id='lab-'+lab.id;
 const card=el('header','nr-lab-card'),thumb=labSketch(lab.id,'nr-lab-thumb');
 const copy=el('div','nr-lab-copy');copy.append(el('span','nr-kicker','Interactive lab · '+(lab.bookRef||'')),el('h3','',lab.title),el('p','',lab.tagline||lab.description));card.append(thumb,copy);
 const controls=el('div','nr-lab-ctas'),body=el('div','nr-live-lab');body.hidden=true;let mounted=false,dispose=null,state=null,run=0;
 const play=action('Play Lab Here',async()=>{if(mounted){collapse();return}mounted=true;const id=++run;play.textContent='Collapse Lab';play.setAttribute('aria-label','Collapse Lab');play.title='Collapse Lab';play.setAttribute('aria-expanded','true');section.dataset.expanded='true';body.hidden=false;state=await ctx.db.get('settings','lab:'+lab.id).catch(()=>null);if(!mounted||run!==id)return;dispose=ctx.mountLab(body,lab.id,{mode:'inline',initialState:state,onStateChange:value=>{state=structuredClone(value);ctx.db.set('settings','lab:'+lab.id,state).catch(()=>ctx.toast('Unable to save lab state.'))}})},'▶ Play Lab Here');play.classList.add('nr-lab-play');play.setAttribute('aria-expanded','false');
 function collapse(){mounted=false;run++;if(typeof dispose==='function')dispose();dispose=null;body.replaceChildren();body.hidden=true;delete section.dataset.expanded;play.textContent='▶ Play Lab Here';play.setAttribute('aria-label','Play Lab Here');play.title='Play Lab Here';play.setAttribute('aria-expanded','false')}
 const full=el('a','nr-btn nr-lab-full','Full Screen ↗');full.href='/labs/'+lab.id;full.setAttribute('aria-label','Open full screen laboratory');
 const pin=action('Pin to Napkin',async()=>{const live=structuredClone(dispose?.snapshot?.()??state??await ctx.db.get('settings','lab:'+lab.id).catch(()=>null)??{});return ctx.pin({chapter,anchor:section.id,title:lab.title,labId:lab.id,initialState:live,state:live})});
 controls.append(play,full,pin);section.append(card,controls,body);ctx.onCleanup(()=>{run++;mounted=false;if(typeof dispose==='function')dispose()});return section
}
