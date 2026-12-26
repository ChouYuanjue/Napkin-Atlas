// Exact, small-input arithmetic shared by the educational Labs.
export const gcd=(a,b)=>{a=Math.abs(a);b=Math.abs(b);while(b)[a,b]=[b,a%b];return a};
export function extGcd(a,b){let [r,s,t]=[a,1,0],[q,u,v]=[b,0,1];while(q){const k=Math.trunc(r/q);[r,q]=[q,r-k*q];[s,u]=[u,s-k*u];[t,v]=[v,t-k*v]}return r<0?[-r,-s,-t]:[r,s,t]}
export function rational(n,d=1n){n=BigInt(n);d=BigInt(d);if(!d)throw RangeError('Zero denominator');if(d<0n){n=-n;d=-d}let a=n<0n?-n:n,b=d;while(b)[a,b]=[b,a%b];return [n/a,d/a]}
export const complex={add:([a,b],[c,d])=>[a+c,b+d],sub:([a,b],[c,d])=>[a-c,b-d],mul:([a,b],[c,d])=>[a*c-b*d,a*d+b*c],conj:([a,b])=>[a,-b],abs:([a,b])=>Math.hypot(a,b),div:([a,b],[c,d])=>{let e=c*c+d*d;if(!e)throw RangeError('Zero denominator');return [(a*c+b*d)/e,(b*c-a*d)/e]}};
export function determinant(m){if(!m.length)return 1;if(m.length===1)return m[0][0];return m[0].reduce((r,x,j)=>r+(j%2?-1:1)*x*determinant(m.slice(1).map(a=>a.filter((_,k)=>k!==j))),0)}
export const compose=(a,b)=>b.map(x=>a[x]);
export function cycles(p){const seen=new Set(),out=[];for(let i=0;i<p.length;i++){if(seen.has(i))continue;let cycle=[],j=i;while(!seen.has(j)){seen.add(j);cycle.push(j);j=p[j]}out.push(cycle)}return out}
export function continuedFraction(num,den){let a=BigInt(num),b=BigInt(den),out=[],p0=0n,p1=1n,q0=1n,q1=0n;while(b){let k=a/b;if(a%b<0n)k--;[a,b]=[b,a-k*b];const p=k*p1+p0,q=k*q1+q0;out.push({term:k,num:p,den:q});[p0,p1,q0,q1]=[p1,p,q1,q]}return out}
export function dft(values){const n=values.length;return values.map((_,k)=>values.reduce(([x,y],v,j)=>{const [a,b]=Array.isArray(v)?v:[v,0],t=-2*Math.PI*j*k/n;return [x+a*Math.cos(t)-b*Math.sin(t),y+a*Math.sin(t)+b*Math.cos(t)]},[0,0]))}
