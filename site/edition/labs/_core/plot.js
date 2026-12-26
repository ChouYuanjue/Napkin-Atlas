// SVG plots reuse accessible vector views. Canvas helper repaints on DPR/resize/theme.
export {S,plot,line,coords,stroke1,stroke2,stroke3,tint} from '../reader-lab-kit.js';
export function responsiveCanvas(canvas,paint){let stopped=false,frame=0;const draw=()=>{frame=0;if(stopped)return;const dpr=window.devicePixelRatio||1,rect=canvas.getBoundingClientRect(),w=Math.max(1,Math.round(rect.width*dpr)),h=Math.max(1,Math.round(rect.height*dpr));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}const c=canvas.getContext('2d');c.setTransform(dpr,0,0,dpr,0,0);paint(c,rect.width,rect.height,getComputedStyle(document.documentElement))};const update=()=>{if(!frame)frame=requestAnimationFrame(draw)};const ro=new ResizeObserver(update),mo=new MutationObserver(update);ro.observe(canvas);mo.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});update();return{update,dispose(){stopped=true;ro.disconnect();mo.disconnect();cancelAnimationFrame(frame)}}}
export function dragHandle(svg,element,update){element.setAttribute('data-drag','');element.setAttribute('touch-action','none');const move=e=>{const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const m=svg.getScreenCTM();if(m){const q=p.matrixTransform(m.inverse());update(q.x,q.y)}};let id=null;const down=e=>{if(id!==null)return;id=e.pointerId;element.setPointerCapture(id);e.preventDefault();move(e)};const pointer=e=>{if(id===e.pointerId)move(e)};const up=e=>{if(id===e.pointerId)id=null};element.addEventListener('pointerdown',down);element.addEventListener('pointermove',pointer);element.addEventListener('pointerup',up);element.addEventListener('pointercancel',up);return()=>{element.removeEventListener('pointerdown',down);element.removeEventListener('pointermove',pointer);element.removeEventListener('pointerup',up);element.removeEventListener('pointercancel',up)}}

// The final visual contract measures transparent drag targets in rendered CSS pixels.
// Use CTM (not the border box) so viewBox scaling and aspect-ratio fitting are respected.
// Keep declared hit regions if they are already larger, and remeasure after layout/DOM changes.
export function normalizeHitTargets(host){
  const selector='svg circle[fill="transparent"]:is([data-drag],[data-point],[data-pick])';
  if(typeof ResizeObserver!=='function'||typeof MutationObserver!=='function')return()=>{};
  const declared=new WeakMap();let observed=new Set(),frame=0,closed=false;
  function normalize(){
    frame=0;if(closed)return;
    const current=new Set();
    for(const c of host.querySelectorAll(selector)){
      const svg=c.ownerSVGElement;if(svg)current.add(svg);
      const matrix=c.getScreenCTM();if(!matrix)continue;
      const scale=Math.min(Math.hypot(matrix.a,matrix.b),Math.hypot(matrix.c,matrix.d));
      if(!Number.isFinite(scale)||scale<=0)continue;
      const original=Number(c.getAttribute('r'));
      if(!declared.has(c))declared.set(c,Number.isFinite(original)&&original>0?original:0);
      const radius=Math.max(declared.get(c),Math.ceil(22.5/scale));
      if(Number.isFinite(radius)&&Math.abs(radius-original)>1e-7)c.setAttribute('r',String(radius));
    }
    for(const svg of observed)if(!current.has(svg))ro.unobserve(svg);
    for(const svg of current)if(!observed.has(svg))ro.observe(svg);
    observed=current;
  }
  const schedule=()=>{if(!closed&&!frame)frame=requestAnimationFrame(normalize)};
  const ro=new ResizeObserver(schedule),mo=new MutationObserver(schedule);
  ro.observe(host);mo.observe(host,{subtree:true,childList:true});
  normalize();schedule();
  return()=>{if(closed)return;closed=true;ro.disconnect();mo.disconnect();if(frame)cancelAnimationFrame(frame);observed.clear()}
}
