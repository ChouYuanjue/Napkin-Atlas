import assert from 'node:assert/strict';
import {BASE,makeBoard,pinPosition,clusterPosition,collides,dimensions,center,pinResult,withBoardPin} from '../site/edition/atlas/model.js';
import fs from 'node:fs';
const graph=JSON.parse(fs.readFileSync(new URL('../site/edition/atlas/graph.json',import.meta.url),'utf8'));
const islands=graph.nodes.map(n=>{const [cx,cy]=center(n,1),[w,h]=dimensions(n,1);return {x:cx-w/2,y:cy-h/2,w,h,id:n.id}});
assert.equal(islands.length,19);
const board=makeBoard();
for(let i=0;i<9;i++){const xy=pinPosition(board,310,210);assert.deepEqual(xy,{x:30+340*(i%4),y:1090+250*Math.floor(i/4)});assert.ok(!islands.some(q=>collides(xy.x,xy.y,310,210,q)));assert.ok(!board.items.some(q=>collides(xy.x,xy.y,310,210,q)));board.items.push({...xy,w:310,h:210})}
const tallBook=makeBoard();
for(let i=0;i<5;i++){const xy=pinPosition(tallBook,310,240);assert.deepEqual(xy,{x:30+340*(i%4),y:1090+500*Math.floor(i/4)});assert.ok(!tallBook.items.some(q=>collides(xy.x,xy.y,310,240,q)));tallBook.items.push({...xy,w:310,h:240})}
const obstructed=makeBoard();obstructed.items.push({x:30,y:1090,w:310,h:210});
assert.deepEqual(pinPosition(obstructed,310,210),{x:370,y:1090});
const big=makeBoard();big.items.push({...pinPosition(big,400,360),w:400,h:360});
const next=pinPosition(big,310,210);assert.deepEqual(next,{x:710,y:1090});assert.ok(!big.items.some(q=>collides(next.x,next.y,310,210,q)));
const custom=makeBoard('blank/custom','Test blank');custom.viewport={x:70,y:90,z:1};
assert.deepEqual(pinPosition(custom,310,210),{x:-85,y:-15});
for(let i=0;i<12;i++){const xy=pinPosition(custom,310,210);assert.ok(!custom.items.some(q=>collides(xy.x,xy.y,310,210,q)));custom.items.push({...xy,w:310,h:210})}
const entry={id:'a & b',kind:'book_pin'};const result=pinResult(entry,'blank/custom');
assert.equal(result.boardId,'blank/custom');assert.equal(result.focusURL,'/?view=atlas&board=blank%2Fcustom&pin=a%20%26%20b');assert.deepEqual(entry,{id:'a & b',kind:'book_pin'});
const web=[{x:-380,y:370,w:310,h:240},{x:0,y:-80,w:310,h:240},{x:380,y:0,w:270,h:200}];
const webBoard=makeBoard();let t=clusterPosition(webBoard,web,{x:15,y:25});assert.deepEqual(t,{dx:410,dy:1170});
webBoard.items.push({x:30,y:1540,w:310,h:240});let t2=clusterPosition(webBoard,web,{x:15,y:25});assert.equal(t2.dx,t.dx);assert.ok(t2.dy>t.dy&&((t2.dy-t.dy)%280===0));
assert.ok(web.every(e=>!webBoard.items.concat(islands).some(q=>collides(e.x+t2.dx,e.y+t2.dy,e.w,e.h,q))));
const webBlank=makeBoard('web-blank');webBlank.viewport={x:200,y:100,z:.8};assert.deepEqual(clusterPosition(webBlank,web,{x:15,y:25}),{dx:185,dy:75});
let order=[];await Promise.all([withBoardPin(BASE,async()=>{order.push(1);await new Promise(r=>setTimeout(r,5));order.push(2)}),withBoardPin(BASE,async()=>{order.push(3);order.push(4)})]);assert.deepEqual(order,[1,2,3,4]);
console.log('PASS 19 maximum LOD island footprints, 9 exact tray cells, occupied-slot skips, large lab skip, 12 custom center collision checks, URL, simultaneous board write order');
