"""Actual Reader contract lifecycle/desktop tablet phone regression. Synthetic contexts only."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,socket,time,urllib.request,datetime
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
p0=socket.socket();p0.bind(('127.0.0.1',0));port=p0.getsockname()[1];p0.close();base=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,str(root/'serve.py'),'--port',str(port)],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for _ in range(100):
 try:
  if urllib.request.urlopen(base+'/').status==200:break
 except:time.sleep(.1)
else:raise RuntimeError('serve.py did not start')
results=[];errors=[];offsite=[];http_errors=[]
def save():
 (out/'reader-lifecycle-results.json').write_text(json.dumps({'steps':results,'errors':errors,'offsite':offsite,'httpErrors':http_errors},ensure_ascii=False,indent=2,default=str),encoding='utf8')
def snap(p,label,extra=None):
 p.wait_for_timeout(120)
 stem=out/label;stem.parent.mkdir(parents=True,exist_ok=True)
 p.screenshot(path=str(stem)+'.png',animations='disabled')
 Path(str(stem)+'.html.gz').write_bytes(gzip.compress(p.content().encode('utf8'),mtime=0))
 d=p.evaluate("""()=>({url:location.pathname+location.hash,theme:document.documentElement.dataset.theme,viewport:[innerWidth,innerHeight],width:document.documentElement.scrollWidth,activeTabs:[...document.querySelectorAll('.nr-drawer-tools [data-panel-mode]')].map(b=>({mode:b.dataset.panelMode,pressed:b.getAttribute('aria-pressed'),visible:!!b.getBoundingClientRect().width})),panel:document.querySelector('.nr-reader')?.dataset.panel||null,marks:[...document.querySelectorAll('mark.nr-highlight')].map(m=>({id:m.dataset.highlightId,color:m.dataset.color,text:m.textContent})),chips:[...document.querySelectorAll('.nr-annotation')].map(m=>({id:m.dataset.note,label:m.getAttribute('aria-label'),owner:m.closest('.nr-statement-title')?'title':m.parentElement.id})),masteryCount:document.querySelectorAll('.nr-mastery').length,sticky:document.querySelector('.nr-companion-bar')?.getBoundingClientRect().toJSON()||null})""")
 d.update({'capture':label,'detail':extra});results.append(d);save();print('capture',label,flush=True)
def db(p,store):
 return p.evaluate("""async s=>{const {db}=await import('/edition/storage.js');return await db.all(s)}""",store)
def get(p,store,id):
 return p.evaluate("""async([s,id])=>{const {db}=await import('/edition/storage.js');return await db.get(s,id)}""",[store,id])
def wait_note(p,id,color=None,absent=False):
 p.wait_for_function("""async([id,color,absent])=>{const {db}=await import('/edition/storage.js');const n=await db.get('annotations',id);return absent?!n:!!n&&(!color||n.color===color)}""",arg=[id,color,absent])
def wait_count(p,store,count):
 p.wait_for_function("""async([s,n])=>{const {db}=await import('/edition/storage.js');return (await db.all(s)).length===n}""",arg=[store,count])
def goto(p,path='/read/ch-01-groups#def:group',theme=None):
 p.goto(base+path,wait_until='domcontentloaded');p.wait_for_selector('.nr-glance');p.wait_for_function('window.napkinReady===true')
 if theme:p.evaluate("""t=>{localStorage.setItem('napkin-edition-theme',t);document.documentElement.dataset.theme=t;return document.fonts.ready}""",theme)
def width(p,w):
 assert p.evaluate('document.documentElement.scrollWidth')<=w,(p.url,w,p.evaluate('document.documentElement.scrollWidth'))
def click(p,loc):
 loc.click()
def close_panel(p):
 p.locator('.nr-drawer-tools').get_by_role('button',name='Close reading panel',exact=True).click()
 expect(p.locator('.nr-drawer')).not_to_be_visible()
def active(p,mode):
 assert p.locator('.nr-drawer-tools [aria-pressed=true]').count()==1
 b=p.locator(f'.nr-drawer-tools [data-panel-mode="{mode}"]')
 expect(b).to_have_attribute('aria-pressed','true')
 assert b.evaluate("e=>getComputedStyle(e).color===getComputedStyle(document.documentElement).getPropertyValue('--accent-plum').trim()||getComputedStyle(e).color===getComputedStyle(e).borderTopColor")
def group(p):return p.locator('#ch-1-stmt-2')
def chip(p,id):return p.locator('.nr-annotation[data-note="'+id+'"]')
def add_margin(p):
 group(p).get_by_role('button',name='Add note',exact=True).click()
 p.get_by_role('textbox',name='Margin note').fill('SYNTHETIC NOTE: group axioms $a^{-1}a=e$.')
 p.get_by_role('button',name='Save margin note').click()
 wait_count(p,'annotations',1)
 rec=db(p,'annotations')[0];assert rec['kind']=='note'
 expect(chip(p,rec['id'])).to_be_visible()
 assert chip(p,rec['id']).evaluate("""e=>!!e.closest('.nr-statement-title')&&!!(e.closest('.nr-note-chips').compareDocumentPosition(e.closest('.nr-statement-title').querySelector('.nr-actions'))&Node.DOCUMENT_POSITION_FOLLOWING)""")
 return rec
def actual_selection(p,target,mode='one'):
 target.evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(160)
 # Read only source text DOM coordinates, then actual pointer drag. If a multi-node range
 # crosses math, its exact endpoints are before/after the intervening math.
 data=target.evaluate("""(e,mode)=>{const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),nodes=[];let n;while(n=w.nextNode()){if(n.parentElement.closest('button,math,annotation,annotation-xml,mark,.nr-statement-title,.nr-work,.nr-connections-strip')||!n.nodeValue.trim())continue;nodes.push(n)}function point(n,i,j){const r=document.createRange();r.setStart(n,i);r.setEnd(n,j);const b=r.getBoundingClientRect();return {x:(b.left+b.right)/2,y:(b.top+b.bottom)/2}}function within(x){return x.y>120&&x.y<innerHeight-35&&x.x>0&&x.x<innerWidth}if(mode==='multi'){for(let i=0;i<nodes.length-1;i++){const a=nodes[i],b=nodes[i+1],r=document.createRange();r.setStart(a,Math.max(0,a.length-8));r.setEnd(b,Math.min(9,b.length));if(!r.cloneContents().querySelector('math,em'))continue;const x=point(a,Math.max(0,a.length-8),Math.max(1,a.length-7)),y=point(b,Math.min(7,b.length-1),Math.min(8,b.length));if(within(x)&&within(y))return {x:x.x,y:x.y,ex:y.x,ey:y.y,method:'mouse-multinode'}}return null}for(const a of nodes){const m=a.nodeValue.match(/[A-Za-z][A-Za-z ]{7,15}/);if(!m)continue;const r=document.createRange();r.setStart(a,m.index);r.setEnd(a,m.index+m[0].length);const bs=r.getClientRects();if(bs.length!==1)continue;const b=bs[0],x={x:b.left+.4,y:(b.top+b.bottom)/2},y={x:b.right-.4,y:(b.top+b.bottom)/2};if(within(x)&&within(y))return {x:x.x,y:x.y,ex:y.x,ey:y.y,method:'mouse-text'}}return null}""",mode)
 if data:
  p.mouse.move(data['x'],data['y']);p.mouse.down();p.mouse.move(data['ex'],data['ey'],steps=16);p.mouse.up()
 else:
  assert mode=='multi',(p.url,mode)
  data={'method':'no single-viewport drag endpoints on source nodes'}
 try:p.locator('.nr-selection').wait_for(timeout=1400)
 except Exception:
  assert mode=='multi',{'selection':p.evaluate('getSelection().toString()'),'drag':data}
  data['physicalDragObservation']=p.evaluate("""()=>{const s=getSelection(),r=s.rangeCount?s.getRangeAt(0):null;return {text:s.toString(),collapsed:s.isCollapsed,start:r?.startContainer.parentElement?.outerHTML.slice(0,200),end:r?.endContainer.parentElement?.outerHTML.slice(0,200)}}""")
  # A deterministic browser-native Range is required when platform text selection
  # snaps across MathML. Use actual source nodes, Selection API and Reader's real
  # Shift-key listener; then use actual UI buttons for persistence.
  details=target.evaluate("""e=>{let nodes=[],x,w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);while(x=w.nextNode()){if(x.parentElement.closest('button,math,annotation,annotation-xml,mark,.nr-statement-title,.nr-work,.nr-connections-strip')||!x.nodeValue.trim())continue;nodes.push(x)}for(let i=0;i<nodes.length-1;i++){let a=nodes[i],b=nodes[i+1],r=document.createRange();r.setStart(a,Math.max(0,a.length-8));r.setEnd(b,Math.min(9,b.length));if(!r.cloneContents().querySelector('math,em'))continue;let s=getSelection();s.removeAllRanges();s.addRange(r);e.dispatchEvent(new KeyboardEvent('keyup',{key:'Shift',shiftKey:true,bubbles:true}));return {text:s.toString(),containsMath:!!r.cloneContents().querySelector('math'),containsEm:!!r.cloneContents().querySelector('em')}}return null}""")
  assert details,details
  data.update(method='browser-native cross-node Range + real Shift listener',range=details)
  p.locator('.nr-selection').wait_for()
 data['selected']=p.evaluate('getSelection().toString()')
 assert data['selected'].strip()
 return data
def make_highlight(p,target,mode,color):
 sel=actual_selection(p,target,mode);p.locator('.nr-selection').get_by_role('button',name='Highlight '+color,exact=True).click()
 p.wait_for_function("""async c=>{const {db}=await import('/edition/storage.js');return (await db.all('annotations')).some(x=>x.kind==='highlight'&&x.color===c)}""",arg=color)
 rec=next(x for x in db(p,'annotations') if x['kind']=='highlight' and x['color']==color)
 expect(chip(p,rec['id'])).to_be_visible()
 return rec,sel
def recolor(p,rec,c):
 chip(p,rec['id']).click();expect(p.locator('.nr-note-colors [data-color="'+rec['color']+'"]')).to_have_attribute('aria-pressed','true')
 p.locator('.nr-note-colors').get_by_role('button',name='Highlight '+c,exact=True).click();wait_note(p,rec['id'],c)
 expect(p.locator('.nr-note-colors [data-color="'+c+'"]')).to_have_attribute('aria-pressed','true')
 new=get(p,'annotations',rec['id']);assert new['id']==rec['id'] and new['textQuote']==rec['textQuote'] and new['color']==c
 assert p.locator('mark mark').count()==0
 return new
def delete(p,rec):
 p.get_by_role('button',name='Delete',exact=True).click();wait_note(p,rec['id'],absent=True)
 expect(chip(p,rec['id'])).to_have_count(0);assert p.locator('mark[data-highlight-id="'+rec['id']+'"]').count()==0
def lifecycle(p,w,h,theme):
 prefix=f'{w}-{theme}/';goto(p,theme=theme);width(p,w)
 note=add_margin(p)
 high,selection=make_highlight(p,group(p),'one','mint')
 mark=p.locator('mark[data-highlight-id="'+high['id']+'"]');expect(mark).to_have_count(1);expect(mark).to_have_attribute('data-color','mint')
 snap(p,prefix+'01-created',{'selection':selection,'note':note,'highlight':high})
 recolored=recolor(p,high,'sky');expect(mark).to_have_attribute('data-color','sky');expect(mark).to_have_count(1)
 snap(p,prefix+'02-recolor',{'record':recolored});width(p,w)
 close_panel(p)
 # Real reload; all saved annotations still attached to source statement title; mark only once.
 p.reload(wait_until='domcontentloaded');p.wait_for_selector('.nr-mastery');p.wait_for_function('window.napkinReady===true')
 expect(group(p).locator('.nr-note-chips .nr-annotation')).to_have_count(2)
 expect(p.locator('mark[data-highlight-id="'+high['id']+'"]')).to_have_attribute('data-color','sky')
 assert get(p,'annotations',note['id'])==note and get(p,'annotations',high['id'])==recolored
 chip(p,note['id']).click();assert p.get_by_role('textbox',name='Margin note').input_value()==note['noteMarkdown']
 snap(p,prefix+'03-reload-note')
 delete(p,note);assert get(p,'annotations',high['id'])==recolored
 expect(p.get_by_text('Note removed.',exact=True)).to_be_visible()
 chip(p,high['id']).click();delete(p,recolored)
 expect(p.get_by_text('Highlight removed.',exact=True)).to_be_visible()
 assert p.locator('mark.nr-highlight').count()==0
 assert p.locator('.nr-note-chips .nr-annotation').count()==0
 assert group(p).locator('.statement-heading').inner_text().startswith('Definition 1.1.3')
 snap(p,prefix+'04-deleted')
 p.reload(wait_until='domcontentloaded');p.wait_for_selector('.nr-mastery');assert db(p,'annotations')==[] and p.locator('.nr-annotation').count()==0
 # Cross-node source selection uses actual drag over text/math. Fallback retains the quote/chip even where wrapping would cross markup.
 multi,sel=make_highlight(p,group(p),'multi','rose')
 assert multi['textQuote'] and chip(p,multi['id']).evaluate("e=>!!e.closest('.nr-statement-title')")
 assert p.locator('mark[data-highlight-id="'+multi['id']+'"]').count()<=1 and p.locator('mark mark').count()==0
 snap(p,prefix+'05-multinode',{'selection':sel,'quote':multi['textQuote'],'marks':p.locator('mark[data-highlight-id="'+multi['id']+'"]').count()})
 chip(p,multi['id']).click();delete(p,multi)
 # Paragraph note is an inline end chip, not a floating element.
 par=p.locator('.nr-prose > p[id]').filter(has_text='Earlier we saw').first
 if not par.count():par=p.locator('.nr-prose > p[id]').filter(has_text='group').first
 sel=actual_selection(p,par,'one');p.locator('.nr-selection').get_by_role('button',name='Add margin note').click()
 p.get_by_role('textbox',name='Margin note').fill('SYNTHETIC PARAGRAPH NOTE');p.get_by_role('button',name='Save margin note').click()
 wait_count(p,'annotations',1);r=db(p,'annotations')[0]
 assert r['blockId'].startswith('para-'),r
 assert chip(p,r['id']).evaluate("e=>e.parentElement.matches('p') && e===e.parentElement.lastElementChild && getComputedStyle(e).float==='none'")
 snap(p,prefix+'06-paragraph-chip',{'selection':sel,'record':r});chip(p,r['id']).click();delete(p,r)
 # All three themes / sizes: mastery for truly isolated primary (example #0)
 m=p.locator('#ch-1-stmt-0 > .nr-statement-title .nr-actions .nr-isolated-mastery')
 expect(m).to_have_count(1);assert p.locator('#ch-1-stmt-0 > .nr-connections-strip').count()==0
 for status in ('learning','understood','review','unseen','learning'):
  m.click();expect(m).to_have_attribute('data-status',status)
  assert get(p,'statementMastery','ch-1-stmt-0')['status']==status
 p.reload(wait_until='domcontentloaded');p.wait_for_selector('.nr-isolated-mastery');expect(m).to_have_attribute('data-status','learning')
 snap(p,prefix+'07-isolated-mastery',{'record':get(p,'statementMastery','ch-1-stmt-0')})
 p.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();p.get_by_role('textbox',name='Scratchpad notes').wait_for();active(p,'paper');snap(p,prefix+'08-scratchpad-active')
 p.locator('.nr-drawer-tools').get_by_role('button',name='Connections tab').click();active(p,'connections');snap(p,prefix+'09-connections-active');close_panel(p)
 if w>=1280:
  # Explicit crossref hover opens companion -> deep target Chapter 3.4.1 and sticky bar.
  a=p.locator('.nr-reading [data-reference="thm:lagrange_grp"]').first
  a.scroll_into_view_if_needed();a.hover();p.locator('.nr-preview').first.wait_for()
  p.locator('.nr-preview').first.get_by_role('button',name='Open in split pane').click()
  bar=p.locator('.nr-companion-bar');expect(bar).to_be_visible();active(p,'reference')
  expect(bar).to_contain_text('Ch. 3 · Homomorphisms and quotient groups')
  target=p.locator('.nr-companion .nr-target')
  expect(target).to_be_visible()
  p.wait_for_timeout(180)
  pos=bar.bounding_box();toolbar=p.locator('.nr-drawer-tools').bounding_box();t=target.bounding_box()
  assert pos and toolbar and t and abs(pos['y']-(toolbar['y']+toolbar['height']))<=2,(pos,toolbar,t)
  panel=p.locator('.nr-panel-body')
  assert t['y']>=pos['y']+pos['height']-2,(pos,t)
  snap(p,prefix+'10-split-deep',{'toolbar':toolbar,'bar':pos,'target':t,'scrollTop':panel.evaluate('e=>e.scrollTop')})
  panel.evaluate('e=>e.scrollTop=e.scrollHeight-35');p.wait_for_timeout(160);after=bar.bounding_box()
  assert abs(after['y']-pos['y'])<=1,(pos,after)
  expect(bar.get_by_role('button',name='Swap panes')).to_be_visible();expect(bar.get_by_role('link',name='Open ↗')).to_be_visible()
  snap(p,prefix+'11-split-scrolled',{'before':pos,'after':after,'scrollTop':panel.evaluate('e=>e.scrollTop')})
  bar.get_by_role('button',name='Swap panes').click();p.wait_for_url('**/read/ch-03*');p.locator('.nr-companion-bar').wait_for();active(p,'reference')
  expect(p.locator('.nr-companion-bar')).to_contain_text('Ch. 1 · Groups');snap(p,prefix+'12-swap-return')
  p.locator('.nr-companion-bar').get_by_role('link',name='Open ↗').click();p.wait_for_url('**/read/ch-01*');p.wait_for_selector('.nr-glance');expect(p.locator('.nr-drawer')).not_to_be_visible()
  snap(p,prefix+'13-open-full',{'url':p.url})
 else:
  assert not p.get_by_role('button',name='Open companion reader').is_visible() and not p.get_by_role('button',name='Reference tab').is_visible()
 # Check complete page at current width; actual scroll samples ensure no horizontal overflow.
 width(p,w)
 if w==375:
  mx=p.evaluate("""async()=>{let m=0;for(let y=0;y<document.documentElement.scrollHeight;y+=innerHeight-70){scrollTo(0,y);await new Promise(requestAnimationFrame);m=Math.max(m,document.documentElement.scrollWidth)}return m}""")
  assert mx==375,(theme,mx)
  results.append({'viewport':w,'theme':theme,'ch1FullPageMaxWidth':mx});save()
 print('lifecycle PASS',w,theme,flush=True)

def legacy(p):
 # Actual old IndexedDB v1 fixture before application boot, synthetic only.
 p.goto(base+'/edition/theme-init.js')
 old=p.evaluate("""async()=>{const stores=['progress','problemStates','annotations','chapterScratchpads','napkinBoards','reviewDeck','settings'];const records=[{id:'v1-note',chapterId:'1',blockId:'ch-1-stmt-2',kind:'note',color:'yellow',textQuote:'',noteMarkdown:'SYNTHETIC V1 NOTE',createdAt:1,updatedAt:2,extraLegacy:'keep'},{id:'v1-highlight',chapterId:'1',blockId:'ch-1-stmt-2',kind:'highlight',color:'yellow',textQuote:'A group is a pair',noteMarkdown:'SYNTHETIC V1 HIGHLIGHT',createdAt:1,updatedAt:2,extraLegacy:'keep'}];let db=await new Promise((ok,bad)=>{let r=indexedDB.open('napkin_workspace_v1',1);r.onupgradeneeded=()=>stores.forEach(s=>r.result.createObjectStore(s));r.onsuccess=()=>ok(r.result);r.onerror=()=>bad(r.error)});await new Promise((ok,bad)=>{let tx=db.transaction('annotations','readwrite');for(let x of records)tx.objectStore('annotations').put(x,x.id);tx.oncomplete=ok;tx.onerror=bad});db.close();localStorage.setItem('napkin-atlas-notebook-v1','{"v":1,"marks":[1],"progress":{},"notes":{}}');return records}""")
 goto(p);expect(chip(p,'v1-note')).to_be_visible();expect(chip(p,'v1-highlight')).to_be_visible()
 assert sorted(db(p,'annotations'),key=lambda x:x['id'])==sorted(old,key=lambda x:x['id'])
 snap(p,'legacy/01-old-records',{'records':old})
 rec=old[1];new=recolor(p,rec,'rose')
 assert {k:v for k,v in new.items() if k not in ('color','updatedAt')}=={k:v for k,v in rec.items() if k not in ('color','updatedAt')}
 close_panel(p);p.reload(wait_until='domcontentloaded');p.wait_for_selector('.nr-isolated-mastery')
 assert get(p,'annotations','v1-highlight')==new and get(p,'annotations','v1-note')==old[0]
 chip(p,'v1-note').click();delete(p,old[0]);assert get(p,'annotations','v1-highlight')==new
 chip(p,'v1-highlight').click();delete(p,new)
 assert p.evaluate("JSON.parse(localStorage.getItem('napkin-atlas-notebook-v1')).marks[0]")==1
 snap(p,'legacy/02-deleted',{'version':p.evaluate("""async()=>{let d=await new Promise(ok=>{let r=indexedDB.open('napkin_workspace_v1');r.onsuccess=()=>ok(r.result)});let v={version:d.version,stores:d.objectStoreNames.length};d.close();return v}""")})
 assert db(p,'annotations')==[]
def footer_notation_lightbox(p):
 cat=json.loads((root/'site/catalog.json').read_text('utf8'))
 paths={int(c['n']):c for c in cat['chapters']}
 def slug(n):
  import re,unicodedata
  # Use exact generated route anchors from shell catalog mapping by opening existing canonical paths.
  from pathlib import Path
  if n==303:return '/read/app-d-notation'
  if n==0:return '/read/ch-00-sales-pitches'
  if n==1:return '/read/ch-01-groups'
  # directory names are canonical source-generated; front/appendix exact from catalog.
  normalized=re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',paths[n]['title']).encode('ascii','ignore').decode().lower()).strip('-')
  candidates=list((root/'site/read').glob(f'ch-{n:02d}*'))
  if candidates:return '/read/'+candidates[0].name
  if (root/'site/read'/normalized).exists():return '/read/'+normalized
  raise ValueError((n,normalized))
 # Actual generated entries, including 3 non-domain numbered chapters, frontmatter,
 # appendices and both transitions around opening modules.
 def footer(n):
  goto(p,slug(n));nav=p.locator('.nr-chapter-foot a')
  got=[{'label':a.locator('span').inner_text().title(),'n':int(a.get_attribute('data-nr-ch')),'href':a.get_attribute('href')} for a in nav.all()]
  lst=[c for c in cat['chapters'] if paths[n]['kind']=='opening' or c['kind']!='opening'];i=next(i for i,c in enumerate(lst) if c['n']==n)
  want=[('Previous',lst[i-1]['n'])] if i else []
  if i+1<len(lst):want.append(('Next',lst[i+1]['n']))
  assert [(x['label'],x['n']) for x in got]==want,(n,got,want)
  return got
 for n in (100,102,201,0,1,2,202,3,40,41,42,94,223,300,303,304,390,391):
  f=footer(n);expected='Topic Map' if n==0 or n>=95 or n in (40,41,42) else 'Show on Napkin'
  expect(p.locator('.nr-reading-bar').get_by_role('button',name=expected,exact=True)).to_be_visible()
  results.append({'chapter':n,'footer':f,'topicMapLabel':expected});save()
  if n in (0,40,94,303,391):
   p.locator('.nr-chapter-foot').scroll_into_view_if_needed();snap(p,f'footer/foot-{n}')
 # Actual continuous next and previous navigation across an opening interstitial.
 goto(p,slug(94));p.locator('.nr-chapter-foot a[data-nr-ch="300"]').click();p.wait_for_url('**'+slug(300)+'*');p.locator('.nr-glance').wait_for();snap(p,'footer/next-94-to-300')
 p.locator('.nr-chapter-foot a[data-nr-ch="94"]').click();p.wait_for_url('**'+slug(94)+'*');p.locator('.nr-glance').wait_for();snap(p,'footer/previous-300-to-94')
 goto(p,slug(40));p.locator('.nr-reading-bar').get_by_role('button',name='Topic Map',exact=True).click();p.wait_for_selector('.at-stage');assert p.evaluate("new URLSearchParams(location.search).get('view')==='atlas'&&!new URLSearchParams(location.search).has('focus')")
 snap(p,'footer/domainless-topic-map')
 # Exact same runtime row IDs at notation deep links; text unchanged in semantic fragment.
 path=slug(303)
 goto(p,path+'#notation-303-1')
 ids=p.locator('.nr-prose :is(tr,dl dt,li)').evaluate_all("rows=>rows.map(e=>e.id)")
 assert ids==[f'notation-303-{i}' for i in range(1,229)],(len(ids),ids[:5])
 for i in (1,114,228):
  goto(p,path+f'#notation-303-{i}')
  p.wait_for_selector('#notation-303-'+str(i)+'.nr-target')
  snap(p,f'notation/row-{i}')
 # Real figure source button aria-pressed toggle. Use a known chapter with figures.
 goto(p,'/read/ch-01-groups')
 im=p.locator('.nr-reading figure img[role=button]').first
 im.scroll_into_view_if_needed();im.click()
 b=p.get_by_role('button',name='View TeX/Asy source')
 expect(b).to_have_attribute('aria-pressed','false');b.click();expect(b).to_have_attribute('aria-pressed','true');expect(p.locator('.nr-lightbox .nr-tex')).to_be_visible()
 snap(p,'lightbox/source-open');b.click();expect(b).to_have_attribute('aria-pressed','false');expect(p.locator('.nr-lightbox .nr-tex')).not_to_be_visible()
 p.get_by_role('button',name='Close figure').click()

try:
 with sync_playwright() as pw:
  exe=next((str(x) for x in [Path(pw.chromium.executable_path),Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')] if x.is_file()),None)
  browser=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}))
  def context(w,h):
   c=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,service_workers='block')
   p=c.new_page();p.set_default_timeout(10000);p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:offsite.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None);p.on('response',lambda r:http_errors.append([r.status,r.url]) if r.status>=400 else None);return c,p
  if '--navigation-only' not in sys.argv:
   for w,h in ((1280,800),(820,1180),(375,812)):
    for theme in ('paper','sepia','ink'):
     c,p=context(w,h)
     try:lifecycle(p,w,h,theme)
     finally:c.close()
  if '--navigation-only' not in sys.argv:
   c,p=context(1280,800)
   try:legacy(p)
   finally:c.close()
  c,p=context(1280,800)
  try:footer_notation_lightbox(p)
  finally:c.close()
  assert not errors and not offsite and not http_errors,(errors,offsite,http_errors)
  browser.close()
  print('PASS actual Reader continuous footer, notation routes and lightbox.' if '--navigation-only' in sys.argv else 'PASS full Reader lifecycle tests, legacy notes, continuous footer, notation routes and lightbox.',flush=True)
finally:
 save();server.terminate();server.wait(timeout=10)
