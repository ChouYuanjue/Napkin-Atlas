/** Deterministic Panorama helpers. Graph and coordinate arrays are source artifacts, never mutated. */
export const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
export const rectHit=(a,x,y)=>x>=a[0]&&y>=a[1]&&x<=a[0]+a[2]&&y<=a[1]+a[3];
export const rectIntersects=(a,b)=>a[0]<=b[0]+b[2]&&a[0]+a[2]>=b[0]&&a[1]<=b[1]+b[3]&&a[1]+a[3]>=b[1];
export const rectsOverlap=(a,b)=>a[0]<b[0]+b[2]&&a[0]+a[2]>b[0]&&a[1]<b[1]+b[3]&&a[1]+a[3]>b[1];
export const lodOf=(z,old=0)=>z<.16?0:z<.45?1:z>=1.15||(old===3&&z>=1.10)?3:2;
export class Quadtree{
 constructor(bounds,points,depth=0){this.b=bounds;this.leaves=points;this.child=null;let [x,y,w,h]=bounds;
   if(points.length>18&&depth<13&&w>8&&h>8){let X=x+w/2,Y=y+h/2,groups=[[],[],[],[]];for(let p of points)groups[(p.x>=X?1:0)+(p.y>=Y?2:0)].push(p);
   this.child=groups.map((a,i)=>a.length?new Quadtree([x+i%2*w/2,y+(i>=2?h/2:0),w/2,h/2],a,depth+1):null);this.leaves=null}}
 query(box,out=[]){if(!rectIntersects(this.b,box))return out;if(this.leaves){for(const p of this.leaves)if(rectHit(box,p.x,p.y))out.push(p)}else for(const c of this.child)c?.query(box,out);return out}
 nearest(x,y,r,filter=()=>true){let list=this.query([x-r,y-r,r*2,r*2]),best=null,bestD=r*r;for(const p of list){if(!filter(p))continue;let d=(p.x-x)**2+(p.y-y)**2;if(d<bestD){bestD=d;best=p}}return best}
}
export class ScreenGrid{
 constructor(step=48){this.s=step;this.map=new Map()}
 keys(r){let a=[],s=this.s;for(let i=Math.floor(r[0]/s);i<=Math.floor((r[0]+r[2])/s);i++)for(let j=Math.floor(r[1]/s);j<=Math.floor((r[1]+r[3])/s);j++)a.push(i+','+j);return a}
 free(r){return this.keys(r).every(k=>!(this.map.get(k)||[]).some(q=>rectsOverlap(q,r)))}
 add(r){for(let k of this.keys(r)){let a=this.map.get(k);if(a)a.push(r);else this.map.set(k,[r])}return r}
 reserve(r){return this.free(r)?(this.add(r),true):false}
}
export function makeIndex(layout){
 const primary=layout.nodes.map((a,i)=>({id:a[0],x:a[1],y:a[2],r:a[3],kind:layout.kinds[a[4]],chapter:a[5],degree:a[6],flags:a[7],number:a[8],title:a[9],anchor:a[10],i,type:'statement'}));
 const context=layout.contextEndpoints.map((a,i)=>({id:a[0],x:a[1],y:a[2],chapter:a[3],kind:a[4],title:a[5],anchor:a[6],i:primary.length+i,r:4,type:'context'}));
 const sources=layout.externalNodes.map((a,i)=>({id:a[0],x:a[1],y:a[2],title:a[3],authors:a[4],citation:a[5],i:primary.length+context.length+i,r:12,type:'source'}));
 const points=[...primary,...context,...sources],byId=new Map(points.map(p=>[p.id,p])),plates=new Map(layout.chapters.map(p=>[p.n,p]));
 const adj=new Map(),incoming=new Map(),outgoing=new Map();for(let e of layout.edges){const [a,b]=e;for(let i of [a,b]){if(!adj.has(i))adj.set(i,[]);adj.get(i).push(e)}
  if(!outgoing.has(a))outgoing.set(a,[]);outgoing.get(a).push(e);if(!incoming.has(b))incoming.set(b,[]);incoming.get(b).push(e)}
 const edges=layout.edges.map(e=>{let a=points[e[0]],b=points[e[1]],xs=[a.x,b.x,e[2],e[4]],ys=[a.y,b.y,e[3],e[5]];let x=Math.min(...xs),y=Math.min(...ys);return {r:[x,y,Math.max(...xs)-x,Math.max(...ys)-y],e,a,b}});
 return {primary,context,sources,points,byId,plates,adj,incoming,outgoing,edges,tree:new Quadtree(layout.worldBounds,[...primary,...sources]),contextTree:new Quadtree(layout.worldBounds,context)}
}
export function neighbors(idx,p,mode='1',layers=[true,false,false]){
 if(!p)return new Set();let seen=new Set([p.i]),q=[p.i];for(let step=0;q.length&&(mode==='ancestor'||step<(mode==='2'?2:1));step++){let next=[];for(const i of q){const list=mode==='ancestor'?(idx.incoming.get(i)||[]).filter(e=>e[6]===0):idx.adj.get(i)||[];
 for(const e of list){if(!layers[e[6]])continue;const n=e[0]===i?e[1]:e[0];if(!seen.has(n)){seen.add(n);next.push(n)}}}q=next}
 return seen
}
export const searchText=(s)=>String(s??'').toLowerCase().normalize('NFKC').replace(/[★†]/g,'').replace(/[^\p{Letter}\p{Number}.:\s-]/gu,' ').replace(/\s+/g,' ').trim();
export function searchItems(idx,layout,q,limit=12){
 q=searchText(q);if(!q)return [];let words=q.split(' '),out=[];
 for(let p of idx.points){let t=searchText([p.title,p.number,p.kind,p.id,p.authors,p.citation,'Ch. '+(p.chapter??'')].join(' ')),score=words.every(w=>t.includes(w))?(searchText(p.title)===q?100:searchText(p.id)===q?95:searchText(p.title).startsWith(q)?80:t.includes(q)?40:10)+(p.type==='statement'?4:p.type==='source'?3:0):0;if(score)out.push({p,score})}
 for(const ch of layout.chapters){let title=(ch.n<95?'Ch. '+ch.n+' · ':'')+ch.title,t=searchText(title);if(words.every(w=>t.includes(w)))out.push({p:{id:'plate:'+ch.n,title,x:ch.rect[0]+ch.rect[2]/2,y:ch.rect[1]+ch.rect[3]/2,chapter:ch.n,type:'chapter',plate:ch},score:t===q?120:t.includes(q)?50:15})}
 return out.sort((a,b)=>b.score-a.score||a.p.id.localeCompare(b.p.id)).slice(0,limit).map(a=>a.p)
}
