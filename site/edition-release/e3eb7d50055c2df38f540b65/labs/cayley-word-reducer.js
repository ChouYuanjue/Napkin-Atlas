import {pane,C,circuit,range,mod} from './_core/book-foundations.js';
const G=['Free group F₂','Dihedral D₈','Klein four V₄','ℤ/3 × ℤ/4'],inverse={a:'A',A:'a',b:'B',B:'b',r:'R',R:'r',s:'s'},sym={A:'a⁻¹',B:'b⁻¹',R:'r⁻¹'};
export const printWord=w=>[...w].map(c=>sym[c]||c).join(' ')||'1';
export function reduced(w,group){if(!w)return '';if(group===G[0]){let stack=[];for(const c of w){if(stack.at(-1)===inverse[c])stack.pop();else stack.push(c)}return stack.join('')}
 if(group===G[1]){let r=0,s=0;for(const c of w){if(c==='s')s^=1;else r+= (c==='r'?1:-1)*(s?-1:1)}r=mod(r,4);return (r===3?'R':'r'.repeat(r))+'s'.repeat(s)}
 const order=group===G[2]?[2,2]:[3,4],val=[0,0];for(const c of w)val[c.toLowerCase()==='a'?0:1]+=c.toLowerCase()===c?1:-1;return 'a'.repeat(mod(val[0],order[0]))+'b'.repeat(mod(val[1],order[1]))}
export function stepWord(w,group){for(let i=0;i+1<w.length;i++)if(inverse[w[i]]===w[i+1])return w.slice(0,i)+w.slice(i+2);
 if(group===G[1]){for(const [p,q] of [['sr','Rs'],['sR','rs'],['rrrr',''],['RRRR',''],['rrr','R'],['RR','rr']])if(w.includes(p))return w.replace(p,q)}
 if(group===G[2]||group===G[3]){const k=group===G[2]?[2,2]:[3,4];for(const [p,q] of [['A','a'.repeat(k[0]-1)],['B','b'.repeat(k[1]-1)],['ba','ab'],['a'.repeat(k[0]),''],['b'.repeat(k[1]),'']])if(w.includes(p))return w.replace(p,q)}return reduced(w,group)}
export function mount(root,opts){const a=pane(root,opts,'Build a word one generator at a time, then follow its reduction without changing the endpoint.',{group:G[1],word:'srs',trail:'srs'}),s=a.st;
return a.init(()=>{a.choice('Presentation','group',G,()=>s.word=s.trail='');for(const c of (s.group===G[1]?'rRs':'aAbB'))a.button(printWord(c),()=>{if(s.word.length<30){s.word+=c;s.trail=s.word}});a.button('Step reduce',()=>s.word=stepWord(s.word,s.group));a.button('Clear',()=>s.word=s.trail='')},()=>{
 const free=s.group===G[0],gen=s.group===G[1]?['r','s']:['a','b'],path=[''];for(const c of s.trail)path.push(reduced(path.at(-1)+c,s.group));
 let vertices=[''];if(free){vertices=[...new Set([...path,...path.flatMap(w=>gen.map(c=>reduced(w+c,s.group)))])]}else for(let i=0;i<vertices.length;i++)for(const c of gen){let q=reduced(vertices[i]+c,s.group);if(!vertices.includes(q))vertices.push(q)}
 let pos={};if(free){const levels=new Map();for(const x of vertices){if(!levels.has(x.length))levels.set(x.length,[]);levels.get(x.length).push(x)}const max=Math.max(1,...levels.keys());for(const [depth,list] of levels)list.forEach((u,j)=>pos[u]=[25+425*depth/max,30+(j+.5)*197/list.length])}else{let pts=circuit(vertices.length,240,127,96);vertices.forEach((w,i)=>pos[w]=pts[i])}
 for(const u of vertices)gen.forEach((c,i)=>{let x=reduced(u+c,s.group);if(pos[x])a.line(pos[u],pos[x],i?C[5]:C[1],1,{opacity:.6})});
 for(let i=1;i<path.length;i++)a.line(pos[path[i-1]],pos[path[i]],C[0],3);
 for(const u of vertices){a.dot(pos[u],u===path.at(-1)?C[0]:C[1],4);if(!free||vertices.length<18||u===path.at(-1))a.label([pos[u][0],pos[u][1]-7],printWord(u))}
 a.read('Word: '+printWord(s.word),'Endpoint: '+printWord(reduced(s.word,s.group))+' · '+(s.word===reduced(s.word,s.group)?'normal form reached.':'each rewrite preserves the group element.'))})}
export default mount;