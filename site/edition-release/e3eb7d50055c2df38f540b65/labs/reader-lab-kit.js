const ns='http://www.w3.org/2000/svg';export const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x)),fmt=(x,d=2)=>Math.abs(x)<10**(-d)/2?'0':Number(x.toFixed(d)).toString();
export function h(t,c,txt){let e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e}
export function btn(txt,fn){const b=h('button','rl-btn',txt);b.type='button';b.onclick=fn;return b}
export function sel(label,vals,current,fn){const l=h('label','rl-field');l.append(h('span','',label));const s=h('select');s.setAttribute('aria-label',label);for(const [v,t] of vals)s.add(new Option(t,String(v)));s.value=String(current);s.onchange=()=>fn(s.value);l.append(s);return l}
export function slider(label,min,max,step,value,fn){let l=h('label','rl-slide'),s=h('input'),v=h('output','',fmt(Number(value)));s.type='range';s.min=min;s.max=max;s.step=step;s.value=value;s.setAttribute('aria-label',label);l.append(h('span','',label),s,v);s.oninput=()=>{v.textContent=fmt(+s.value);fn(+s.value)};l.sync=x=>{s.value=x;v.textContent=fmt(Number(x))};return l}
export function S(t,attrs={},txt){const e=document.createElementNS(ns,t);for(const [k,v] of Object.entries(attrs))if(v!=null)e.setAttribute(k,v);if(txt!=null)e.textContent=txt;return e}
export function plot(label,w=540,height=300){return S('svg',{class:'rl-plot',viewBox:'0 0 '+w+' '+height,role:'img','aria-label':label})}
export function coords(svg,e){let p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;return p.matrixTransform(svg.getScreenCTM().inverse())}
export function line(x1,y1,x2,y2,stroke='currentColor',sw=1,more={}){return S('line',{x1,y1,x2,y2,stroke,'stroke-width':sw,...more})}
export const stroke1='var(--accent-plum,#7a288a)',stroke2='var(--thm-border,#3574b8)',stroke3='var(--rem-border,#247341)',tint='var(--border-hairline,#e5dfd2)';
export function layout(root,desc){if(!document.querySelector('link[data-reader-lab]')){let l=h('link');l.rel='stylesheet';l.href='/edition-release/e3eb7d50055c2df38f540b65/labs/reader-lab.css';l.dataset.readerLab='';document.head.append(l)}const w=h('div','rl-work'),description=h('p','rl-description',desc),tools=h('div','rl-tools'),viz=h('div','rl-viz'),sliders=h('div','rl-sliders'),out=h('output','rl-output');w.append(description,tools,viz,sliders,out);root.replaceChildren(w);return {w,tools,viz,sliders,out}}
export function signalled(opts,state){opts?.onStateChange?.(structuredClone(state))}
export const properNumber=(x,lo,hi,def)=>typeof x==='number'&&Number.isFinite(x)?clamp(x,lo,hi):def;
