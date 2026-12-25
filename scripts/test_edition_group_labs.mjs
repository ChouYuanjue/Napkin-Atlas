/* node --experimental-default-type=module scripts/test_edition_group_labs.mjs */
import assert from 'node:assert/strict';
import {group,ids,permutation,cyclic,cosets,cosetProduct,key} from '../site/edition/labs/groups-core.js';
import {distance} from '../site/edition/labs/metric-balls.js';
import {actObject,fixedObjects} from '../site/edition/labs/orbit-stabilizer.js';
let triples=0,orbits=0;
const cases=[...ids(10).map(i=>['D',3+i]),['S3',3],['Q',4],['C',12],...([3,5,7,11].map(i=>['U',i]))];
for(const [type,n] of cases){const G=group(type,n),all=ids(G.size);
 for(const a of all){assert.equal(G.mul(a,0),a);assert.equal(G.mul(0,a),a);assert.ok(all.some(b=>G.mul(a,b)===0&&G.mul(b,a)===0));assert.equal(G.size%cyclic(G,a).length,0);
  for(const b of all)for(const c of all){assert.equal(G.mul(a,G.mul(b,c)),G.mul(G.mul(a,b),c));triples++}}
 if(type==='D'){for(const k of ids(n))assert.equal(G.mul(k,n),G.mul(n,(n-k)%n));
  for(const a of all)for(const b of all)for(const i of ids(n))assert.equal(permutation(G.mul(a,b),i,n),permutation(a,permutation(b,i,n),n))}
}
const G=group('S3',3),H=cyclic(G,3),N=cyclic(G,1),L=cosets(G,H,true),Q=cosets(G,N,true);assert.equal(L.sets.length,3);assert.equal(Q.sets.length,2);
assert.ok(L.sets.some((_,a)=>L.sets.some((_,b)=>new Set(cosetProduct(G,L,a,b).map(c=>c[3])).size>1)));
for(const i of [0,1])for(const j of [0,1])assert.equal(new Set(cosetProduct(G,Q,i,j).map(c=>c[3])).size,1);
for(let n=3;n<=7;n++)for(const kind of ['vertex','edge','color']){const c=2,gg=group('D',n),all=ids(gg.size),universe=kind==='color'?ids(c**n).map(i=>i.toString(c).padStart(n,'0')):ids(n);const classes=new Set();
 for(const obj of universe){const orbit=new Set(all.map(g=>actObject(n,kind,g,obj))),stab=all.filter(g=>actObject(n,kind,g,obj)===obj);assert.equal(orbit.size*stab.length,gg.size);classes.add([...orbit].sort().join(':'));orbits++}
 for(const g of all){assert.equal(fixedObjects(n,kind,g,c),universe.filter(obj=>actObject(n,kind,g,obj)===obj).length)}
 assert.equal(all.reduce((a,g)=>a+fixedObjects(n,kind,g,c),0)/gg.size,classes.size)}
for(const kind of ['two','one','inf','disc']){const pts=[[0,0],[1,2],[-3,4],[1,-1]];for(const a of pts)for(const b of pts)for(const c of pts){assert.ok(distance(kind,a,b)<=distance(kind,a,c)+distance(kind,c,b)+1e-10);assert.equal(distance(kind,a,b),distance(kind,b,a));}}assert.equal(distance('disc',[0,0],[0,0]),0);assert.equal(distance('disc',[0,0],[.001,0]),1);
console.log(cases.length+' groups, '+triples+' associative triples, relation r^ks=sr^-k, constructive non-normality, normal quotient, '+orbits+' orbit/stabilizer objects, exhaustive Burnside and four metrics passed');
