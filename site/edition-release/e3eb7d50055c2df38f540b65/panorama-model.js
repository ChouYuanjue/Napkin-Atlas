/** Deterministic Panorama helpers. Graph and coordinate arrays are source artifacts, never mutated. */
export const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
export const rectHit=(a,x,y)=>x>=a[0]&&y>=a[1]&&x<=a[0]+a[2]&&y<=a[1]+a[3];
export const rectIntersects=(a,b)=>a[0]<=b[0]+b[2]&&a[0]+a[2]>=b[0]&&a[1]<=b[1]+b[3]&&a[1]+a[3]>=b[1];
export const rectsOverlap=(a,b)=>a[0]<b[0]+b[2]&&a[0]+a[2]>b[0]&&a[1]<b[1]+b[3]&&a[1]+a[3]>b[1];
export const lodOf=z=>z<.22?0:z<.52?1:z<.92?2:3;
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

// Layout edges already point from a cited result to the result that uses it.
export function cartography(idx, layout) {
  const totals=[0,0,0,0], rivers=new Map(), counts=new Map();
  for (const p of idx.points) {
    p.domain=idx.plates.get(p.chapter)?.domain;
    p.inMath=p.outMath=0;
  }
  for (const item of idx.edges) {
    const {a,b,e}=item;
    item.layer=e[6] || (a.chapter<95 && b.chapter<95 ? 0 : 3);
    totals[item.layer]++;
    if (item.layer!==0) continue;
    a.outMath++; b.inMath++;
    const from=layout.domains[a.domain], to=layout.domains[b.domain];
    if (!from || !to || from===to) continue;
    const key=from.id+'>'+to.id;
    if(!rivers.has(key))rivers.set(key,{from,to,k:0});
    item.river=rivers.get(key);item.river.k++;
    for (const d of [from,to]) counts.set(d,(counts.get(d)||0)+1);
  }
  const nominees=[];
  for (const p of idx.primary) {
    const star=!!(p.flags&1);
    p.score = 2 * p.outMath + p.inMath + (star ? 3 : 0);
    if (p.chapter<95 && layout.domains[p.domain] && (star||p.inMath+p.outMath>=3)) nominees.push(p);
  }
  const landmarks=[],byDomain=new Map();
  for (const p of nominees.sort((a,b)=>b.score-a.score || (a.id<b.id?-1:1))) {
    const n=byDomain.get(p.domain)||0;
    if(n===2) continue;
    byDomain.set(p.domain,n+1);p.landmark=true;landmarks.push(p);
    if(landmarks.length===24)break;
  }
  return {totals,landmarks,counts,rivers:[...rivers.values()]};
}
export function traceCone(idx, focus, mode) {
  const all=new Set(),up=new Set(),down=new Set(),direct=new Set(),arcs=new Map();
  if(focus?.i==null)return {all,up,down,direct,arcs};
  const depth=mode==='ancestor'?Infinity:Number(mode);
  all.add(focus.i);
  const queue=[[focus.i,0,0]];
  for(let i=0;i<queue.length;i++){
    const [id,dir,level]=queue[i];
    if(level>=depth) continue;
    for(const sign of (dir?[dir]:[-1,1])){
      const side=sign<0?up:down;
      for(const e of (sign<0?idx.incoming:idx.outgoing).get(id)||[]){
        if(e[6]!==0)continue;
        const next=e[sign<0?0:1],appendix=idx.points[id].chapter>=95||idx.points[next].chapter>=95;
        if(appendix && level>0)continue;
        if(!all.has(next)&&all.size>=180)continue;
        if(!arcs.has(e))arcs.set(e,appendix?3:sign);
        if(level===0)direct.add(next);
        if(next===focus.i||side.has(next))continue;
        all.add(next);
        if(!appendix){side.add(next);queue.push([next,sign,level+1])}
      }
    }
  }
  return {all,up,down,direct,arcs};
}
