import assert from 'node:assert/strict';
import {primes,leg,splitType} from '../site/edition/labs/chebotarev-frobenius-density.js';
import {rays,form} from '../site/edition/labs/ray-class-artin-map.js';
import {cells,crossing} from '../site/edition/labs/surface-gluing-cw.js';
import {freeWord,cuts} from '../site/edition/labs/fundamental-group-loops.js';
import {degree,loopValue,boundary as ray} from '../site/edition/labs/brouwer-fta-winding.js';
import {natural,yoneda} from '../site/edition/labs/naturality-yoneda-lab.js';
import {chase} from '../site/edition/labs/snake-lemma-chaser.js';
import {complex,boundary,filling} from '../site/edition/labs/simplicial-boundary-lab.js';
import {mapData,homology} from '../site/edition/labs/mayer-vietoris-stepper.js';
import {local,excision,pinchExcision} from '../site/edition/labs/excision-local-homology.js';
import {cellular} from '../site/edition/labs/cellular-homology-calc.js';
import {coboundary,uct} from '../site/edition/labs/cochain-ext-lab.js';
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} vs ${b}`);
let parts={};for(const p of primes(500)){let type=splitType('x³ − 2',p);if(type)parts[type]=(parts[type]||0)+1;for(const q of [3,5,7,11,13])if(q!==p&&p!==2)assert.equal(leg(p,q),leg(q%4===1?q:-q,p));if(![2,5].includes(p))assert.equal(!!form(p),[1,9].includes(p%20));}assert.equal(Object.values(parts).reduce((s,v)=>s+v,0),93);assert.ok(Object.values(parts).every(n=>n>0));assert.deepEqual(form(29),[3,2]);assert.equal(form(3),null);assert.equal(rays(8,false).length,2);assert.equal(rays(8,true).length,4);
for(const [w,vef] of [['abAB',[1,2,1]],['abaB',[1,2,1]],['abab',[2,2,1]],['aa',[1,1,1]],['axbX',[2,3,1]],['axbx',[2,3,1]],['*',[1,0,1]]]){let {V,E,F}=cells(w);assert.deepEqual([V,E,F],vef)}
assert.deepEqual(cells('abab').classes,[[0,2],[1,3]]);let p=crossing('abaB',0,.26,-.02,35),q=crossing('abaB',0,.26,.02,35);near(q.pos[0],-p.pos[0]);near(q.vel[0],-p.vel[0]);near(q.vel[1],p.vel[1]);assert.equal(freeWord('abAB'),'abAB');assert.equal(freeWord('abAB','a'),'');assert.equal(freeWord('abAB','b'),'');assert.equal(freeWord('ab','a'),'b');assert.deepEqual(cuts(0),[.25,.5]);assert.deepEqual(cuts(1),[.5,.75]);
for(const r of [0,.3,.99,1,1.01,4])assert.equal(degree('z³ − 1',r),r===1?null:r>1?3:0);let z=loopValue('z³ − 1',1,0);near(Math.hypot(...z),0);assert.equal(ray([0,0],[0,0]),null);for(const p of [[.3,.5],[-.6,-.2],[1,0]]){let b=p.map(x=>x/2),q=ray(p,b);near(Math.hypot(...q),1);near((q[0]-b[0])*(p[1]-b[1])-(q[1]-b[1])*(p[0]-b[0]),0)}
assert.equal(natural([0,-1,1,0]).defect,0);assert.ok(natural([1,1,0,1]).defect>0);assert.deepEqual([0,1,2].map(yoneda),[[0,1,0],[1,0,1],[2,1,0]]);
for(let m of [2,3,6])for(let k of [2,3,6])for(let c=0;c<m;c++){let r=chase(m,k,c);if(c*k%m){assert.equal(r,null);continue}for(let a=-4;a<=4;a++){let v=chase(m,k,c,a);assert.equal(v.coset,r.coset);assert.equal(v.pre*m,v.image);assert.equal(v.pre-r.pre,k*a)}}
for(const name of ['Annulus','Filled triangle','Punctured square']){let g=complex(name),outer=g.edges.map(()=>0),inner=[...outer];g.outer.forEach(([j,s])=>outer[j]+=s);g.inner.forEach(([j,s])=>inner[j]+=s);assert.ok(boundary(g,1,outer).every(x=>!x));assert.equal(filling(g,outer)!==null,name==='Filled triangle');if(name==='Annulus'){assert.equal(filling(g,inner),null);assert.deepEqual(filling(g,outer.map((x,i)=>x-inner[i])),g.faces.map(()=>1))}let f=g.faces.map((_,i)=>i%3-1);assert.ok(boundary(g,1,boundary(g,2,f)).every(x=>!x))}
for(const [sp,b] of [['Circle S¹',[1,1,0]],['Sphere S²',[1,0,1]],['Figure eight',[1,2,0]],['Torus T²',[1,2,1]],['Klein bottle',[1,1,0]]])assert.deepEqual([0,1,2].map(n=>homology(sp,n).free),b);assert.deepEqual(homology('Klein bottle',1).torsion,[2]);assert.equal(mapData('Torus T²',1).rank,1);
assert.deepEqual(local('Closed half-plane',0,0),[0,0]);assert.deepEqual(local('Closed half-plane',0,.01),[2,1]);assert.deepEqual(local('Y-junction',0,0),[1,2]);assert.deepEqual(excision('Boundary S¹',.5,.01),{hyp:false,result:'zero'});assert.deepEqual(excision('Boundary collar',.82,.04),{hyp:true,result:'unchanged'});assert.equal(excision('Boundary collar',.66,.07).result,'not inferred');assert.deepEqual(pinchExcision('Inside collar'),{hyp:true,before:2,after:2});assert.deepEqual(pinchExcision('Pinch point'),{hyp:false,before:2,after:0});
for(const [space,n,p,q,expected] of [['ℝP²',2,0,0,[[1,0],[0,2],[0,0]]],['ℝP³',2,0,0,[[1,0],[0,2],[0,0],[1,0]]],['Attach aᵖbᑫ',2,6,4,[[1,0],[1,2],[0,0]]],['Torus',2,0,0,[[1,0],[2,0],[1,0]]],['ℂP²',2,0,0,[[1,0],[0,0],[1,0],[0,0],[1,0]]]]){let c=cellular(space,n,p,q);assert.deepEqual(c.h.map(x=>[x.free,x.torsion]),expected);assert.equal(c.chi,c.h.reduce((s,x,k)=>s+(-1)**k*x.free,0))}
assert.deepEqual(uct(0,0,2,'ℤ'),{hom:[],ext:['ℤ/2']});assert.deepEqual(uct(1,6,4,'ℤ/2'),{hom:['ℤ/2','ℤ/2'],ext:['ℤ/2']});assert.deepEqual(uct(0,6,4,'ℚ'),{hom:[],ext:[]});let d=coboundary([[0,1],[1,2],[2,0]],[1,-3,4]);assert.equal(d.reduce((s,x)=>s+x),0);
console.log('PASS: 12 chapters: unramified types, reciprocity, Artin classes, polygon CW, homotopy, naturality, snake chase, exact chain fillings, MV, excision, cellular homology and UCT.');
