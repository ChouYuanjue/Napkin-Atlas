import assert from 'node:assert/strict';
import {curve,differential} from '../site/edition/labs/plane-curve-charts-infinity.js';
import {form,integral} from '../site/edition/labs/complex-one-form-quiver.js';
import {basis,balance} from '../site/edition/labs/riemann-roch-divisor-lab.js';
import {glue} from '../site/edition/labs/line-bundle-twist-studio.js';
import {algebraic} from '../site/edition/labs/minimal-poly-conjugates.js';
import {embedding} from '../site/edition/labs/ring-of-integers-lattice.js';
import {ideal} from '../site/edition/labs/dedekind-kummer-factorer.js';
import {classInfo} from '../site/edition/labs/minkowski-mousetrap-classgrp.js';
import {powerUnit} from '../site/edition/labs/pell-unit-hyperbola.js';
import {correspondence} from '../site/edition/labs/galois-correspondence-lattice.js';
import {field} from '../site/edition/labs/finite-field-frobenius.js';
import {splitting} from '../site/edition/labs/ramification-efg-tower.js';
import {ringInfo,quadratic,primes} from '../site/edition/labs/_core/geometry-number-kit.js';
let checks=0;const eq=(a,b)=>{assert.deepEqual(a,b);checks++},near=(a,b,t=1e-9)=>{assert.ok(Math.abs(a-b)<=t,'expected '+a+' ≈ '+b);checks++},ok=x=>{assert.ok(x);checks++};
for(let t=-2;t<=2;t+=.1)for(const m of ['circle','cross','cubic'])for(const c of [-.7,0,.7]){const [x,y]=curve(m,t,-1,c);near(m==='circle'?x*x+y*y-1:m==='cross'?x*x-y*y:y*y-x*x*x+x-c,0,1e-9)}
eq(differential('circle',[1,0]),[2,0]);eq(differential('cross',[0,0]),[0,-0]);
for(const m of ['dz','2z','barz','dbar']){const v=[.3,.9],z=[1.5,-2],w=form(m,z,v),iw=form(m,z,[-v[1],v[0]]);near(iw[0],(m==='dbar'?1:-1)*w[1]);near(iw[1],(m==='dbar'?-1:1)*w[0])}
for(const b of [[1,4],[-.5,-2],[1,0]]){const I=integral('2z',[[1,1],b,[3,-2]]);near(I[0],5);near(I[1],-14)}
eq(integral('barz',[[0,0],[1,0],[1,1],[0,1],[0,0]]),[0,2]);
eq(balance(0,[-1,4,5]),{d:8,diff:9,l:9,k:0});eq(basis(-1,4,5).length,9);ok(basis(-1,4,5)[0].includes('(z−i)^(-4)'));eq(balance(2,[0,0,1]).l,null);
for(let a=-3;a<4;a++)for(let b=-3;b<4;b++)for(let c=-3;c<4;c++){const x=balance(0,[a,b,c]);eq(x.l-x.k,x.diff);eq(basis(a,b,c).length,x.l)}
for(let k=-2;k<=2;k++)for(let z=.3;z<3;z+=.21){let c=Array.from({length:Math.max(0,k+1)},(_,i)=>i+1),f=glue(k,z,c);near(f.yt,f.reverse)}
const cmul=([a,b],[c,d])=>[a*c-b*d,a*d+b*c],cval=(coeff,z)=>coeff.reduceRight(([a,b],v)=>{const w=cmul([a,b],z);return [v+w[0],w[1]]},[0,0]);
for(let mode of ['sqrt2','i','cubic','root','sum','non','mix'])for(let l=-3;l<=3;l++)for(let p of [3,5,7,11]){let x=algebraic(mode,l,p);eq(x.coeff.length-1,x.roots.length);for(let z of x.roots)near(Math.hypot(...cval(x.coeff,z)),0,5e-9)}
for(const d of [-7,-5,-3,-1,2,3,5,7,13])for(let a=-4;a<=4;a++)for(let b=-4;b<=4;b++)for(let half of [false,quadratic(d).half]){const m=ringInfo(d,a,b,half),xy=embedding(d,a,b,half);near(m.norm,d<0?xy[0]**2+xy[1]**2:xy[0]*xy[1]);near(m.trace,d<0?2*xy[0]:xy[0]+xy[1]);eq(m.norm,m.matrix[0][0]*m.matrix[1][1]-m.matrix[0][1]*m.matrix[1][0])}
eq(ringInfo(5,0,1).norm,-1);eq(ringInfo(5,0,1).trace,1);
function conv(a,b,p){let c=Array(a.length+b.length-1).fill(0);a.forEach((v,i)=>b.forEach((w,j)=>c[i+j]=(c[i+j]+v*w)%p));return c}
for(let k of ['i','-5','-17','7','cubic'])for(let p of primes){let a=ideal(k,p),t=[1];for(let r of a)for(let i=0;i<r.e;i++)t=conv(t,r.g,p);let expect=k==='cubic'?[-2,0,0,1]:[-(k==='i'?-1:+k),0,1];eq(t,expect.map(x=>(x%p+p)%p));eq(a.reduce((n,r)=>n+r.e*r.f,0),expect.length-1)}
eq(ideal('-5',2).map(x=>[x.e,x.f]),[[2,1]]);eq(ideal('-5',3).map(x=>[x.e,x.f]),[[1,1],[1,1]]);
for(const [d,h] of [[-1,1],[-5,2],[-17,4],[-67,1]]){const r=classInfo(d);eq(r.forms.length,h);for(const [a,b,c] of r.forms)eq(b*b-4*a*c,r.disc)}
near(classInfo(-5).M,2*Math.sqrt(20)/Math.PI);eq(classInfo(7).primes,[2]);
for(let d of [2,3,5,6,7,10,11,13])for(let n=-4;n<=6;n++){const a=powerUnit(d,n),[x,y,k]=a.v;eq(x*x-BigInt(d)*y*y,k*k*a.norm);eq(a.norm,n%2===0?1n:a.baseNorm);const t=powerUnit(d,-n).v;eq(x*t[0]+BigInt(d)*y*t[1],k*t[2]);eq(x*t[1]+y*t[0],0n)}
eq(powerUnit(5,3).v,[2n,1n,1n]);eq(powerUnit(5,6).v,[9n,4n,1n]);eq(powerUnit(3,1).norm,1n);
for(const [k,n,count] of [['bi',4,5],['eight',4,5],['five',4,3],['cubic',6,6]]){let z=correspondence(k);eq(z.length,count);for(let a of z){eq(a.degree*a.suborder,n);ok(!!a.field)}}
const S=correspondence('cubic');eq(S.filter(x=>!x.normal).length,3);eq(S.find(v=>v.field==='ℚ(ω)').suborder,3);
for(let q of [4,8,9,16,25]){const z=field(q),fixed=[];for(let a=0;a<q;a++){eq(z.pow(a,q),a);if(z.pow(a,z.p)===a)fixed.push(a);if(a)eq((q-1)%z.order(a),0);for(let b=0;b<q;b++){eq(z.plus(a,b),z.plus(b,a));eq(z.times(a,b),z.times(b,a));eq(z.pow(z.plus(a,b),z.p),z.plus(z.pow(a,z.p),z.pow(b,z.p)));for(let c=0;c<q;c++){eq(z.times(a,z.plus(b,c)),z.plus(z.times(a,b),z.times(a,c)));eq(z.times(a,z.times(b,c)),z.times(z.times(a,b),c))}}}eq(fixed,Array.from({length:z.p},(_,i)=>i))}
eq(field(9).order(4),8);eq(field(9).orbit(4),[4,7]);
for(const k of ['gauss','zeta','split','cubic'])for(const p of primes.filter(x=>x<=23)){let z=splitting(k,p);eq(z.ideals?z.ideals.reduce((n,i)=>n+i.e*i.f,0):z.e*z.f*z.g,{gauss:2,zeta:4,split:6,cubic:3}[k])}
eq(splitting('split',3),{e:6,f:1,g:1});eq(splitting('split',5),{e:1,f:2,g:3});
console.log('12 Labs · '+checks+' deterministic algebra, geometry and source-example invariant checks passed.');
