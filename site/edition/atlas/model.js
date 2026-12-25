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
    for(const n of chs)if(n!==25&&(!skip||!mastered.has(n)))ns.add(n);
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
export async function pinToBoard(ctx,item){
 let active;try{active=localStorage.getItem('napkin-active-board')}catch{}
 const id=active||BASE,board=await ctx.db.get('napkinBoards',id)||makeBoard(id);
 const v=board.viewport||{x:0,y:0,z:1},offset=30*(board.items.length%6);
 const entry={id:uid(),kind:item.labId?'lab_widget':'book_pin',x:v.x+offset-130,y:v.y+offset-85,w:item.labId?400:300,h:item.labId?360:190,title:item.title||'Book excerpt',chapter:item.chapter,anchor:item.anchor||'',labId:item.labId||'',snippet:(()=>{const d=document.createElement('template');d.innerHTML=item.html||'';d.content.querySelectorAll('annotation,script,style').forEach(e=>e.remove());return d.content.textContent?.trim().replace(/\s+/g,' ').slice(0,340)||''})(),state:{}};
 board.items.push(entry);board.updatedAt=Date.now();await ctx.db.set('napkinBoards',id,board);window.dispatchEvent(new CustomEvent('napkin-board-updated',{detail:id}));return entry;
}
