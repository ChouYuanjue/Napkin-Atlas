import assert from 'node:assert/strict';
import {product} from '../site/edition/labs/cup-product-ring-lab.js';
import {intersection} from '../site/edition/labs/ideal-variety-dictionary.js';
import {opens} from '../site/edition/labs/zariski-distinguished-open.js';
import {point,residual,affine} from '../site/edition/labs/projective-cone-charts.js';
import {roots,pascal} from '../site/edition/labs/bezout-hilbert-pascal.js';
import {lift,poles} from '../site/edition/labs/hyperbola-pullback-lab.js';
import {glue,germ} from '../site/edition/labs/sheaf-gluing-stalks.js';
import {equivalent} from '../site/edition/labs/localization-primes-lab.js';
import {rings,closure} from '../site/edition/labs/spec-krull-closure.js';
import {data} from '../site/edition/labs/spec-gallery-2d.js';
import {gaussian,fiber} from '../site/edition/labs/scheme-morphism-fibers.js';
import {witness,extend} from '../site/edition/labs/cauchy-hamel-zorn-climber.js';
let checks=0;function eq(a,b){assert.deepEqual(a,b);checks++}function near(a,b){assert.ok(Math.abs(a-b)<1e-7);checks++}function ok(x){assert.ok(x);checks++}
for(let pair of ['ℂP² / S² ∨ S⁴','ℝP² / S¹ ∨ S²']){eq(product(pair,1,1),'β');eq(product(pair,1,1,true),'0')}
eq(product('T² / S¹ ∨ S¹ ∨ S²',1,2),'β');eq(product('T² / S¹ ∨ S¹ ∨ S²',2,1),'−β');
eq(intersection(0,1).xy,[[0,0]]);eq(intersection(0,2).xy,[[-1,1],[1,1]]);eq(intersection(1,2).xy,[]);eq(intersection(1,3).shape,'axis');
const pol=['x','y','x−1','y−x²'];for(let f of pol)for(let g of pol)for(let x=-3;x<=3;x++)for(let y=-3;y<=3;y++)eq(opens(f,g,x,y,'D(f) ∩ D(g)'),opens(f,g,x,y,'D(f)')&&opens(f,g,x,y,'D(g)'));
for(let x=-3;x<=3;x++)for(let y=-3;y<=3;y++)eq(opens('x','y',x,y,'D(x) ∪ D(y)'),x!==0||y!==0);
for(let c of ['Circle / cone','Parabola','Cuspidal cubic'])for(let t=0;t<=180;t++){let q=point(c,t*Math.PI/180);near(residual(c,q),0);for(let chart of ['x=1','y=1','z=1']){let a=affine(q,chart),b=affine(q.map(x=>x*2),chart);if(a)a.forEach((x,i)=>near(x,b[i]));else eq(b,null)}}eq(affine(point('Parabola',0),'y=1'),[0,0]);
for(let d of [2,3])for(let m=-4;m<=4;m+=.25)for(let b=-4;b<=4;b+=.25){let r=roots(d,m,b);eq(r.r.reduce((s,[x,n])=>s+n,0)+r.complex,d);for(let [x,n] of r.r){near(x**d-m*x-b,0);if(n>1)near(d*x**(d-1)-m,0)}}
for(let k=0;k<40;k++)near(pascal(Array.from({length:6},(_,i)=>(i*60+15*Math.sin(i+k))*Math.PI/180)).error,0);
eq(lift([0],0),null);for(let i=-20;i<=20;i++){let x=i/7+0.05;near(lift([0,1,-1],x)*x*(x-1)*(x+1),1)}eq(poles('t²',1),['-1','1']);
eq(glue('Constant',false,1,2),{agree:true,glue:false});eq(glue('Locally Constant',false,1,2),{agree:true,glue:true});eq(glue('Holomorphic',true,1,2),{agree:false,glue:false});ok(germ(1.5,.5,0));ok(!germ(1,.5,.5));
eq(equivalent(3,0,1,1,2,12),4);eq(equivalent(1,0,1,1,2,12),null);
for(let [mod,f] of [[12,2],[60,5]])for(let a=-15;a<=15;a++)for(let b=-15;b<=15;b++){let w=equivalent(a,b,1,1,f,mod);if(w!==null)eq(Math.abs(w*(a-b))%mod,0)}
eq(closure(rings['ℤ'],0),[0,1,2,3,4]);eq(closure(rings['ℂ[x,y]/(xy)'],0),[0,2,3]);eq(data['Spec ℤ[x]'][5][1],'𝔽₉');ok(data['Spec k[x]/(x³−5x²) (char 0)'][0][2].includes('ε²'));
for(let p of [2,3,5,7,11,13,17,19,23,29]){let r=gaussian(p);eq(r.points.reduce((n,a)=>n+a[2]*(r.points.length===1&&p!==2?2:1),0),2)}eq(gaussian(2).points[0][2],2);eq(gaussian(5).points.length,2);eq(fiber('ℂ[y] → ℂ[x], y↦x²',0).points[0][2],2);eq(fiber('ℤ → ℤ[1/6]',2).points.length,0);
let r=witness();ok(r.lower>0);ok(r.upper<1);ok(r.fNum>9000n*r.fDen);eq(extend('ℕ with usual order',[0,1,2],0),[0,1,2,3]);eq(extend('Finite branching tree',[0,2,4],1),[0,2,4]);
console.log('PASS: 12 algebraic geometry/set theory labs; '+checks+' mathematical assertions.');