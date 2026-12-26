import assert from 'node:assert/strict';
import {analyse as ch} from '../site/edition/labs/cayley-hamilton-wedge.js';
import {orth} from '../site/edition/labs/gram-schmidt-orthogonalizer.js';
import {analyse as vote,presets} from '../site/edition/labs/boolean-fourier-arrow.js';
import {analyse as spec} from '../site/edition/labs/adjoint-spectral-normal.js';
import {burnside,conjugate} from '../site/edition/labs/burnside-conjugacy-lab.js';
import {candidates,inspect} from '../site/edition/labs/sylow-simple-sieve.js';
import {smith} from '../site/edition/labs/smith-normal-abelian.js';
import {split} from '../site/edition/labs/s3-subrep-splitter.js';
import {average,dims} from '../site/edition/labs/maschke-wedderburn-lab.js';
import {analyse as chars,groups} from '../site/edition/labs/character-table-decomposer.js';
import {analyse as gdet,determinant} from '../site/edition/labs/frobenius-group-det.js';
import {born,joint} from '../site/edition/labs/qubit-pauli-entanglement.js';
import {range,dot,perms,cycle,comp,inv} from '../site/edition/labs/_core/linear-rep-kit.js';
let checks=0;const ok=v=>{assert.ok(v);checks++},near=(a,b)=>ok(Math.abs(a-b)<1e-8),eq=(a,b)=>{assert.deepEqual(a,b);checks++};
for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++)for(let c=-2;c<=2;c++)for(let d=-2;d<=2;d++)eq(ch(a,b,c,d,-.75,1.5).pts.at(-1),[0,0]);
for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++){const R=orth([1,2],[a,b]);eq(R.dependent,a*2===b);if(!R.dependent){near(dot(...R.unit),0);near(dot(R.unit[0],R.unit[0]),1);near(dot(R.unit[1],R.unit[1]),1)}}
for(let f=0;f<256;f++){const v=vote(range(8).map(i=>f>>i&1?1:-1));near(v.energy,1);near(v.paradox/216,v.formula)}eq(vote(presets.Majority).paradox,12);eq(vote(presets['Dictator 1']).paradox,0);
const ct=spec([1,0,0,0,0,1,0,0]);eq(ct.plain.flat(2).map(Math.abs),Array(8).fill(0));eq(ct.gram.flat(2).map(Math.abs),[2,0,0,0,0,0,0,0]);const sh=spec([1,0,1,0,0,0,1,0]);ok(!sh.normal);near(sh.angle,0);for(const preset of [[1,0,0,1,0,-1,2,0],[0,0,-1,0,1,0,0,0],[0,0,0,0,0,0,0,0]]){const d=spec(preset);ok(d.normal);near(d.angle,90)}
eq(burnside(0,2).total,20n);eq(burnside(1,3).total,198n);eq(burnside(3,2).total,300n);for(const p of perms(range(5)))for(const q of perms(range(5))){eq(comp(conjugate(p,q),p),comp(p,q))}
eq(candidates(56).map(x=>x.list),[[1,7],[1,8]]);ok(inspect(56).reason.some(x=>x.includes('only be one')));eq(inspect(60,{2:5,3:10,5:6}).reason,[]);ok(inspect(8).reason.length>0);ok(!inspect(7).reason.length);
const prod=(A,B)=>A.map(row=>B[0].map((_,j)=>row.reduce((s,x,k)=>s+x*B[k][j],0n))),abs=n=>n<0n?-n:n,gcd=(a,b)=>b?gcd(b,a%b):abs(a);let seed=1489,next=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed%11-5};
for(let k=0;k<200;k++){let n=2+k%2,M=range(n).map(()=>range(n).map(()=>BigInt(next()))),{A,U,V}=smith(M);eq(prod(prod(U,M),V),A);eq(abs(determinant(U)),1n);eq(abs(determinant(V)),1n);eq(A[0][0],M.flat().reduce(gcd,0n));for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(i!==j)eq(A[i][j],0n);for(let i=1;i<n;i++){ok(A[i][i]>=0n);if(A[i-1][i-1])eq(A[i][i]%A[i-1][i-1],0n);else eq(A[i][i],0n)}}
eq(smith([[4,2],[2,4]]).A,[[2n,0n],[0n,6n]]);
for(let p of perms(range(3))){let x=split([4,2,-3],p);near(x.gw.reduce((a,b)=>a+b),0);eq(x.gt,[1,1,1]);eq(x.v2,x.gt.map((v,i)=>v+x.gw[i]))}
for(let g of ['S₃','C₃'])for(let n=-8;n<=8;n++){const x=average(g,n/4);near(x.err,0);x.A.flat().forEach(v=>near(v,1/3))}eq(Object.values(dims).map(d=>d.reduce((s,n)=>s+n*n,0)),[3,6,8,10,8,12,24]);
for(const g of groups){const n=chars(g,0,0).names.length;for(let i=0;i<n;i++)for(let j=0;j<n;j++){let a=chars(g,i,j);a.inner.forEach((v,k)=>near(v,k===0&&i===j?1:0));a.multiplicities.forEach(c=>{ok(c.slice(1).every(x=>!x));ok(c[0]>=0&&Number.isInteger(c[0]))});eq(a.values[0][0],a.multiplicities.reduce((s,c,k)=>s+c[0]*a.cs[k][0][0],0))}}
eq(chars('S₃',2,2).multiplicities.map(a=>a[0]),[1,1,1]);
for(const g of ['C₂','C₃','C₄','V₄','S₃'])for(let i=0;i<80;i++){let a=gdet(g,range(6).map(next));eq(a.det,a.product)}
for(let axis of ['X','Y','Z'])for(let theta of range(13))for(let phi of range(8)){const d=born(theta*Math.PI/12,phi*Math.PI/4,axis);ok(d.plus>=0&&d.plus<=1);near(d.v.reduce((s,x)=>s+x*x,0),1)}near(born(0,0,'Z').plus,1);near(born(Math.PI/2,Math.PI/2,'Y').plus,1);for(const a of ['X','Y','Z'])eq(joint('Singlet',a),{det:.5,p:[0,.5,.5,0]});eq(joint('Product |01⟩','Z').p,[0,1,0,0]);
console.log('PASS: 12 linear/representation labs, '+checks+' mathematical assertions.');