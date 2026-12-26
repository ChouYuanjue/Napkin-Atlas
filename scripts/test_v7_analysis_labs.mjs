
import assert from 'node:assert/strict';
import {oracle,amplitudes} from '../site/edition/labs/deutsch-jozsa-interference.js';
import {rearrange,sequence} from '../site/edition/labs/riemann-rearrangement-limsup.js';
import {expansion} from '../site/edition/labs/padic-ultrametric-tree.js';
import {f,df,mvt} from '../site/edition/labs/secant-mvt-smoothness.js';
import {coefficients,polyval,fun} from '../site/edition/labs/taylor-radius-nonanalytic.js';
import {partition} from '../site/edition/labs/riemann-tagged-mesh.js';
import {evaluate,integral} from '../site/edition/labs/cauchy-integral-boundary.js';
import {argCount,imageLoop} from '../site/edition/labs/argument-principle-winding.js';
import {lift} from '../site/edition/labs/branch-cut-monodromy.js';
import {braid} from '../site/edition/labs/braid-commutator-quintic.js';
import {closure,cantor,staircase} from '../site/edition/labs/sigma-algebra-cantor-devil.js';
let checks=0;const eq=(a,b)=>{checks++;assert.deepEqual(a,b)}, ok=(v)=>{checks++;assert.ok(v)}, near=(a,b,tol=1e-9)=>{checks++;assert.ok(Math.abs(a-b)<=tol, String(a)+' vs '+String(b))};
for(const n of [2,3]){const N=2**n;for(let m=0;m<2**N;m++){const truth=oracle(n,'Custom balanced',m),ones=truth.reduce((a,b)=>a+b);if(ones&&ones!==N&&ones!==N/2)continue;
 for(let step=0;step<=4;step++){const a=amplitudes(truth,step);near(a.reduce((s,x)=>s+x*x,0),1);if(step>=3)near(a[0]**2,ones===N/2?0:1)}
}}
for(const target of [-2,-.1,.5,1,1.5,3]){const a=rearrange(target,50000);let last=Infinity;for(const k of a.crossings){ok(Math.abs(k.sum-target)<=Math.abs(k.term)+1e-11);last=Math.abs(k.sum-target)}for(let i=0;i<a.envelope.length;i++)if(a.envelope[i]!=null)ok(Math.abs(a.values[i]-target)<=a.envelope[i]+1e-11);ok(last<.03);near(a.values.at(-1),target,.03)}eq(rearrange(1.5,7).crossings[0].i,3);near(rearrange(1.5,7).values[3],23/15);near(sequence('Alternating tail',100),1.01);near(sequence('Alternating tail',101),-1+1/101);
for(const p of [2,3,5,7])for(let a=-12;a<=12;a++)for(let b=1;b<12;b++){const q=expansion(a,b,p,5);if(!a){eq(q.norm,0);continue}let A=a,B=b;while(A%p===0)A/=p;while(B%p===0)B/=p;
 eq(((q.unit*B-A)%p**5+p**5)%p**5,0);ok(q.digits.every(d=>Number.isInteger(d)&&d>=0&&d<p));}
eq(expansion(-1,2,3,5).digits,[1,1,1,1,1]);eq(expansion(1,3,3,5).v,-1);
for(const k of ['x³','|x|','x² sin(1/x)','x sin(1/x)'])for(const [a,b] of [[-.8,1],[.1,.9],[-1.3,-.2],[0,1]]){const q=mvt(k,a,b);for(const x of q.points){ok(a<x&&x<b);near(df(k,x),q.m,1e-6)}if(q.guaranteed)ok(q.points.length>0)}eq(mvt('|x|',-1,1).guaranteed,false);near(f('x² sin(1/x)',1e-6)/1e-6,0,1e-6);
for(const k of ['1/(1−x)','exp(x)','sin(x)','1/(1+x²)','Flat function'])for(const p of [-1,-.25,0,.25,1]){const a=coefficients(k,p,12);if(!a.length){eq(k,'1/(1−x)');eq(p,1);continue}near(polyval(a,0),fun(k,p));if(k==='Flat function'&&p===0){ok(a.every(x=>x===0));continue}near(polyval(a,.0001),fun(k,p+.0001),1e-9)}
eq(coefficients('1/(1+x²)',0,4).map(x=>x||0),[1,0,-1,0,1]);
for(const n of [2,5,16]){const cuts=Array.from({length:n+1},(_,i)=>i/n);for(const k of ['x²','sin(πx)','Jump at ½','Dirichlet 𝟙ℚ'])for(const rule of ['Left','Right','Upper','Lower','Midpoint','Drag tags','Irrational interior']){const q=partition(k,cuts,rule);ok(q.L<=q.sum+1e-12&&q.sum<=q.U+1e-12);near(q.mesh,1/n);if(k==='Dirichlet 𝟙ℚ'){near(q.U-q.L,1);near(q.sum,rule==='Lower'||rule==='Irrational interior'?0:1)}}near(partition('x²',cuts,'Midpoint').sum,1/3-1/(12*n*n))}
for(const k of ['z²','exp(z)','1/(z−2.5)'])for(const R of [.6,1,2])for(const a of [[0,0],[R*.4,R*.1]]){const x=evaluate(k,a),q=integral(k,a,R,256);near(Math.hypot(q[0]-x[0],q[1]-x[1]),0,1e-10)}
ok(Math.abs(integral('exp(z)',[.96,0],1,8)[0]-Math.exp(.96))>.01);
for(const k of ['z²','exp(z)','1/(z−2.5)'])for(const R of [.6,1,1.8,1.9])for(const a of [[R*.65,0],[0,R*.65],[R*.5,R*.4]]){const z=evaluate(k,a),err=M=>{const q=integral(k,a,R,M);return Math.hypot(q[0]-z[0],q[1]-z[1])};ok(err(64)<1e-4);ok(err(64)<err(16))}
const w=pts=>{let t=0;for(let i=1;i<pts.length;i++){const [a,b]=pts[i-1],[c,d]=pts[i];t+=Math.atan2(a*d-b*c,a*c+b*d)}return t/(2*Math.PI)};
for(const [zeros,pole,expect] of [[[[0,0],[.4,0]],[2,0],2],[[[0,0],[2,0]],[.5,0],0],[[[1.5,.2],[1.8,-.2]],[.2,.1],-1],[[[0,0],[2,0]],[0,0],0]]){eq(argCount(zeros,pole,[0,0],1).w,expect);near(w(imageLoop(zeros,pole,[0,0],1)),expect)}
eq(argCount([[1,0],[2,0]],[0,0],[0,0],1).boundary,true);
for(const k of ['√z','∛z','log z','√(z(z−1))'])for(const [ctr,r] of [[[0,0],.4],[[.5,0],.85],[[1,0],.4]]){const q=lift(k,ctr,r,Math.PI),start=q.points[0],end=q.points.at(-1),d=k==='∛z'?3:2,expected=k==='log z'?[start[0],start[1]+2*Math.PI*q.w]:[start[0]*Math.cos(q.w*2*Math.PI/d)-start[1]*Math.sin(q.w*2*Math.PI/d),start[0]*Math.sin(q.w*2*Math.PI/d)+start[1]*Math.cos(q.w*2*Math.PI/d)];near(Math.hypot(end[0]-expected[0],end[1]-expected[1]),0);};eq(lift('√z',[1,0],1,0).touch,true);
const comm=[0,1,2,3],q=braid(comm,4);eq(q.phase,0);ok(!q.order.every((v,i)=>v===i)&&q.order.slice(3).join()==='3,4');eq(braid([...comm,...comm,...comm],12).order,[0,1,2,3,4]);for(let j=0;j<=80;j++){const z=braid(comm,j/20).z;for(let i=0;i<5;i++)for(let k=0;k<i;k++)ok(Math.hypot(z[i][0]-z[k][0],z[i][1]-z[k][1])>.99)}
for(let i=0;i<16;i++)for(let j=0;j<16;j++){const q=closure([i,j]);eq(q.family.length,2**q.atoms.length);for(const a of q.family){ok(q.family.includes(15^a));for(const b of q.family)ok(q.family.includes(a|b))}}eq(closure([1,6]).family.length,8);
for(let k=0;k<=6;k++){const c=cantor(k);eq(c.length,2**k);near(c.reduce((s,[a,b])=>s+b-a,0),(2/3)**k);near(staircase(1/3,k||1),.5);let prev=-1;for(let i=0;i<=100;i++){const f=staircase(i/100,k);ok(f>=prev-1e-12);prev=f}}console.log('PASS: 11 independent mathematical models; '+checks+' exact/tolerance checks.');
