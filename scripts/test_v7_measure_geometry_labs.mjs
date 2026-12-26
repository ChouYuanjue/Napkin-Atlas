import assert from 'node:assert/strict';
import {cover} from '../site/edition/labs/outer-measure-cover.js';
import {sums} from '../site/edition/labs/lebesgue-horizontal-slicing.js';
import {integrals,sequence} from '../site/edition/labs/fatou-dct-witch-hat.js';
import {character,sum} from '../site/edition/labs/pontryagin-dual-compass.js';
import {sample,zeroMissTail} from '../site/edition/labs/lln-skeleton-st-petersburg.js';
import {law,conditional} from '../site/edition/labs/martingale-optional-stopping.js';
import {probe} from '../site/edition/labs/total-derivative-tangent.js';
import {circulation} from '../site/edition/labs/angle-form-closed-exact.js';
import {stokes} from '../site/edition/labs/stokes-cell-pullback.js';
import {regular,critical,transportFrame} from '../site/edition/labs/manifold-charts-regular-val.js';
import {charts,reduce} from '../site/edition/labs/riemann-sphere-torus-atlas.js';
import {fibers,realFiber} from '../site/edition/labs/holomorphic-degree-fibers.js';
const near=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<tol,`${a} vs ${b}`);let cases=0;
for(const shape of ['Unit disk','Ellipse','Cantor × [0,1]']){let last=[0,4];for(let k=1;k<=5;k++){const z=cover(shape,k);assert.ok(z.lo<=z.exact&&z.hi>=z.exact&&z.lo>=last[0]&&z.hi<=last[1]);assert.ok(z.a<=z.b&&z.b<=z.E);near(z.E,1);last=[z.lo,z.hi];cases++}}
for(const [f,expect] of [['x²',1/3],['sin(πx)',2/Math.PI],['Capped 1/√x',1.75],['Indicator of ℚ',0]]){for(let n of [2,4,8,16,32]){const q=sums(f,n);near(q.exact,expect);assert.ok(q.right>=0&&q.right<=expect+1e-10);if(n===32&&q.left!==null)near(q.left,expect,.003);if(f==='Indicator of ℚ'){assert.equal(q.left,null);near(q.right,0)}cases++}}
for(const k of [1,3,10,50]){assert.deepEqual(integrals('Witch’s hat',k),[1,0]);assert.deepEqual(integrals('Escaping mass',k),[1,0]);assert.equal(integrals('Sliding tail',k)[0],Infinity);let a=integrals('Dominated sine',k);assert.ok(a[0]<=a[1]+1e-10);for(let j=1;j<20;j++)assert.ok(sequence('Dominated sine',k,j/20)<=Math.sqrt(j/20)+1e-12);cases+=4}
near(integrals('Dominated sine',50)[0],2/3,.0001);
for(let i=0;i<6;i++)for(let j=0;j<24;j++){let x=i<3?j%[8,6,7][i]:i===5?j-10:.07*j,y=i<3?2:i===5?3:.15,k=i<4?2:.314;let c=character(i,sum(i,x,y),k),a=character(i,x,k),b=character(i,y,k);near(c[0],a[0]*b[0]-a[1]*b[1]);near(c[1],a[0]*b[1]+a[1]*b[0]);cases++}
for(const name of ['Biased coin (p = 0.6)','Immortal skeleton','St. Petersburg variation']){const z=sample(name,5000,7391);assert.deepEqual(z.xs,sample(name,5000,7391).xs);near(z.means.at(-1),z.xs.reduce((a,b)=>a+b,0)/5000);if(name.startsWith('Immortal'))assert.equal(z.xs[0],1);if(name.startsWith('Biased'))near(z.means.at(-1),.6,.04);if(name.startsWith('St.'))assert.ok(z.xs.every(x=>Number.isInteger(Math.log2(Math.abs(x)))));cases++}
for(let N=1;N<=5000;N+=137){for(let k0 of [1,Math.max(1,Math.floor(N/2)),N]){let pr=1;for(let k=k0;k<=N;k++)pr*=1-1/k;near(zeroMissTail(k0,N),pr);cases++}}
for(let cap of [100,1000,Infinity])for(let k=1;k<=6;k++)for(let f of [1,2]){let z=law(cap,k,f);near(z.reduce((t,o)=>t+o.prob,0),1);let m=z.reduce((t,o)=>t+o.prob*o.value,0);if(f===1)near(m,0);else assert.ok(m<0);cases++}
const leaves=[3,5,-2,6,11,3,-8,8];const c=conditional(leaves,2),b=conditional(leaves,1);near((c[0]+c[1])/2,b[0]);near((c[2]+c[3])/2,b[1]);near(conditional(leaves,0)[0],leaves.reduce((a,b)=>a+b)/8);
for(let k=0;k<3;k++)for(let h of [1,.1,.01,.0001]){let z=probe(k,0,0,Math.PI/4,h);if(k===2)near(z.err,.5/h);else if(k===0)near(z.err,h);cases++}
near(circulation(0,0,1),2*Math.PI);near(circulation(1.5,0,1),0);assert.equal(circulation(1,0,1),null);
for(let m=0;m<3;m++)for(let f=0;f<4;f++)for(let n of [1,2,4,8]){const z=stokes(m,f,n,.31);near(z.boundary,z.area,1e-6);cases++}
for(let i=0;i<3;i++){for(const x of critical(i))assert.equal(regular(i,x),false);assert.equal(regular(i,.3),true);cases++}near(transportFrame(2*Math.PI,true)[0],-1);near(transportFrame(2*Math.PI,false)[0],1);
for(const anti of [true,false])for(const t of [0,.3,1.1]){let x=.8*Math.cos(t),y=.8*Math.sin(t),z=.6,q=charts(x,y,z,anti);let d=q.north[0]**2+q.north[1]**2;near(q.south[0],q.north[0]/d);near(q.south[1],q.north[1]*(anti?1:-1)/d);cases++}
assert.equal(charts(0,0,1).north,null);assert.equal(charts(0,0,-1).south,null);assert.equal(reduce([1,2],[1,0],[2,0]),null);let rr=reduce([7,-2],[1,.2],[-.1,1]);near(rr.point[0]+rr.i-.1*rr.j,7);near(rr.point[1]+.2*rr.i+rr.j,-2);
const mul=([a,b],[c,d])=>[a*c-b*d,a*d+b*c],add=([a,b],[c,d])=>[a+c,b+d],pow=(z,k)=>Array.from({length:k}).reduce(a=>mul(a,z),[1,0]);function evalMap(m,z,k){if(m===0)return pow(z,k);if(m===1)return add(pow(z,5),[1,0]);if(m===2)return mul(add(z,[-1,0]),pow(add(z,[-2,0]),2));const [a,b]=pow(z,2);return[a/(a*a+b*b),-b/(a*a+b*b)]}
for(let m=0;m<4;m++)for(let target of [null,[0,0],[.25,.42],[-.75,.1],[1,1],[.98,0],[4/27,0],[1,0]]){const z=fibers(m,target,3);assert.equal(z.points.reduce((t,v)=>t+v.m,0),z.degree);for(let {z:p} of z.points)if(p&&target){let v=evalMap(m,p,3);near(v[0],target[0],1e-7);near(v[1],target[1],1e-7)}cases++}
assert.deepEqual(fibers(2,[0,0]).points.map(p=>p.m),[1,2]);assert.equal(realFiber(0),null);assert.equal(realFiber(1).length,1);assert.equal(realFiber(.6).length,2);assert.equal(realFiber(1.2).length,0);
console.log('12 labs: '+cases+' parameter cases plus boundary, exact-value and replay checks passed.');
