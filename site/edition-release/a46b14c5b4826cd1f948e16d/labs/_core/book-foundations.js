// The original reader Lab Kit remains the source of DOM, plot and theme primitives.
import {layout,S,btn,sel,slider,plot,coords,line,clamp,fmt,stroke1,stroke2,stroke3,tint} from '../reader-lab-kit.js';
export {clamp,fmt};
export const C=[stroke1,stroke2,stroke3,'var(--warn,var(--accent-prototype))','currentColor',tint], TAU=2*Math.PI;
export const range=n=>Array.from({length:n},(_,i)=>i), mod=(a,b)=>(a%b+b)%b;
export const pt=(p)=>p.map(v=>fmt(v,3)).join(', ');
export function circuit(n,cx,cy,r,angle=-Math.PI/2){return range(n).map(k=>[cx+r*Math.cos(angle+k*TAU/n),cy+r*Math.sin(angle+k*TAU/n)])}
export function pane(root,opts={},desc,defaults,clean){
 const st=Object.assign(structuredClone(defaults),opts.initialState||{});clean?.(st);let dead=false,draw,build,drag=null;
 const {w,tools,sliders,viz,out}=layout(root,desc);w.dataset.labMode=opts.mode||'page';const v=plot(desc,480,258);viz.append(v);
 const live=new Map();const api={st,v,tools,sliders,out,w,
   set(k,val,reset=false){st[k]=val;api.refresh(reset)},refresh(reset=false,report=true){if(dead)return;if(reset){tools.replaceChildren();sliders.replaceChildren();live.clear();build(api)} for(const f of live.values())f();v.replaceChildren();draw(api);if(report)opts.onStateChange?.(structuredClone(st))},
   init(controls,paint){build=controls;draw=paint;api.refresh(true,false);return {dispose(){dead=true;drag=null;v.onpointerdown=v.onpointermove=v.onpointerup=v.onpointercancel=null;root.replaceChildren()},snapshot:()=>structuredClone(st)}},
   choice(label,key,options,change){const choices=options.map(x=>Array.isArray(x)?x:[x,x]);const el=sel(label,choices,st[key],value=>{st[key]=typeof st[key]==='number'?Number(value):value;change?.(st[key]);api.refresh(true)});tools.append(el);el.querySelector('select').style.minHeight='44px'},
   slide(label,key,min,max,step=1,change){return api.input(label,()=>st[key],v=>{st[key]=v;change?.(v)},min,max,step)},
   input(label,get,put,min,max,step=1){const el=slider(label,min,max,step,get(),v=>{put(v);api.refresh()});el.querySelector('input').style.minHeight='44px';sliders.append(el);live.set(label,()=>el.sync(get()));return el},
   button(text,act,pressed=null){const el=btn(text,()=>{act();api.refresh(true)});el.style.minHeight='44px';el.style.minWidth='44px';if(pressed!==null)el.setAttribute('aria-pressed',String(pressed));tools.append(el);return el},
   path(points,col=C[0],width=2,extra={}){return api.svg('polyline',{points:points.map(p=>p.join(',')).join(' '),stroke:col,'stroke-width':width,fill:'none','stroke-linejoin':'round',...extra})},
   line(a,b,col=C[4],width=1,extra={}){v.append(line(...a,...b,col,width,extra))},
   svg(tag,attrs,text){let q=S(tag,attrs,text);v.append(q);return q},
   dot([x,y],color=C[0],r=4){return api.svg('circle',{cx:x,cy:y,r,fill:color})},
   label([x,y],label,anchor='middle',extra={}){return api.svg('text',{x,y,'text-anchor':anchor,...extra},label)},
   handle(id,p,text){api.svg('circle',{cx:p[0],cy:p[1],r:Math.max(24,22*480/(v.getBoundingClientRect().width||375)),fill:'transparent','data-drag':id,'aria-label':text},undefined);api.dot(p,C[0],5).dataset.drag=id},
   drag(fn){v.onpointerdown=e=>{const id=e.target.closest('[data-drag]')?.dataset.drag;if(id==null)return;e.preventDefault();drag=id;v.setPointerCapture(e.pointerId)};v.onpointermove=e=>{if(drag!==null){const p=coords(v,e);fn(drag,[p.x,p.y]);api.refresh()}};v.onpointerup=v.onpointercancel=()=>drag=null},
   read(...lines){out.textContent=lines.filter(x=>x!=null).join('\n')},
 };return api
}
export function plane(a,{x=240,y=125,u=40,v=u,grid=true}={}){const P=(X,Y)=>[x+X*u,y-Y*v],Q=([X,Y])=>[(X-x)/u,(y-Y)/v];if(grid){for(let k=Math.ceil(-x/u);k<(480-x)/u;k++)a.line(P(k,-100),P(k,100),C[5],.6);for(let k=Math.ceil((y-258)/v);k<y/v;k++)a.line(P(-100,k),P(100,k),C[5],.6)}a.line([0,y],[480,y],C[4],.8);a.line([x,0],[x,258],C[4],.8);return {P,Q}}
export const curve=(fn,min,max,n=120)=>range(n+1).map(i=>fn(min+(max-min)*i/n));
