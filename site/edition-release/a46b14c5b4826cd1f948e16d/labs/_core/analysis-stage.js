// Thin stage for the analysis experiments. Mathematical models remain separate from DOM updates.
import {layout, plot, h, btn, sel, slider, S, coords} from '../reader-lab-kit.js';
export {S};
export const C={ink:'currentColor',accent:'var(--accent-plum)',other:'var(--thm-border)',ok:'var(--rem-border)',bad:'var(--accent-prototype)',line:'var(--border-hairline)',paper:'var(--bg-surface)'};
export const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),num=(x,a,b,d)=>Number.isFinite(x)?clamp(x,a,b):d,fmt=(x,k=4)=>Number.isFinite(x)?Number(x.toPrecision(k)).toString():'undefined',choice=(x,items,d=items[0])=>items.includes(x)?x:d;
export const X=(x,a,b,l=36,r=520)=>l+(r-l)*(x-a)/(b-a),lin=(a,b,n,fn)=>Array.from({length:n+1},(_,i)=>fn(a+(b-a)*i/n,i));
export function plane(x0,x1,y0,y1,l=36,t=20,r=520,b=235){return {x:x=>X(x,x0,x1,l,r),y:y=>X(y,y0,y1,b,t),ix:x=>X(x,l,r,x0,x1),iy:y=>X(y,b,t,y0,y1),l,t,r,b,x0,x1,y0,y1}}
export function label(v,x,y,text,anchor='start'){v.append(S('text',{x,y,'text-anchor':anchor},text))}
export function seg(v,x1,y1,x2,y2,color=C.line,w=1,more={}){v.append(S('line',{x1,y1,x2,y2,stroke:color,'stroke-width':w,...more}))}
export function axes(v,p){const {l,t,r,b}=p;seg(v,l,b,r,b);seg(v,l,t,l,b);if(p.x0<0&&p.x1>0)seg(v,p.x(0),t,p.x(0),b);if(p.y0<0&&p.y1>0)seg(v,l,p.y(0),r,p.y(0));label(v,l,b+15,fmt(p.x0));label(v,r,b+15,fmt(p.x1),'end');label(v,l-3,t+4,fmt(p.y1),'end')}
export function path(v,points,color=C.accent,width=2,extra={}){let d='',on=false;for(const p of points){if(!p||!p.every(Number.isFinite)||p.some(a=>Math.abs(a)>1e5)){on=false;continue}d+=(on?'L':'M')+p.map(x=>+x.toFixed(3)).join(' ');on=true}v.append(S('path',{d,fill:'none',stroke:color,'stroke-width':width,...extra}))}
export function curve(v,p,fn,color=C.accent,width=2){const pts=lin(p.x0,p.x1,420,x=>{const y=fn(x);return Number.isFinite(y)&&y>=p.y0-.05*(p.y1-p.y0)&&y<=p.y1+.05*(p.y1-p.y0)?[p.x(x),p.y(y)]:null});path(v,pts,color,width)}
export function dot(v,x,y,color=C.accent,id=null){v.append(S('circle',{cx:x,cy:y,r:4.5,fill:color}));if(id!=null)v.append(S('circle',{cx:x,cy:y,r:23,fill:'transparent','data-drag':id}))}
export function rect(v,x,y,w,h,color=C.accent,opacity=.35){v.append(S('rect',{x,y,width:Math.max(0,w),height:Math.max(0,h),fill:color,'fill-opacity':opacity,stroke:color,'stroke-width':.7}))}
export function stage(host,opts,{state,description,title,controls,paint,drag,height=270}){
 const {w,tools,viz,sliders,out}=layout(host,description),v=plot(title,540,height);viz.append(v);v.style.overflow='hidden';out.setAttribute('aria-live','polite');w.dataset.mode=opts.mode||'page';let alive=true,bindings=[],dragId=null;
 const snap=()=>structuredClone(state);
 // The integrated mount owns CSS-size normalization; this stage declares a stable r=23.
 // Standalone fixtures retain the same CTM-based 45 CSS-pixel target diameter.
 const integrated=host.classList.contains('lab-interactive');
 function targets(){const m=integrated?null:v.getScreenCTM(),scale=m?Math.min(Math.hypot(m.a,m.b),Math.hypot(m.c,m.d)):0;for(const e of v.querySelectorAll('[data-drag]')){if(!integrated&&Number.isFinite(scale)&&scale>0)e.setAttribute('r',String(Math.max(23,Math.ceil(22.5/scale))));v.append(e)}}const ro=!integrated&&typeof ResizeObserver==='function'?new ResizeObserver(targets):null;ro?.observe(v);function repaint(report=true,refresh=false){if(!alive)return;if(refresh)build();for(const b of bindings)b();v.replaceChildren();out.textContent=paint(v,state,change);targets();if(report)opts.onStateChange?.(snap())}
 function change(fn,refresh=false){fn();repaint(true,refresh)}
 function build(){const focused=w.ownerDocument.activeElement?.getAttribute('aria-label');tools.replaceChildren();sliders.replaceChildren();bindings=[];const ui={
 select:(name,items,value,set)=>{const a=sel(name,items.map(q=>Array.isArray(q)?q:[q,q]),value,z=>change(()=>set(z),true));const el=a.querySelector('select');el.style.minHeight='44px';el.style.maxWidth='100%';tools.append(a);return el},
 range:(name,min,max,step,get,set)=>{const a=slider(name,min,max,step,get(),z=>change(()=>set(z)));const el=a.querySelector('input');el.style.minHeight='44px';sliders.append(a);bindings.push(()=>a.sync(get()));return el},
 button:(name,fn)=>{const b=btn(name,()=>change(fn,true));b.setAttribute('aria-label',name);b.style.minHeight='44px';tools.append(b);return b}
 };controls(ui,state);if(focused)[...w.querySelectorAll('[aria-label]')].find(x=>x.getAttribute('aria-label')===focused)?.focus({preventScroll:true})}
 v.onpointerdown=e=>{const target=e.target.closest?.('[data-drag]');if(!target||!drag)return;const at=coords(v,e),hit=[...v.querySelectorAll('[data-drag]')].map(x=>[x,Math.hypot(+x.getAttribute('cx')-at.x,+x.getAttribute('cy')-at.y)]).sort((a,b)=>a[1]-b[1])[0];dragId=hit[0].dataset.drag;v.setPointerCapture(e.pointerId);e.preventDefault()};v.onpointermove=e=>{if(dragId===null)return;const p=coords(v,e);drag(dragId,p.x,p.y,state);repaint()};v.onpointerup=v.onpointercancel=v.onlostpointercapture=()=>{dragId=null};build();repaint(false);
 return {snapshot:snap,dispose(){alive=false;ro?.disconnect();v.onpointerdown=v.onpointermove=v.onpointerup=v.onpointercancel=v.onlostpointercapture=null;host.replaceChildren()}}
}
