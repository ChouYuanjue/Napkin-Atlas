"""Neon v5 P0.5/P1.5 real Chromium verification, with unmodified screenshots and measured geometry."""
from pathlib import Path
import argparse,functools,http.server,threading,os,json,math
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def copyfile(self,src,dst):
  try:super().copyfile(src,dst)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
def overlaps(a,b,pad=0):return a[0]<b[0]+b[2]+pad and a[0]+a[2]+pad>b[0] and a[1]<b[1]+b[3]+pad and a[1]+a[3]+pad>b[1]
def box(r):return [r['x'],r['y'],r['width'],r['height']]
def run(out):
 out.mkdir(exist_ok=True,parents=True)
 g=json.loads((ROOT/'site/edition/atlas/graph.json').read_text(encoding='utf8'));layout=json.loads((ROOT/'site/edition/data/panorama-layout.json').read_text(encoding='utf8'))
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}';results=[];errors=[];offsite=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM_PATH'))
  def page(w,h,t):
   ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=w<1024,service_workers='block');p=ctx.new_page();p.set_default_timeout(12000);p.add_init_script(f"localStorage.setItem('napkin-edition-theme',{json.dumps(t)})");p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:offsite.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base+'/') else None);return p
  def go(p,path):
   p.goto(base+path,wait_until='domcontentloaded');p.wait_for_function("window.napkinReady===true || !!document.querySelector('.error-panel')");p.evaluate('document.fonts.ready');p.wait_for_timeout(120)
  def db(p,bid='atlas-overlay'):
   return p.evaluate("""async id=>{const {db}=await import('/edition/storage.js');return db.get('napkinBoards',id)}""",bid)
  def new_pin(p):
   old=p.locator('#edition-toast a.ed-toast-action');before=old.get_attribute('href') if old.count() else None
   p.locator('.nr-reading .statement[id]').filter(has=p.get_by_role('button',name='Pin to Napkin',exact=True)).first.get_by_role('button',name='Pin to Napkin',exact=True).click()
   p.wait_for_function("old=>{const a=document.querySelector('#edition-toast a.ed-toast-action');return a&&a.getAttribute('href')!==old}",arg=before)
   p.locator('#edition-toast a.ed-toast-action').wait_for();a=p.locator('#edition-toast a.ed-toast-action')
   assert p.locator('#edition-toast').inner_text().startswith('Pinned to My Board'),p.locator('#edition-toast').inner_text()
   assert a.inner_text().strip()=='View →'
   return a.get_attribute('href')
  def card_geometry(p,id):
   p.wait_for_function("id=>document.querySelector('.at-stage')?.dataset.focusedPin===id",arg=id);p.wait_for_timeout(100)
   item=p.locator('.at-personal[data-item='+json.dumps(id)+']');item.wait_for();r=box(item.bounding_box());field=box(p.locator('.at-field').bounding_box())
   # Check every source island footprint with current actual world matrix at the current LOD.
   geom=p.evaluate("""async()=>{const m=await import('/edition/atlas/model.js'),g=await fetch('/edition/atlas/graph.json').then(r=>r.json()),f=document.querySelector('.at-field').getBoundingClientRect(),t=new DOMMatrix(getComputedStyle(document.querySelector('.at-world')).transform),l=m.level(t.a);
   const rects=g.nodes.map(n=>{const [x,y]=m.center(n,l),[w,h]=m.dimensions(n,l);return [n.id,[f.x+t.e+(x-w/2)*t.a,f.y+t.f+(y-h/2)*t.d,w*t.a,h*t.d]]});return {rects,zoom:t.a}}""")
   assert len(geom['rects'])==19
   if db(p)['id']=='atlas-overlay':assert not any(overlaps(r,a) for _,a in geom['rects']),(r,geom)
   controls=p.locator('.at-board-menu,.at-tools,.at-zoom,.at-map,.at-path-control,.at-legend,.at-palette').evaluate_all("""es=>es.filter(e=>!e.hidden&&e.getClientRects().length&&getComputedStyle(e).display!=='none').map(e=>{let r=e.getBoundingClientRect();return [e.className,[r.x,r.y,r.width,r.height]]})""")
   assert not any(overlaps(r,a) for _,a in controls),(r,controls)
   assert r[0]>=field[0] and r[1]>=field[1] and r[0]+r[2]<=field[0]+field[2]+.5 and r[1]+r[3]<=field[1]+field[3]+.5,(r,field)
   return {'cardRect':r,'islands':geom['rects'],'chrome':controls,'zoom':geom['zoom']}
  def labels(p,compact):
   r=p.locator('.np-root').evaluate("""e=>({labels:JSON.parse(e.dataset.panoramaTerritoryLabels),suppressed:JSON.parse(e.dataset.panoramaTerritoryLabelsSuppressed),camera:JSON.parse(e.dataset.panoramaTerritoryCamera)})""")
   z=r['camera']['z'];X=r['camera']['x'];Y=r['camera']['y'];W=r['camera']['w'];H=r['camera']['h']
   def screen(a):return [(a[0]-X)*z+W/2,(a[1]-Y)*z+H/2,a[2]*z,a[3]*z]
   territories=[(d['id'],screen(d['rect'])) for d in layout['domains']]+[(d['title'],screen(d['rect'])) for d in layout['auxiliary']];plates=[(str(c['n']),layout['domains'][c['domain']]['id'] if c['domain']>=0 else None,screen(c['rect'])) for c in layout['chapters']]
   hits=[]
   for i,a in enumerate(r['labels']):
    owner,rect=a['owner'],a['rect'];assert rect[0]>=0 and rect[1]>=0 and rect[0]+rect[2]<=W+.5 and rect[1]+rect[3]<=H+.5,(owner,rect)
    hits.extend((owner,'territory',n) for n,q in territories if owner!=n and overlaps(rect,q,.49))
    hits.extend((owner,'chapter',n) for n,domain,q in plates if (not compact or owner!=domain) and overlaps(rect,q,.49))
    hits.extend((owner,'label',b['owner']) for b in r['labels'][:i] if overlaps(rect,b['rect'],.49))
   assert not hits,hits
   if not compact:
    assert len(r['labels'])==21,len(r['labels'])
    p0=next(a for a in r['labels'] if a['owner'].startswith('Probability'))
    measure=next(q for n,q in territories if n=='measure-pr');assert not overlaps(p0['rect'],measure)
    if W==820:
     box0=next(q for n,q in territories if n.startswith('Probability'));assert abs(p0['rect'][1]-(box0[1]+box0[3]+3))<.5
   else:
    prob=next((a for a in r['labels'] if a['owner'].startswith('Probability')),None)
    if prob:assert prob.get('text')=='Probability (Ch. 40-42)' and prob['rect'][3]==14
    else:
     suppressed=next(a for a in r['suppressed'] if a['owner'].startswith('Probability'))
     assert all(any(overlaps(c,q,.49) for n,q in territories if n!=suppressed['owner']) or any(overlaps(c,q,.49) for n,domain,q in plates) or any(overlaps(c,b['rect'],.49) for b in r['labels']) for c in [suppressed['above'],suppressed['below']]),suppressed
   r['overlaps']=hits;return r
  for w,h in [(1280,800),(820,1180),(375,812)]:
   for theme in ('paper','sepia','ink'):
    folder=out/f'{w}-{theme}';folder.mkdir(exist_ok=True);p=page(w,h,theme);result={'viewport':[w,h],'theme':theme}
    go(p,'/read/ch-01-groups/#def:group');href=new_pin(p);p.screenshot(path=folder/'p0-pin-toast.png')
    board=db(p);assert len(board['items'])==1
    it=board['items'][0];assert it['kind']=='book_pin' and (it['x'],it['y'])==(30,1090),it;assert href.endswith('&pin='+it['id']),href
    p.locator('#edition-toast a.ed-toast-action').click();p.wait_for_function("location.search.includes('pin=')")
    result['pin']=card_geometry(p,it['id']);p.screenshot(path=folder/'p0-pin-focus.png')
    if w>=768:assert p.locator('.at-orientation').get_by_role('button',name='My Board (1 item)',exact=True).is_visible()
    # Actual path chooser, preserving exact widened desktop maximum.
    p.locator('.at-tools').get_by_role('button',name='Reading Path',exact=True).click();select=p.get_by_role('combobox',name='Path destination');select.select_option('ch-84')
    if w>=768:assert select.evaluate("e=>getComputedStyle(e).maxWidth")=='225px'
    p.screenshot(path=folder/'p15-path-picker.png')
    go(p,'/?lens=web&new=1');p.wait_for_selector('.dw-trail-badge');assert p.locator('.dw-trail-badge').first.evaluate("e=>getComputedStyle(e).paddingRight")=='18px'
    sr=p.locator('.dw-search-wrap .sr-only');assert sr.evaluate("e=>{const r=e.getBoundingClientRect();return r.width<=1&&r.height<=1}"),sr.bounding_box()
    p.screenshot(path=folder/'p15-web-launch.png')
    go(p,'/panorama/');p.wait_for_selector('[data-panorama-ready=true]');p.wait_for_timeout(140);result['panorama']=labels(p,w<768)
    if w<768:
     assert not p.locator('.np-minimap').is_visible() and not p.locator('.np-zoom a').is_visible()
     compact=p.locator('.np-census-compact');assert compact.is_visible() and '2,705 statements · 1,043 refs' in compact.inner_text()
     for b in compact.get_by_role('button').all():
      tr=b.bounding_box();assert tr and tr['x']>=0 and tr['x']+tr['width']<=w
     assert compact.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    p.screenshot(path=folder/'p15-panorama-fit.png')
    if w<768:
     compact.get_by_role('button',name='Provenance legend').click();p.locator('.np-legend-census').wait_for();assert '19 domains' in p.locator('.np-legend-census').inner_text() and '2 supplemental territories' in p.locator('.np-legend-census').inner_text();p.screenshot(path=folder/'p15-mobile-full-counts.png');p.get_by_role('button',name='Close legend').click()
     compact.get_by_role('button',name='Statement Directory').click();p.get_by_role('searchbox',name='Search statement directory').fill('Random variables');assert 'Random variables' in p.locator('.np-dir-list').inner_text();p.get_by_role('button',name='Close directory').click()
    # Escape closes the actual global dialog without navigating away.
    p.locator('#tools-open').click();p.wait_for_selector('#edition-dialog[open]');p.locator('#edition-dialog').focus();p.keyboard.press('Escape');p.wait_for_function("!document.getElementById('edition-dialog').open");assert p.url.startswith(base+'/panorama') and p.locator('.np-root').count()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    results.append(result);(out/'observed.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8');p.context.close()
    print('PASS',w,h,theme,'book pin/toast/focus, path, Web badge, Panorama labels',len(result['panorama']['labels']),'Escape',flush=True)
  # Actual repeated pins, existing-item lattice skip, and rigid visible Web save via UI.
  p=page(1280,800,'paper');go(p,'/read/ch-01-groups/#def:group')
  for i in range(5):new_pin(p)
  b=db(p);assert [(x['x'],x['y']) for x in b['items']]==[(30+340*(i%4),1090+500*(i//4)) for i in range(5)],[(x['x'],x['y']) for x in b['items']]
  go(p,'/?lens=web&seed=sec:example_spec_Zc60');p.wait_for_selector('.dw-card');p.wait_for_timeout(200)
  coords=p.locator('.dw-cards .dw-card').evaluate_all("""els=>els.map(e=>({id:e.dataset.id,x:parseFloat(e.style.left),y:parseFloat(e.style.top),w:parseFloat(e.style.width),h:parseFloat(e.style.height)}))""");assert len(coords)>=3
  p.get_by_role('button',name='Save to My Board',exact=True).click();p.locator('#edition-toast a.ed-toast-action').wait_for()
  b2=db(p);added=b2['items'][5:];assert len(added)==len(coords),(len(added),len(coords))
  assert len(b2['connectors'])>0
  minX=min(x['x'] for x in coords);minY=min(x['y'] for x in coords);ax=min(x['x'] for x in added);ay=min(x['y'] for x in added)
  assert ax==30 and (ay-1090)%280==0,(ax,ay)
  shape0=sorted((round(x['x']-minX,6),round(x['y']-minY,6),x['w'],x['h']) for x in coords);shape1=sorted((round(x['x']-ax,6),round(x['y']-ay,6),x['w'],x['h']) for x in added);assert shape0==shape1,(shape0,shape1)
  assert not any(overlaps([it['x'],it['y'],it['w'],it['h']],[other['x'],other['y'],other['w'],other['h']],24) for it in added for other in b['items'])
  assert 'Saved '+str(len(added))+' web cards to My Board' in p.locator('#edition-toast').inner_text()
  p.screenshot(path=out/'p0-rigid-cluster-toast.png');p.locator('#edition-toast a.ed-toast-action').click();p.wait_for_function("document.querySelector('.at-stage')?.dataset.focusedCluster");p.wait_for_timeout(100);p.screenshot(path=out/'p0-rigid-cluster-focus.png')
  # Actual custom board creation and pin from Reader keep viewport-centred collision policy.
  p.locator('.at-board-dropdown summary').click();p.get_by_role('combobox',name='Napkin board').select_option('+');p.locator('.at-dialog input').fill('Synthetic blank test');p.get_by_role('button',name='Create board').click();p.wait_for_function("localStorage.getItem('napkin-active-board')!=='atlas-overlay'")
  bid=p.evaluate("localStorage.getItem('napkin-active-board')");go(p,'/read/ch-01-groups/#def:group');new_pin(p);new_pin(p);custom=db(p,bid);assert len(custom['items'])==2 and len(db(p)['items'])==len(b2['items'])
  a,c=custom['items'];assert not overlaps([a['x'],a['y'],a['w'],a['h']],[c['x'],c['y'],c['w'],c['h']],24)
  assert not errors,errors;assert not offsite,offsite
  print('PASS 5 actual tray pins, true rigid cluster shape and collision shift, View action, custom board creation and collision avoidance, zero JS/offsite')
  p.context.close();browser.close()
 server.shutdown()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'neon-atlas');run(a.parse_args().output)
