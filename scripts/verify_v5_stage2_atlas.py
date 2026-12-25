"""Actual V5 Stage-2 Atlas/Web/Panorama gates; all actions through the real UI."""
from pathlib import Path
import argparse,functools,http.server,threading,os,json,re,gzip
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def copyfile(self,src,dst):
  try:super().copyfile(src,dst)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
RAW_MODULE=re.compile(r'\bCh\.\s*(?:10[0-9]|2[0-9]{2}|3[0-9]{2})\b')
RAW_TEX=re.compile(r'\\[A-Za-z]+')
def overlaps(a,b):return a[0]<b[0]+b[2] and a[0]+a[2]>b[0] and a[1]<b[1]+b[3] and a[1]+a[3]>b[1]
def run(out,partial=False):
 out.mkdir(exist_ok=True,parents=True)
 g=json.loads((ROOT/'site/edition/atlas/graph.json').read_text(encoding='utf8'));layout=json.loads((ROOT/'site/edition/data/panorama-layout.json').read_text(encoding='utf8'))
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
 errors=[];console_errors=[];offsite=[];results=[]
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM_PATH'))
  def pg(w,h,t):
   c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=w<768,service_workers='block');p=c.new_page();p.set_default_timeout(10000);p.add_init_script(f"localStorage.setItem('napkin-edition-theme',{json.dumps(t)})");p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda e:console_errors.append(e.text) if e.type=='error' else None);p.on('request',lambda r:offsite.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base+'/') else None);return p
  def go(p,path):
   p.goto(base+path,wait_until='domcontentloaded');p.wait_for_function("window.napkinReady===true || !!document.querySelector('.error-panel')");p.evaluate('document.fonts.ready');p.wait_for_timeout(100)
  def snap(p,folder,tag,extra=None):
   folder.mkdir(exist_ok=True,parents=True);p.mouse.move(1,1);p.wait_for_timeout(80);p.screenshot(path=folder/(tag+'.png'),animations='disabled')
   with gzip.open(folder/(tag+'.html.gz'),'wt',encoding='utf8',compresslevel=4) as f:f.write(p.content())
   data=p.evaluate("""()=>({url:location.href,title:document.title,theme:document.documentElement.dataset.theme,viewport:[innerWidth,innerHeight],scrollWidth:document.documentElement.scrollWidth,text:document.body.innerText,controls:[...document.querySelectorAll('button,a[href],select,input,[role=button]')].filter(e=>e.getClientRects().length).map(e=>{let r=e.getBoundingClientRect();return {text:e.getAttribute('aria-label')||e.title||e.textContent.trim(),href:e.getAttribute('href'),rect:[r.x,r.y,r.width,r.height]}})})""")
   if extra:data.update(extra)
   assert data['scrollWidth']<=data['viewport'][0],(tag,data['scrollWidth'])
   assert not RAW_MODULE.search(data['text']),(tag,RAW_MODULE.findall(data['text']))
   (folder/(tag+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
  def inspector_geometry(p):
   return p.locator('.at-inspector').evaluate("""el=>{const B=e=>{let r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};return {width:el.clientWidth,scrollWidth:el.scrollWidth,rows:[...el.querySelectorAll('.at-chlinks>div')].map(r=>({width:r.clientWidth,scrollWidth:r.scrollWidth,rect:B(r),actions:[...r.querySelectorAll('.at-chlinks-actions>*')].map(a=>({name:a.getAttribute('aria-label')||a.textContent.trim(),rect:B(a)}))}))}}""")
  def no_actions_overlap(d):
   assert d['scrollWidth']<=d['width']+1,d
   assert len(d['rows'])==8,len(d['rows'])
   for row in d['rows']:
    assert row['scrollWidth']<=row['width']+1,row
    for i,a in enumerate(row['actions']):
     r=a['rect'];p=row['rect'];assert r[0]>=p[0]-.5 and r[0]+r[2]<=p[0]+p[2]+.5,(a,row)
     assert not any(overlaps(r,b['rect']) for b in row['actions'][:i]),(a,row)
  for w,h,t in [(1280,800,'paper')]+[(375,812,t) for t in ('paper','sepia','ink')]:
   p=pg(w,h,t);f=out/f'{w}-{t}'
   go(p,'/?view=atlas');p.wait_for_selector('.at-overview');assert p.locator('.at-overview').count()==19
   p.get_by_role('button',name=re.compile(r'^Linear Algebra, 8 chapters$')).click();p.wait_for_selector('.at-inspector .at-chlinks-actions')
   d=inspector_geometry(p);no_actions_overlap(d)
   b15=p.locator('.at-inspector [data-blue="15"]');assert b15.count()==1 and 'Inspect sections of Ch. 15' in b15.get_attribute('aria-label');b15.scroll_into_view_if_needed();snap(p,f,'01-linear-algebra-inspector',{'inspectorGeometry':d});b15.click()
   p.locator('.at-blue').wait_for();title=p.locator('.at-blue>div b').filter(has_text='§15.2').inner_text()
   assert 'V ≅ V∨' in title and not RAW_TEX.search(title),title
   assert p.locator('.at-blue>div b').evaluate_all("es=>es.every(e=>! /\\\\[A-Za-z]+/.test(e.innerText))")
   assert p.locator('.at-inspector').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
   p.locator('.at-blue>div').filter(has_text='§15.2').first.scroll_into_view_if_needed();snap(p,f,'02-ch15-blueprint',{'sectionTitle':title})
   # Actual back navigation both ways uses delegated existing controls.
   p.get_by_role('button',name='← Linear Algebra',exact=True).click();p.wait_for_selector('.at-chlinks-actions');no_actions_overlap(inspector_geometry(p));p.locator('.at-inspector [data-blue="15"]').click()
   p.locator('.at-blue>div').filter(has_text='§15.2').first.get_by_role('button',name='Peek section').click();p.wait_for_function("document.querySelector('.at-peek')?.innerText.trim()!=='Loading…' && !!document.querySelector('.at-peek > *')")
   assert p.locator('.at-inspector .at-back').inner_text()=='← Ch. 15 Sections';snap(p,f,'03-ch15-peek')
   p.get_by_role('button',name='← Ch. 15 Sections',exact=True).click();p.wait_for_selector('.at-blue');assert p.locator('.at-blue>div b').filter(has_text='§15.2').inner_text()==title;snap(p,f,'04-ch15-back')
   go(p,'/?view=atlas&pathTo=ch-25');p.wait_for_selector('.at-path-control select');sel=p.get_by_role('combobox',name='Path destination');assert sel.input_value()=='ch-25';assert sel.locator('option[value="ch-25"]').count()==1
   assert p.locator('.at-summary ol a').filter(has_text=re.compile("Shor",re.I)).count()==1;snap(p,f,'05-shor-reading-path',{'pathChapters':p.locator('.at-summary ol a').all_inner_texts()})
   go(p,'/?lens=web&new=1');inp=p.get_by_role('searchbox',name='Search statements');inp.fill('Definition E.1.1');p.wait_for_selector('.dw-search-result button');card=p.locator('.dw-search-result button').filter(has_text='Definition E.1.1').first;assert 'appendix e' in card.inner_text().casefold(),card.inner_text();snap(p,f,'06-web-appendix-search');card.click();p.wait_for_selector('.dw-card');snap(p,f,'07-web-appendix-card')
   go(p,'/panorama/?seed=ch-304-stmt-0');p.wait_for_selector('.np-promoted[data-node="ch-304-stmt-0"]');p.wait_for_timeout(450);hdr=p.locator('.np-promoted[data-node="ch-304-stmt-0"] header').inner_text();assert 'appendix e' in hdr.casefold(),hdr;snap(p,f,'08-panorama-appendix-card',{'promotedTitle':hdr})
   # Exact live canvas hover on the same Appendix E statement after reducing zoom.
   p.get_by_role('button',name='Close Inspector').click();p.get_by_role('button',name='Zoom out').click();p.get_by_role('button',name='Zoom out').click();p.wait_for_timeout(160)
   n=next(n for n in layout['nodes'] if n[0]=='ch-304-stmt-0');root=p.locator('.np-root');ds=root.evaluate('e=>({...e.dataset})');r=p.locator('.np-sheet').bounding_box();z=float(ds['panoramaZoom']);x=(n[1]-float(ds['panoramaViewX']))*z+r['width']/2;y=(n[2]-float(ds['panoramaViewY']))*z+r['height']/2
   if 0<x<w and 0<y<h:
    p.mouse.move(r['x']+x,r['y']+y);p.wait_for_timeout(120)
    if p.locator('.np-hover').is_visible():assert 'appendix e' in p.locator('.np-hover').inner_text().casefold(),p.locator('.np-hover').inner_text()
   if w<768:
    go(p,'/read/terminology-on-sets-and-functions/');p.get_by_role('combobox',name='Reading status').select_option('reading');p.wait_for_timeout(350);go(p,'/');p.wait_for_selector('.at-home');cta=p.locator('.at-continue a');assert cta.inner_text()=='Continue reading →',cta.inner_text();assert 'terminology-on-sets-and-functions' in cta.get_attribute('href');snap(p,f,'09-mobile-home-appendix')
    go(p,'/panorama/');p.wait_for_selector('[data-panorama-ready=true]');p.wait_for_timeout(200)
    data=p.locator('.np-root').evaluate("""e=>({labels:JSON.parse(e.dataset.panoramaTerritoryLabels),suppressed:JSON.parse(e.dataset.panoramaTerritoryLabelsSuppressed),camera:JSON.parse(e.dataset.panoramaTerritoryCamera)})""")
    c=data['camera'];z=c['z'];defscreen=lambda a:[(a[0]-c['x'])*z+c['w']/2,(a[1]-c['y'])*z+c['h']/2,a[2]*z,a[3]*z]
    domains=[(x['id'],defscreen(x['rect'])) for x in layout['domains']]
    primary=set(n['id'] for n in layout['domains']);hits=[]
    for i,a in enumerate(data['labels']):
     owner,r=a['owner'],a['rect'];hits.extend((owner,'label',q['owner']) for q in data['labels'][:i] if overlaps(r,q['rect']));hits.extend((owner,'other domain',n) for n,q in domains if n!=owner and overlaps(r,q))
     for plate in layout['chapters']:
      own=plate['domain']>=0 and layout['domains'][plate['domain']]['id']==owner
      if not own and overlaps(r,defscreen(plate['rect'])):hits.append((owner,'other plate',plate['n']))
    assert not hits,hits;entry={n['id'] for n in layout['domains'] if n['entry']};rendered={q['owner'] for q in data['labels']}
    if not partial:
     assert (entry|{'lin-alg'})<=rendered and len(data['labels'])>=16,{'missing':list((entry|{'lin-alg'})-rendered),'data':data}
     leaders=[q for q in data['labels'] if q.get('leader')]
     assert leaders and any(q['owner']=='abs-alg' for q in leaders),leaders
     for q in leaders:
      assert q['rect'][1]>=64 and q['rect'][3]==14 and not any(overlaps(q['leader'],b['rect']) for b in data['labels']),q
     abs_label=next(q for q in leaders if q['owner']=='abs-alg');assert abs_label['text']=='Abstract Algebra'
    snap(p,f,'10-mobile-entry-labels',{'panoramaGeometry':data,'otherLabelTerritoryPlateOverlaps':hits,'requiredEntryLabels':sorted(entry),'renderedEntryLabels':sorted(entry&rendered)})
    if not partial:
     c=abs_label['rect'];cv=p.locator('.np-sheet').bounding_box();p.touchscreen.tap(cv['x']+c[0]+c[2]/2,cv['y']+c[1]+c[3]/2)
     p.wait_for_function("document.querySelector('.np-root')?.dataset.panoramaDomainFocus==='abs-alg' && Number(document.querySelector('.np-root')?.dataset.panoramaLod)>=1")
     p.wait_for_timeout(450);viewdata=p.locator('.np-root').evaluate('e=>({...e.dataset})');center=next(q['centroid'] for q in layout['domains'] if q['id']=='abs-alg')
     assert abs(float(viewdata['panoramaViewX'])-center[0])<1 and abs(float(viewdata['panoramaViewY'])-center[1])<1,viewdata
     snap(p,f,'11-mobile-entry-callout-tapped',{'actualTouchTarget':abs_label,'focusedDomain':viewdata['panoramaDomainFocus'],'camera':[viewdata['panoramaViewX'],viewdata['panoramaViewY'],viewdata['panoramaZoom']]})
   results.append({'viewport':[w,h],'theme':t,'title':title,'blueprintActions':len(d['rows']),'shorIncluded':True,'rawInternalModuleLabels':0});(out/'observed.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
   p.context.close();print('PASS',w,h,t,'actual Blueprint, Peek/back, Shor path, Web/Panorama Appendix label and mobile gates',flush=True)
  # Full non-mobile Panorama: unchanged 21 labels, no leaders; desktop path summary moved above legend.
  for w,h in [(820,1180),(1280,800),(1440,900)]:
   p=pg(w,h,'paper');f=out/f'{w}-paper';go(p,'/panorama/');p.wait_for_selector('[data-panorama-ready=true]');p.wait_for_timeout(150)
   d=p.locator('.np-root').evaluate("""e=>({labels:JSON.parse(e.dataset.panoramaTerritoryLabels),camera:JSON.parse(e.dataset.panoramaTerritoryCamera)})""");c=d['camera'];z=c['z'];scr=lambda a:[(a[0]-c['x'])*z+c['w']/2,(a[1]-c['y'])*z+c['h']/2,a[2]*z,a[3]*z]
   terr=[(n['id'],scr(n['rect'])) for n in layout['domains']]+[(n['title'],scr(n['rect'])) for n in layout['auxiliary']];plates=[(str(n['n']),scr(n['rect'])) for n in layout['chapters']]
   assert len(d['labels'])==21 and not any(q.get('leader') for q in d['labels'])
   collisions=[]
   for i,q in enumerate(d['labels']):
    r=q['rect'];owner=q['owner'];collisions.extend((owner,'domain',n) for n,a in terr if n!=owner and overlaps(r,a));collisions.extend((owner,'plate',n) for n,a in plates if overlaps(r,a));collisions.extend((owner,'label',a['owner']) for a in d['labels'][:i] if overlaps(r,a['rect']))
   assert not collisions,collisions;snap(p,f,'12-nonmobile-panorama-labels',{'panoramaGeometry':d,'overlaps':collisions})
   if w>=1024:
    go(p,'/?view=atlas&pathTo=ch-84');p.wait_for_selector('.at-summary');cta=p.get_by_role('link',name=re.compile('Start Reading Path'));cta.scroll_into_view_if_needed()
    rect=lambda a:[a['x'],a['y'],a['width'],a['height']]
    summary=rect(p.locator('.at-summary').bounding_box());legend=rect(p.locator('.at-legend').bounding_box());button=rect(cta.bounding_box())
    assert not overlaps(summary,legend) and not overlaps(button,legend);assert button[1]>=summary[1] and button[1]+button[3]<=summary[1]+summary[3]+.5
    assert p.locator('.at-summary').evaluate("e=>getComputedStyle(e).bottom")=='112px';snap(p,f,'13-reading-path-summary-clear',{'summaryRect':summary,'legendRect':legend,'ctaRect':button})
   p.context.close();print('PASS preserved non-mobile labels/summary',w,h,flush=True)
  # Actual rigid cluster from the source section used in Neon inspection.
  p=pg(1280,800,'paper');f=out/'1280-paper';go(p,'/?lens=web&seed=sec:example_spec_Zc60');p.wait_for_selector('.dw-card');p.wait_for_timeout(150);p.get_by_role('button',name='Save to My Board',exact=True).click();p.locator('#edition-toast a.ed-toast-action').wait_for();p.locator('#edition-toast a.ed-toast-action').click();p.wait_for_function("document.querySelector('.at-stage')?.dataset.focusedCluster");p.wait_for_timeout(450)
  q=p.locator('.at-personal').evaluate_all("""es=>es.map(e=>({title:e.querySelector('h3')?.textContent,rect:((r)=>[r.x,r.y,r.width,r.height])(e.getBoundingClientRect()),styleH:e.style.height,styleW:e.style.width,kind:e.className,scrollWidth:e.querySelector('.at-snippet')?.scrollWidth,clientWidth:e.querySelector('.at-snippet')?.clientWidth,padding:e.querySelector('.at-snippet')?getComputedStyle(e.querySelector('.at-snippet')).paddingBottom:null}))""")
  txt=p.locator('.at-lines text').evaluate_all("""es=>es.map(e=>({text:e.textContent,anchor:e.getAttribute('text-anchor'),size:getComputedStyle(e).fontSize,rect:((r)=>[r.x,r.y,r.width,r.height])(e.getBoundingClientRect())}))""")
  explicit=[x for x in txt if x['text']=='Explicit reference'];assert explicit and all(x['anchor']=='middle' and x['size']=='12px' for x in explicit),txt
  assert any(x['text']=='Cited source' for x in txt) and all(x['anchor']=='middle' and x['size']=='12px' for x in txt),txt
  assert not any(overlaps(x['rect'],card['rect']) for x in txt for card in q),(txt,q)
  assert len(q)==4 and all(x['scrollWidth']<=x['clientWidth'] for x in q),q
  assert all(x['styleW']=='310px' and x['styleH']=='240px' for x in q if 'at-book_pin' in x['kind']),q
  section=p.locator('.at-book_pin').filter(has=p.locator('h3').filter(has_text='§86.9')).first;snippet=section.locator('.at-snippet')
  p.wait_for_function("()=>[...document.querySelectorAll('.at-personal')].some(e=>e.querySelector('h3')?.textContent.includes('§86.9')&&e.querySelector('.at-snippet')?.textContent.includes('Chinese remainder theorem'))")
  assert snippet.inner_text().count('§86.9')==0 and 'Chinese remainder theorem' in snippet.inner_text()
  ex=p.locator('.at-book_pin').filter(has=p.locator('h3').filter(has_text='Example 83.3.3')).first;math=ex.locator('.at-snippet math[display=block]').first;math.wait_for()
  bounds=math.evaluate("""e=>{let r=e.getBoundingClientRect(),s=e.closest('.at-snippet').getBoundingClientRect();return {math:[r.x,r.y,r.width,r.height],snippet:[s.x,s.y,s.width,s.height],padding:getComputedStyle(e.closest('.at-snippet')).paddingBottom,styleHeight:e.closest('.at-personal').style.height}}""")
  assert bounds['padding']=='4px' and bounds['styleHeight']=='240px'
  mr,sr=bounds['math'],bounds['snippet'];bounds['mathClippedPx']=max(0,mr[1]+mr[3]-(sr[1]+sr[3]));assert mr[1]>=sr[1] and bounds['mathClippedPx']==0,bounds
  snap(p,f,'p0-rigid-cluster-focus',{'cards':q,'connectorLabels':txt,'mathBounds':bounds,'sectionSnippet':snippet.inner_text()});p.context.close()
  print('PASS rigid saved Web: connector labels entirely clear, section heading dedup source opening body, Example 83.3.3 full display MathML',flush=True)
  assert not errors,errors;assert not console_errors,console_errors;assert not offsite,offsite
  b.close()
 server.shutdown()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'stage2-atlas');p.add_argument('--partial',action='store_true');a=p.parse_args();run(a.output,a.partial)
