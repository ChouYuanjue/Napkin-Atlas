/* Exact small finite groups for the Napkin's group-theory examples. */
export const mod=(a,n)=>(a%n+n)%n;
export const ids=n=>Array.from({length:n},(_,i)=>i);
export function permutation(d,i,n){return mod(d%n+(d>=n?-i:i),n)}
function permCycle(p){const seen=new Set(),c=[];for(let i=0;i<p.length;i++){if(seen.has(i))continue;let j=i,t=[];while(!seen.has(j)){seen.add(j);t.push(j+1);j=p[j]}if(t.length>1)c.push('('+t.join(' ')+')')}return c.join('')||'e'}
export function group(kind='D',n=5){
 if(kind==='S3')n=3;if(kind==='Q')n=4;
 if(kind==='C')return {kind,n,size:n,names:ids(n).map(String),mul:(a,b)=>mod(a+b,n)};
 if(kind==='U'){let p=[3,5,7,11].includes(n)?n:7;return {kind,n:p,size:p-1,names:ids(p-1).map(k=>String(k+1)),mul:(a,b)=>((a+1)*(b+1)%p)-1}}
 if(kind==='Q'){const tab=[[0,1,2,3],[1,4,3,6],[2,7,4,1],[3,2,5,4]];return {kind,n,size:8,names:['1','i','j','k','−1','−i','−j','−k'],mul:(a,b)=>tab[a%4][b%4]^((a&4)^(b&4))}}
 const G={kind,n,size:n*2,mul:(a,b)=>mod(a%n+(a>=n?-1:1)*(b%n),n)+n*((a>=n)!==(b>=n)),names:[]};
 G.names=ids(2*n).map(k=>kind==='S3'?permCycle(ids(3).map(i=>permutation(k,i,3))):k%n===0?(k>=n?'s':'e'):(k%n===1?'r':'r'+['','¹','²','³','⁴','⁵','⁶','⁷','⁸','⁹','¹⁰','¹¹'][k%n])+(k>=n?'s':''));
 return G;
}
export function cyclic(G,g){const set=[];let v=0;do{set.push(v);v=G.mul(v,g)}while(v!==0&&set.length<=G.size);return set}
export const key=a=>[...a].sort((x,y)=>x-y).join(',');
export function cosets(G,H,left){const sets=[],idx=Array(G.size);for(const a of ids(G.size)){const v=H.map(h=>left?G.mul(a,h):G.mul(h,a)),s=key(v);let j=sets.findIndex(c=>key(c)===s);if(j<0){j=sets.length;sets.push(v)}idx[a]=j}return {sets,idx}}
export function cosetProduct(G,L,a,b){let pairs=[];for(const i of L.sets[a])for(const j of L.sets[b]){let result=G.mul(i,j);pairs.push([i,j,result,L.idx[result]])}return pairs}
export function cycles(n,g){const visited=new Set();let c=0;for(const i of ids(n)){if(visited.has(i))continue;c++;let x=i;while(!visited.has(x)){visited.add(x);x=permutation(g,x,n)}}return c}
export const polygon=(n,cx=105,cy=104,r=72)=>ids(n).map(i=>[cx+r*Math.sin(i*2*Math.PI/n),cy-r*Math.cos(i*2*Math.PI/n)]);
export function sheet(root){root.classList.add('glab');if(!document.querySelector('link[data-group-lab-css]')){let s=document.createElement('link');s.rel='stylesheet';s.href=new URL('./group.css',import.meta.url);s.dataset.groupLabCss='';document.head.append(s)}}
export const optsHTML=(values,value)=>values.map(([id,text])=>'<option value="'+id+'"'+(String(id)===String(value)?' selected':'')+'>'+text+'</option>').join('');
export function onInputs(root,events){for(const[k,f]of Object.entries(events))root.addEventListener(k,f);return()=>{for(const[k,f]of Object.entries(events))root.removeEventListener(k,f)}}
