// Authoritative colophon; no remote resource is fetched merely by opening About.
const E=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n};
const link=(text,url,cls='')=>{const a=E('a',text,cls);a.href=url;if(/^https?:\/\//.test(url)){a.target='_blank';a.rel='noopener noreferrer';a.append(' ↗')}return a};
const row=(text,url)=>link(text,url,'library-row');
function section(p,title){const s=E('section');s.append(E('h2',title));p.append(s);return s}
export function mountAbout(p,ctx){
  const edition=section(p,'Edition summary');
  const intro=E('p');intro.append('Evan Chen’s ',E('cite','An Infinitely Large Napkin'),', in an independent, browser-local interactive edition.');edition.append(intro);
  const overview=E('p');overview.append(E('strong','v1.6.20261225'),' · 95 chapters · 129 modules · 1,056 physical pages');edition.append(overview);
  edition.append(E('p','Reading positions, highlights, margin notes, review cards and boards are stored privately in this browser. Export a backup to transfer them to another device.'));
  const local=section(p,'Local & offline setup');
  const zip=row('Download the portable offline edition (ZIP)','/downloads/napkin-atlas.zip');zip.download='napkin-atlas.zip';local.append(zip);
  local.append(E('p','Extract the archive. From its folder, run either command:'));
  const commands=E('pre');commands.append(E('code','python serve.py\npy serve.py'));local.append(commands);
  const address=E('p');address.append('Open ',link('http://127.0.0.1:8000','http://127.0.0.1:8000'),'. All page and browser assets are included.');local.append(address);
  local.append(row('This edition’s source','https://github.com/ChouYuanjue/Napkin-Atlas'),row('Maintained source-build workflow','https://github.com/ChouYuanjue/Napkin-Atlas/blob/main/docs/source-workflow.md'));
  const sources=section(p,'Book & source records');
  sources.append(
    row('Bibliography','/read/bibliography'),
    row('Image attributions','/read/image-attributions'),
    row('Source conversion audit','/edition-release/a46b14c5b4826cd1f948e16d/data/build-audit.json'),
    row('Original print desk (PDF)','/reader.html'),
    row('Original book and complete PDF','https://web.evanchen.cc/napkin.html'),
    row('Original LaTeX sources and licensing','https://github.com/vEnhance/napkin'),
    row('Upstream interactive canvas discussion','https://github.com/vEnhance/napkin/issues/276'),
    row('Earlier HTML edition discussion','https://github.com/vEnhance/napkin/issues/116')
  );
  const credits=section(p,'Sources & credits');
  // Existing legal credit wording retained verbatim.
  credits.append(E('p','Book text and adapted diagrams: Evan Chen and contributors, CC BY-SA 4.0. Original LaTeX source: GPLv3. Independent application code: MIT. Cover illustrations: Jenny Chu and Lanie Deng; original image credits remain in the book.'));
  const renderer=E('p');renderer.append('The print renderer is ',link('Mozilla PDF.js','https://mozilla.github.io/pdf.js/'),' (Apache 2.0).');credits.append(renderer);
}
