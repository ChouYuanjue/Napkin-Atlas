import {h,btn,slider,sel,S,plot,layout,fmt,coords} from '../reader-lab-kit.js';
export {h,btn,slider,sel,S,plot,layout,fmt};
export const pal={a:'var(--accent-plum)',b:'var(--thm-border)',good:'var(--rem-border)',warn:'var(--accent-prototype)',grid:'var(--border-strong)',paper:'var(--bg-elevated)',ink:'var(--ink-primary)'};
export const mod=(a,p)=>(a%p+p)%p,clamp=(v,l,h)=>Math.min(h,Math.max(l,v)),range=n=>Array.from({length:n},(_,i)=>i),num=(v,d=3)=>Number.isFinite(v)?Number(v.toFixed(d)).toString():'undefined',pt=(x,y)=>[x,y];
export const add=([a,b],[c,d])=>[a+c,b+d],sub=([a,b],[c,d])=>[a-c,b-d],mul=([a,b],[c,d])=>[a*c-b*d,a*d+b*c],conj=([a,b])=>[a,-b],scale=([a,b],k)=>[a*k,b*k],abs=([a,b])=>Math.hypot(a,b),cstr=([x,y])=>num(x)+(y<0?' − ':' + ')+num(Math.abs(y))+'i';
export const choice=(key,label,values)=>({key,label,values:values.map(v=>Array.isArray(v)?v:[String(v),String(v)])}),slide=(key,label,min,max,step=1)=>({key,label,min,max,step}),button=(label,fn)=>({label,fn});
export function frame(svg){const seq=[];function put(t,attrs,txt){let n=S(t,attrs,txt);seq.push(n);return n}
 const line=(a,b,color=pal.grid,width=1,extra={})=>put('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:color,'stroke-width':width,...extra});
 const dot=(p,r=4,c=pal.a)=>put('circle',{cx:p[0],cy:p[1],r,fill:c});
 const text=(p,t,anchor='start',c=pal.ink)=>put('text',{x:p[0],y:p[1],'text-anchor':anchor,style:'fill:'+c},t);
 const path=(points,c=pal.a,width=2,extra={})=>{if(points.length)put('polyline',{points:points.map(p=>p.join(',')).join(' '),stroke:c,'stroke-width':width,fill:'none',...extra})};
 const pick=(p,id,r=21)=>put('circle',{cx:p[0],cy:p[1],r,fill:'transparent','data-pick':id,style:'cursor:pointer'});
 const handle=(p,id)=>{dot(p,5,pal.a);put('circle',{cx:p[0],cy:p[1],r:24,fill:'transparent','data-drag':id,style:'touch-action:none;cursor:grab'})};
 const node=(p,label,selected=false)=>{dot(p,selected?7:4,selected?pal.a:pal.b);text([p[0],p[1]-12],label,'middle')};
 const plane=(cx=258,cy=125,u=37)=>{line([14,cy],[502,cy]);line([cx,18],[cx,233]);return ([x,y])=>[cx+x*u,cy-y*u]};
 const arrow=(a,b,c=pal.b)=>{line(a,b,c,2);const t=Math.atan2(b[1]-a[1],b[0]-a[0]);path([[b[0]-8*Math.cos(t-.45),b[1]-8*Math.sin(t-.45)],b,[b[0]-8*Math.cos(t+.45),b[1]-8*Math.sin(t+.45)]],c)};
 return {line,dot,text,path,put,handle,pick,node,plane,arrow,flush:()=>svg.replaceChildren(...seq)}
}
export function experiment(cfg){return function mount(host,opts={}){let state=structuredClone(cfg.defaults),initial=opts.initialState||{};for(let [key,v] of Object.entries(state)){if(typeof initial[key]===typeof v && (typeof v!=='number'||Number.isFinite(initial[key])))state[key]=initial[key]}
 const view=layout(host,cfg.intro),svg=plot(cfg.title,520,252);view.viz.append(svg);view.w.classList.add('rl-split');const extra=h('div','rl-viz');view.viz.append(extra);let drag=null,live=true,inputs=new Map();
 function paint(){if(!live)return;const d=frame(svg),res=cfg.draw(state,d)||{};d.flush();if(res.pass==null)delete view.out.dataset.pass;else view.out.dataset.pass=String(res.pass);view.out.textContent=Array.isArray(res)?res.join('\n'):res.text||'';extra.replaceChildren();if(res.table){const [head,...rows]=res.table,t=h('table','rl-qtable');const tr=h('tr');head.forEach(v=>tr.append(h('th',null,v)));t.append(tr);for(const row of rows){const a=h('tr');row.forEach(v=>a.append(h('td',null,String(v))));t.append(a)}const scroll=h('div');scroll.style='overflow:auto;max-width:100%;max-height:17em';scroll.append(t);extra.append(scroll)}}
 function emit(){opts.onStateChange?.(structuredClone(state))}
 function controls(){view.tools.replaceChildren();view.sliders.replaceChildren();inputs.clear();for(const c of cfg.controls(state)){if(c.fn){view.tools.append(btn(c.label,()=>{c.fn(state);controls();paint();emit()}));continue}
 if(c.values){const v=String(state[c.key]);if(!c.values.some(([k])=>String(k)===v))state[c.key]=typeof cfg.defaults[c.key]==='number'?Number(c.values[0][0]):c.values[0][0];const row=sel(c.label,c.values,state[c.key],v=>{state[c.key]=typeof cfg.defaults[c.key]==='number'?Number(v):v;cfg.changed?.(state,c.key);controls();paint();emit()});view.tools.append(row)}
 else {state[c.key]=clamp(Number(state[c.key]),c.min,c.max);const row=slider(c.label,c.min,c.max,c.step,state[c.key],v=>{state[c.key]=v;paint();emit()});view.sliders.append(row);inputs.set(c.key,row)}}}
 const move=e=>{if(!drag||drag.pointer!==e.pointerId)return;let p=coords(svg,e);cfg.drag?.(state,drag.id,[p.x,p.y]);for(const [k,row] of inputs)row.sync(state[k]);paint();emit()};
 svg.onpointerdown=e=>{const target=e.target.closest('[data-pick]');if(target&&cfg.pick){cfg.pick(state,target.dataset.pick);controls();paint();emit();return}let tar=e.target.closest('[data-drag]');if(!tar)return;svg.setPointerCapture(e.pointerId);drag={id:tar.dataset.drag,pointer:e.pointerId};e.preventDefault();move(e)};svg.onpointermove=move;svg.onpointerup=svg.onpointercancel=()=>drag=null;
 controls();paint();return {dispose(){live=false;svg.onpointerdown=svg.onpointermove=svg.onpointerup=svg.onpointercancel=null;host.replaceChildren()},snapshot:()=>structuredClone(state)}
}}
export function polyText(a,symbol='x'){let parts=[];for(let k=a.length-1;k>=0;k--){let v=a[k];if(!v)continue;parts.push((v<0?'−':parts.length?'+':'')+(Math.abs(v)===1&&k?'':num(Math.abs(v)))+(k?symbol+(k===1?'':'^'+k):''))}return parts.join(' ')||'0'}
const trim=a=>{while(a.length>1&&a.at(-1)===0)a.pop();return a};
export function divmod(a,b,p){let r=trim(a.map(x=>mod(x,p))),q=Array(Math.max(1,r.length-b.length+1)).fill(0);
 while(r.length>=b.length && (r.length>1||r[0])){const i=r.length-b.length,k=r.at(-1);q[i]=k;for(let j=0;j<b.length;j++)r[j+i]=mod(r[j+i]-k*b[j],p);trim(r)}return [trim(q),r]}
export function factor(a,p){let poly=a.map(x=>mod(x,p)),out=[];for(let deg=1;2*deg<=poly.length-1;deg++){for(let code=0;code<p**deg;code++){let f=range(deg).map(i=>Math.floor(code/p**i)%p).concat(1),e=0;while(poly.length>=f.length){const [q,r]=divmod(poly,f,p);if(r.some(Boolean))break;poly=q;e++}if(e)out.push({f,e})}}if(poly.length>1)out.push({f:poly,e:1});return out}
export function quadratic(d){const half=mod(d,4)===1;return {t:half?1:0,c:half?(d-1)/4:d,half,omega:half?'(1+√'+d+')/2':'√'+d}}
export function ringInfo(d,a,b,half=quadratic(d).half){const t=half?1:0,c=half?(d-1)/4:d;return {matrix:[[a,b*c],[b,a+b*t]],trace:2*a+b*t,norm:a*(a+b*t)-b*b*c}}
export const primes=[2,3,5,7,11,13,17,19,23,29];
