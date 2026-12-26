export const BASE='atlas-overlay';
export function makeBoard(id=BASE,name='Canonical Atlas + My Overlay'){
  return {id,name,items:[],connectors:[],strokes:[],viewport:null,updatedAt:Date.now()};
}
export const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export const uid=()=>globalThis.crypto?.randomUUID?.() || 'n'+Date.now().toString(36)+Math.random().toString(36).slice(2);
export function pathOrder(graph,target,optional=false){
  const seen=new Set(),active=new Set(),result=[];
  function visit(id){if(active.has(id)||seen.has(id))return;active.add(id);
    for(const [from,to,kind] of graph.edges)if(to===id&&(optional||kind==='required'))visit(from);
    active.delete(id);seen.add(id);result.push(id);
  }
  if(graph.nodes.some(n=>n.id===target))visit(target);
  return result;
}
export function pathChapters(graph,ordered,targetN,mastered,skip){
  const ns=new Set();
  for(const id of ordered){
    let chs=graph.nodes.find(n=>n.id===id).chapters;
    if(id===ordered.at(-1)&&targetN!=null&&chs.includes(targetN))chs=chs.slice(0,chs.indexOf(targetN)+1);
    for(const n of chs)if(!skip||!mastered.has(n))ns.add(n);
  }
  return [...ns];
}
export const level=z=>z<1?0:z<1.6?1:z<1.85?2:3;
const approved={ 'set-theory':[130,75],'abs-alg':[410,75],'lin-alg':[690,75],quantum:[970,115],topology:[1250,75],'grp-act':[130,255],'rep-th':[690,255],calc:[1530,235],'grp-classif':[130,435],'cat-th':[410,435],'diff-geo':[1110,435],'cmplx-ana':[1530,435],'measure-pr':[1350,615],'alg-geo-1':[130,795],'alg-top-1':[530,795],'alg-nt-1':[950,795],'alg-geo-2-3':[130,975],'alg-top-2':[530,975],'alg-nt-2':[950,975]};
export function dimensions(node,l){return [240,l?152:104]}
export function center(node,l){return approved[node.id]}
export const escapeHTML=s=>String(s??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
export function chapterRange(ch){let runs=[],a=ch[0],b=a;for(const n of ch.slice(1)){if(n===b+1){b=n;continue;}runs.push(a===b?''+a:a+'–'+b);a=b=n;}runs.push(a===b?''+a:a+'–'+b);return runs.join(', ');}
export function safeView(x){return x&&[x.x,x.y,x.z].every(Number.isFinite)&&x.z>=.15&&x.z<=3;}
// One deterministic collision policy for both v1 and connected pins. Use the largest
// rendered island footprint (all semantic LODs) so a tray pin never covers an island.
export function collides(x,y,w,h,q,pad=24){return x<q.x+q.w+pad&&x+w+pad>q.x&&y<q.y+q.h+pad&&y+h+pad>q.y}
export function canonicalIslandRects(){return Object.values(approved).map(([x,y])=>({x:x-120,y:y-76,w:240,h:152}))}
export function pinPosition(board,w,h,preferred=null){
 const occupied=[...board.items];
 if(board.id===BASE){
  occupied.push(...canonicalIslandRects());
  // Neon Pinned Tray Zone: exact four-column lattice, skipping occupied cells.
  for(let cell=0;;cell++){const x=30+340*(cell%4),y=1090+250*Math.floor(cell/4);if(!occupied.some(q=>collides(x,y,w,h,q)))return {x,y}}
 }
 const v=board.viewport||{x:0,y:0,z:1},x0=Number.isFinite(preferred?.x)?preferred.x:v.x-w/2,y0=Number.isFinite(preferred?.y)?preferred.y:v.y-h/2;
 const open=(x,y)=>!occupied.some(q=>collides(x,y,w,h,q));
 if(open(x0,y0))return {x:x0,y:y0};
 // Search the nearest collision-free lattice ring around the viewport centre.
 for(let ring=1;;ring++){let candidates=[];for(let i=-ring;i<=ring;i++)for(let j=-ring;j<=ring;j++)if(Math.max(Math.abs(i),Math.abs(j))===ring)candidates.push([i,j]);
  candidates.sort((a,b)=>Math.hypot(a[0]*(w+30),a[1]*(h+30))-Math.hypot(b[0]*(w+30),b[1]*(h+30))||a[1]-b[1]||a[0]-b[0]);
  for(const [i,j] of candidates){const x=x0+i*(w+30),y=y0+j*(h+30);if(open(x,y))return {x,y}}
 }
}
export function clusterPosition(board,visible,view,all=visible){
 if(!visible.length)return {dx:0,dy:0};
 if(board.id===BASE){
  const minX=Math.min(...visible.map(e=>e.x)),minY=Math.min(...visible.map(e=>e.y)),dx=30-minX;let dy=1090-minY;
  const occupied=[...canonicalIslandRects(),...board.items];
  while(visible.some(e=>occupied.some(q=>collides(e.x+dx,e.y+dy,e.w,e.h,q))))dy+=280;
  return {dx,dy};
 }
 const offset=board.viewport||{x:0,y:0,z:1},dx=offset.x-view.x;let dy=offset.y-view.y;
 while(all.some(e=>board.items.some(q=>collides(e.x+dx,e.y+dy,e.w,e.h,q))))dy+=330;
 return {dx,dy};
}
export const pinResult=(entry,id)=>({...entry,boardId:id,focusURL:'/?view=atlas&board='+encodeURIComponent(id)+'&pin='+encodeURIComponent(entry.id)});
// Concurrent pins on the same board must not read the same occupied-cell list.
const pendingBoardWrites=new Map();
export function withBoardPin(id,action){let prev=pendingBoardWrites.get(id)||Promise.resolve(),next=prev.catch(()=>{}).then(action);pendingBoardWrites.set(id,next);return next.finally(()=>{if(pendingBoardWrites.get(id)===next)pendingBoardWrites.delete(id)})}
export async function pinToBoard(ctx,item){
 let active;try{active=localStorage.getItem('napkin-active-board')}catch{}
 const id=active||BASE;return withBoardPin(id,async()=>{const board=await ctx.db.get('napkinBoards',id)||makeBoard(id);
 const entry={id:uid(),kind:item.labId?'lab_widget':'book_pin',w:item.w||(item.labId?400:300),h:item.h||(item.labId?360:240),title:item.title||'Book excerpt',chapter:item.chapter,anchor:item.anchor||'',labId:item.labId||'',snippet:(()=>{const d=document.createElement('template');d.innerHTML=item.html||'';d.content.querySelectorAll('annotation,script,style').forEach(e=>e.remove());return d.content.textContent?.trim().replace(/\s+/g,' ').slice(0,340)||''})(),state:structuredClone(item.state??item.initialState??{})};
 Object.assign(entry,pinPosition(board,entry.w,entry.h,item));board.items.push(entry);board.updatedAt=Date.now();await ctx.db.set('napkinBoards',id,board);window.dispatchEvent(new CustomEvent('napkin-board-updated',{detail:id}));return pinResult(entry,id)});
}
