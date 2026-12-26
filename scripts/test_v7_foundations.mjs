import assert from 'node:assert/strict';
import {cycle} from '../site/edition/labs/primitive-root-iso.js';
import {radial,unwrap} from '../site/edition/labs/homeomorphism-studio.js';
import {reduced,stepWord} from '../site/edition/labs/cayley-word-reducer.js';
import {crt,roots,gcd} from '../site/edition/labs/ideal-quotient-grid.js';
import {divide,normShell} from '../site/edition/labs/gaussian-euclidean-ufd.js';
import {orbit} from '../site/edition/labs/banach-contraction-cauchy.js';
import {inspect} from '../site/edition/labs/finite-topology-axioms.js';
import {minDistance,winding} from '../site/edition/labs/punctured-path-homotopy.js';
import {cover,lebesgue} from '../site/edition/labs/open-cover-compactness.js';
import {basis,interpol} from '../site/edition/labs/lagrange-interpolation-basis.js';
import {matrices,power,rank} from '../site/edition/labs/jordan-staircase-powers.js';
import {algebra} from '../site/edition/labs/dual-covectors-tensors.js';
const near=(x,y,t=1e-10)=>assert.ok(Math.abs(x-y)<t,`${x} ≠ ${y}`);
assert.deepEqual(cycle(7,3),[1,3,2,6,4,5]);assert.deepEqual(cycle(7,2),[1,2,4]);for(let k=0;k<36;k++){near(Math.hypot(...radial(k/36,1)),1);near(Math.max(...radial(k/36,0).map(Math.abs)),1)}near(unwrap(-.001),.999);assert.equal(unwrap(1),0);
for(const [group,abc] of [['Dihedral D₈','rRs'],['Free group F₂','aAbB'],['Klein four V₄','aAbB'],['ℤ/3 × ℤ/4','aAbB']]){
 for(let n=0;n<abc.length**5;n++){let w=Array.from({length:5},(_,j)=>abc[Math.floor(n/abc.length**j)%abc.length]).join(''),r=reduced(w,group);for(let i=0;i<50&&w!==r;i++){w=stepWord(w,group);assert.equal(reduced(w,group),r)}assert.equal(w,r)}
}assert.equal(reduced('srs','Dihedral D₈'),'R');
assert.deepEqual(crt(3,5)[11],[2,1]);assert.equal(new Set(crt(3,5).map(String)).size,15);assert.deepEqual(roots(8),[1,3,5,7]);assert.equal(gcd(6,10),2);
for(let i=-4;i<=4;i++)for(let j=-4;j<=4;j++)for(let k=-3;k<=3;k++)for(let l=-3;l<=3;l++){const q=divide([i,j],[k,l]);if(k||l){assert.ok(q.nr<q.N);assert.deepEqual(q.bq.map((x,m)=>x+q.r[m]),[i,j])}else assert.equal(q,null)}assert.deepEqual(normShell(2),[]);assert.deepEqual(normShell(3),[]);
for(const x of [0,.17,.79,1])for(const mode of ['Cosine on [0,1]','(x + 2)/3']){let p=orbit(mode,x,30),L=mode.startsWith('Cosine')?.7390851332151607:1;assert.ok(Math.abs(p.path.at(-1)-L)<=p.bound+1e-14)}
let U=inspect(2,[0,1,3],1);assert.equal(U.haus,false);assert.equal(U.connected,true);assert.equal(U.closure,3);assert.equal(U.interior,1);assert.ok(inspect(3,[0,1,2,7],1).error);assert.ok(inspect(3,[0,1,2,3,4,5,6,7],3).haus);
const P=[[-2,0],[0,1],[2,0]],Q=[[-2,0],[0,-1],[2,0]];assert.equal(Math.abs(winding(P,Q)),1);assert.equal(Math.abs(winding(P,P)),0);assert.equal(minDistance([[-2,0],[2,0]]),0);assert.equal(winding([[-2,0],[2,0]],P),null);
const intervals=[[-.2,.8],[.7,1.1]];assert.deepEqual(cover(intervals),{chosen:[0,1],done:true});near(lebesgue(intervals),.05);assert.equal(cover([[-.2,.8]]).done,false);assert.equal(cover([[-.1,.5],[.5,1.3]]).done,false);assert.equal(cover([[0,1]],false,false).done,true);
const nodes=[[-2,-5],[-1,0],[1,4],[2,15]];nodes.forEach(([x,y],j)=>{near(interpol(nodes,x),y);nodes.forEach((_,k)=>near(basis(nodes,k,x),+(j===k)))});near(interpol([[0,2],[1,4],[2,8]],3),14);
const J=matrices('J₃(0)',0);assert.deepEqual([0,1,2,3].map(i=>rank(power(J,i))),[3,2,1,0]);assert.deepEqual(power(J,3),[[0,0,0],[0,0,0],[0,0,0]]);const I=[1,0,0,1];assert.equal(algebra(I,2).trace,2);assert.equal(algebra(I,2).det,1);for(let k=-2;k<=2;k+=.25){let q=algebra([2,-1,3,1],k);near(q.conjugate[0]+q.conjugate[3],q.trace);near(q.conjugate[0]*q.conjugate[3]-q.conjugate[1]*q.conjugate[2],q.det)}
console.log('PASS: 12 foundation labs, exhaustive short group words and Gaussian divisions, 10 further source-specific invariant families.');
