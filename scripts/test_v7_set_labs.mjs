
import assert from 'node:assert/strict';
import {diagonal,pair} from '../site/edition/labs/cantor-diagonal-zfc.js';
import {size,rank,formatSet} from '../site/edition/labs/ordinal-arithmetic-von-neumann.js';
import {hereditary,evaluate,compare,notation,step} from '../site/edition/labs/goodstein-ordinal-stepper.js';
import {shellIndex,diagIndex} from '../site/edition/labs/cardinal-bijection-cofinality.js';
import {axiomStatus,finiteAxioms,collapse,setString,levy} from '../site/edition/labs/toy-model-levy-collapse.js';
import {prefixes,inFilter,forced,hit,extend,valueOf} from '../site/edition/labs/forcing-tree-names.js';
import {combine,extract} from '../site/edition/labs/delta-system-ccc-forcing.js';
import {fibers,relation} from '../site/edition/labs/sets-functions-fibers.js';
let checks=0;const eq=(a,b)=>{checks++;assert.deepEqual(a,b)},ok=a=>{checks++;assert.ok(a)};
for(let seed=0;seed<64;seed++)for(let j=0;j<6;j++){const rows=Array.from({length:6},(_,i)=>(seed*37+i*3)%64),q=diagonal(rows);eq(q.matches,[]);for(let i=0;i<6;i++)eq((q.B>>i)&1,1-(rows[i]>>i&1));rows[j]^=1<<j;eq(diagonal(rows).B,q.B^(1<<j))}
eq(pair(1,1),['{1}']);eq(pair(1,3),['{1}','{1,3}']);eq([0,1,2,3,4].map(size),[0,1,2,4,16]);for(let x=0;x<16;x++){ok(rank(x)<=3);eq(rank(x)===0,x===0);ok(formatSet(x).length>0)}
for(let n=2n;n<=10n;n++)for(let a=0n;a<700n;a++){const t=hereditary(a,n);eq(evaluate(t,n),a);if(a>0n)ok(compare(t,hereditary(a-1n,n))>0);const q=step(a,n);if(a)ok(compare(q.after,t)<0)}
for(const seed of [3n,4n,5n,6n,7n,11n]){let a=seed;for(let n=2n;n<18n&&a;n++){const q=step(a,n);ok(compare(q.after,q.here)<0);if(seed===3n&&n===6n)eq(q.next,0n);if(seed===4n&&n===2n){eq(notation(q.here,'ω'),'ω^(ω)');eq(q.next,26n);eq(notation(q.after,'ω'),'ω^(2)·2 + ω·2 + 2')}if(seed===11n&&n===2n){eq(notation(q.here,'ω'),'ω^(ω + 1) + ω + 1');eq(q.next,84n)}if(seed===11n&&n===3n)eq(q.next,1027n);if(seed===11n&&n===4n)eq(q.next,15627n);a=q.next}}
for(let m=0;m<40;m++){const shell=[];for(let a=0;a<=m;a++)for(let b=0;b<=m;b++)if(Math.max(a,b)===m)shell.push(shellIndex(a,b));eq(shell,Array.from({length:2*m+1},(_,i)=>m*m+i));eq(Array.from({length:m+1},(_,i)=>diagIndex(i,m-i)),Array.from({length:m+1},(_,i)=>m*(m+1)/2+i))}
eq(shellIndex(3,2),14);eq(axiomStatus('ω'),[true,true,true,true,true,false,false]);eq(axiomStatus('Vω'),[true,true,true,true,true,true,false]);eq(axiomStatus('V₄'),[true,true,true,true,false,false,false]);eq(axiomStatus('Non-transitive {∅,{∅},{2}}')[0],false);
eq(levy([]),'Δ₀');eq(levy(['∃']),'Σ₁');eq(levy(['∀']),'Π₁');eq(levy(['∀','∀','∃','∀']),'Π₃');
let q=collapse([0,1,3,7]);ok(q.valid);eq(q.out,[0n,1n,3n,11n]);eq(setString(q.image),'4');eq(collapse([0,1,2,5]).valid,true);ok(collapse([1,0,0,0]).cycle);eq(collapse([0,0,0,0]).valid,false);
for(let a=0;a<16;a++)for(let b=0;b<16;b++)for(let c=0;c<16;c++)for(let d=0;d<16;d++){const r=[a,b,c,d],q=collapse(r);if(q.valid){eq(new Set(q.out).size,4);for(let i=0;i<4;i++)for(let j=0;j<4;j++)eq((q.out[i]>>q.out[j])&1n,BigInt((r[i]>>j)&1))}}
const dense=['Ends in 011','Length at least k','Contains 10'];for(let k=1;k<13;k++){let p='';for(let i=0;i<4;i++)p=extend(p,k,dense);ok(dense.every(d=>prefixes(p).some(q=>hit(d,k,q))));eq(forced('011','011'),'true');eq(forced('0','011'),'undecided');eq(forced('1','011'),'false');ok(inFilter('01','011'))}
const zero=[],one=[{name:zero,p:''}],custom=[{name:zero,p:'011'},{name:one,p:'10'}];eq(valueOf(custom,'0'),'∅');eq(valueOf(custom,'011'),'{∅}');eq(valueOf(custom,'10'),'{{∅}}');
const f=Array.from({length:5},(_,i)=>{const p=Array(9).fill(-1);p[0]=i%2;p[1]=Math.floor(i/2)%2;p[2+i]=0;return p});q=extract(f);eq(q.root,[0,1]);eq(q.ids,[0,1,2,3,4]);ok(q.pairs.some(([i,j])=>i===0&&j===4));ok(combine(f[0],f[4]).compatible);eq(combine(f[0],f[1]).conflicts,[0]);
for(let i=0;i<3**5;i++){const p=Array.from({length:5},(_,k)=>Math.floor(i/3**k)%3-1);for(let j=0;j<3**5;j++){const q=Array.from({length:5},(_,k)=>Math.floor(j/3**k)%3-1),m=combine(p,q);eq(m.compatible,p.every((a,k)=>a<0||q[k]<0||a===q[k]));if(m.compatible)ok(m.merged.every((x,k)=>(p[k]<0||x===p[k])&&(q[k]<0||x===q[k])))}}
for(let k=0;k<256;k++){const f=Array.from({length:4},(_,i)=>k>>2*i&3);for(let S=0;S<16;S++)for(let T=0;T<16;T++){const q=fibers(f,S,T);eq(q.preImage & ~T,0);eq(q.injective,new Set(f).size===4);eq(q.surjective,q.injective);for(let i=0;i<4;i++)eq((q.pre>>i)&1,(T>>f[i])&1)}}
for(let k=0;k<65536;k++){const r=Array.from({length:4},(_,i)=>(k>>4*i)&15),q=relation(r);if(q.classes){let union=0;for(const g of q.classes){eq(union&g,0);union|=g}eq(union,15)}}
console.log('PASS: all 8 set-theory labs; '+checks+' exact mathematical checks.');
