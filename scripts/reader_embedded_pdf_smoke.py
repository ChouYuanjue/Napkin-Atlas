"""Actual source PDF image normalization and original figure-anchor parity."""
import argparse,base64,gzip,hashlib,json,math,socket,subprocess,sys,time,urllib.request,xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
import fitz
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('output',type=Path)
parser.add_argument('--candidate',type=Path,default=root)
parser.add_argument('--baseline-proof',type=Path,required=True)
parser.add_argument('--source',type=Path,required=True)
a=parser.parse_args();candidate=a.candidate.resolve();site=candidate/'site';out=a.output;out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
figmap=json.loads((site/'edition/data/embedded-pdf-figures.json').read_text('utf8'));assert figmap['schema']==1
baseline=json.loads(a.baseline_proof.read_text('utf8'));rows=defaultdict(dict);source_proof=[]
for f in (site/'semantic').glob('ch-*.fragment.html'):
 text=f.read_text('utf8')
 if '<embed' not in text:continue
 n=int(f.name.split('-')[1].split('.')[0]);s=BeautifulSoup(text,'html.parser')
 for node in s.select('embed[src]'):
  raw=node['src'];assert raw in figmap['figures'];rows[n][raw]={'style':node.get('style'),'width':node.get('width'),'height':node.get('height'),'caption':node.parent.get_text(' ',strip=True)}
assert {p for rr in rows.values() for p in rr}==set(figmap['figures']) and len(figmap['figures'])==12 and len(rows)==8
for raw,record in figmap['figures'].items():
 pdf=a.source/raw;svg=site/record['src'].lstrip('/');assert record['sourcePath']==raw
 assert sha(pdf)==record['sourceSha256'] and sha(svg)==record['svgSha256']
 assert sorted(record['chapterIds'])==sorted(n for n,rr in rows.items() if raw in rr)
 with fitz.open(pdf) as d:
  assert len(d)==1 and math.isclose(d[0].rect.width,record['widthPt'],abs_tol=.00001) and math.isclose(d[0].rect.height,record['heightPt'],abs_tol=.00001)
  result={'raw':raw,'sourceSha256':sha(pdf),'svgSha256':sha(svg),'chapterIds':record['chapterIds'],'widthPt':record['widthPt'],'heightPt':record['heightPt'],'conversion':record.get('conversion')}
  if raw=='media/cone.pdf':
   # Independent exact byte and pixel validation of fallback rather than trusting metadata.
   doc=ET.fromstring(svg.read_bytes());images=doc.findall('.//{http://www.w3.org/2000/svg}image');assert len(images)==1
   data=images[0].get('{http://www.w3.org/1999/xlink}href') or images[0].get('href')
   assert data.startswith('data:image/png;base64,')
   png=base64.b64decode(data.split(',',1)[1],validate=True)
   original=d[0].get_pixmap(matrix=fitz.Matrix(4,4),alpha=False)
   assert png==original.tobytes('png');decoded=fitz.Pixmap(png)
   assert (decoded.width,decoded.height,decoded.n,decoded.samples)==(original.width,original.height,original.n,original.samples)
   result['coneFallback']={'scale':4,'size':[original.width,original.height],'pngSha256':hashlib.sha256(png).hexdigest(),'byteAndPixelIdentical':True}
  source_proof.append(result)
for n in rows:assert sha(site/'semantic'/f'ch-{n}.fragment.html')==baseline['chapters'][str(n)]['fragmentSha256']
sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();base=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,str(candidate/'serve.py'),'--port',str(port)],cwd=candidate,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for _ in range(100):
 try:
  if urllib.request.urlopen(base+'/').status==200:break
 except:time.sleep(.1)
else:raise RuntimeError('serve.py failed')
report={'mapSha256':sha(site/'edition/data/embedded-pdf-figures.json'),'readerSha256':sha(site/'edition/reader.js'),'normalizerSha256':sha(site/'edition/reader-normalize.js'),'sourceProof':source_proof,'routes':[],'lightbox':[],'negativeTests':[]}
def save():
 (out/'embedded-pdf-reader-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def monitor(p):
 events={'requests':[],'httpErrors':[],'consoleErrors':[],'pageErrors':[],'offsite':[],'requestFailed':[]}
 def req(r):
  events['requests'].append([r.resource_type,r.url])
  if r.url.startswith(('http:','https:')) and not r.url.startswith(base):events['offsite'].append(r.url)
 p.on('request',req);p.on('response',lambda r:events['httpErrors'].append([r.status,r.url]) if r.status>=400 else None);p.on('console',lambda m:events['consoleErrors'].append(m.text) if m.type=='error' else None);p.on('pageerror',lambda e:events['pageErrors'].append(str(e)));p.on('requestfailed',lambda r:events['requestFailed'].append([r.url,r.failure]))
 return events
def no_errors(events):
 assert not any(events[x] for x in ('httpErrors','consoleErrors','pageErrors','offsite','requestFailed')),events
 assert not any('/3dfigures/pdf/' in u or '/media/earth.pdf' in u or '/media/cone.pdf' in u or '/media/tangent.pdf' in u for _,u in events['requests']),events['requests']
def screenshot(p,name):
 target=out/name;target.parent.mkdir(parents=True,exist_ok=True)
 p.screenshot(path=str(target)+'.png',animations='disabled')
 Path(str(target)+'.html.gz').write_bytes(gzip.compress(p.content().encode('utf8'),mtime=0))
 return name
def path_for(n):
 return '/read/'+next((site/'read').glob(f'ch-{n:02d}-*')).name
def dimensions(im):
 return im.evaluate("""async e=>{await e.decode();const r=e.getBoundingClientRect(),c=getComputedStyle(e);return{src:e.getAttribute('src'),currentSrc:e.currentSrc,alt:e.alt,sourcePath:e.dataset.sourcePath,sourceSha256:e.dataset.sourceSha256,svgSha256:e.dataset.svgSha256,naturalWidth:e.naturalWidth,naturalHeight:e.naturalHeight,width:r.width,height:r.height,style:e.getAttribute('style'),filter:c.filter,background:c.backgroundColor,figureId:e.closest('figure')?.id,caption:e.closest('figure')?.querySelector('figcaption')?.innerText||null}}""")
try:
 with sync_playwright() as pw:
  exe=next((str(x) for x in [Path(pw.chromium.executable_path),Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')] if x.is_file()),None)
  b=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}));report['chromium']=b.version
  def context(width=1280,height=800):
   c=b.new_context(viewport={'width':width,'height':height},device_scale_factor=1,service_workers='block');p=c.new_page();p.set_default_timeout(15000);return c,p,monitor(p)
  # Default Topic Map and an unaffected reader do not request this map at runtime.
  c,p,ev=context()
  try:
   p.goto(base+'/',wait_until='domcontentloaded');p.wait_for_function('window.napkinReady===true');p.wait_for_selector('.at-stage')
   p.goto(base+'/read/ch-01-groups',wait_until='domcontentloaded');p.wait_for_function('window.napkinReady===true');p.wait_for_selector('.nr-glance')
   assert not any('/embedded-pdf-figures.json' in u for _,u in ev['requests']);no_errors(ev)
   report['lazyMapUnaffectedRoutes']=ev
  finally:c.close()
  for theme in ('paper','ink'):
   for slash in (True,False):
    for n,expected in sorted(rows.items()):
     c,p,ev=context()
     try:
      path=path_for(n)+('/' if slash else '');p.goto(base+path,wait_until='domcontentloaded');p.wait_for_function('window.napkinReady===true');p.wait_for_selector('.nr-glance')
      p.evaluate("t=>{document.documentElement.dataset.theme=t;return document.fonts.ready}",theme)
      assert p.locator('.nr-reading embed').count()==0
      prev=baseline['chapters'][str(n)]['figureIds']
      now=p.evaluate("""()=>[...document.querySelectorAll('.nr-reading figure img:not([data-source-pdf])')].map(e=>({src:e.getAttribute('src'),id:e.closest('figure').id}))""")
      assert now==prev,(n,prev,now)
      images=[]
      for raw,old in expected.items():
       m=figmap['figures'][raw];im=p.locator('.nr-reading img[data-source-pdf="'+raw+'"]')
       expect(im).to_have_count(1);im.scroll_into_view_if_needed();d=dimensions(im)
       assert d['src']==m['src'] and d['currentSrc']==base+m['src'] and d['sourcePath']==raw and d['sourceSha256']==m['sourceSha256'] and d['svgSha256']==m['svgSha256'],d
       assert d['naturalWidth']>0 and d['naturalHeight']>0 and abs(d['naturalWidth']/d['naturalHeight']-m['widthPt']/m['heightPt']) < .03,(raw,d)
       assert d['alt'] and d['filter']=='none' and d['background']=='rgb(255, 255, 255)' and d['figureId'].startswith(f'fig-source-pdf-{n}-'),d
       assert d['style']==old['style'],(raw,d['style'],old['style'])
       if raw=='media/tangent.pdf':assert d['caption'] and 'Image derived from' in d['caption'] and p.locator('figure:has(img[data-source-pdf="media/tangent.pdf"]) figcaption a').count()==1,d
       assert p.evaluate('document.documentElement.scrollWidth')<=1280
       name=f'{theme}/{"slash" if slash else "no-slash"}/ch-{n}-{Path(raw).stem}'
       d['capture']=screenshot(p,name);images.append(d)
      p.wait_for_timeout(100);no_errors(ev)
      assert sum('/edition/data/embedded-pdf-figures.json' in u for _,u in ev['requests'])==1
      report['routes'].append({'chapter':n,'route':path,'theme':theme,'oldFigureIds':len(now),'oldFigureIdsIdentical':True,'images':images,'events':ev});save()
      print('PASS',theme,path,len(images),'old anchor count',len(now),flush=True)
      if n==64 and slash:
       # Original color PDF in the existing Reader lightbox, with source colors and white page.
       im=p.locator('.nr-reading img[data-source-pdf="media/earth.pdf"]');im.click();p.locator('.nr-lightbox').wait_for()
       d=dimensions(p.locator('.nr-lightbox img[data-source-pdf="media/earth.pdf"]'))
       assert d['filter']=='none' and d['background']=='rgb(255, 255, 255)' and d['naturalWidth']>0 and d['naturalHeight']>0
       surface=p.locator('.nr-image-space').bounding_box();box=p.locator('.nr-lightbox img[data-source-pdf="media/earth.pdf"]').bounding_box()
       assert math.isclose(box['width']/box['height'],figmap['figures']['media/earth.pdf']['widthPt']/figmap['figures']['media/earth.pdf']['heightPt'],rel_tol=.01),(surface,box)
       assert box['x']>=surface['x']-1 and box['y']>=surface['y']-1 and box['x']+box['width']<=surface['x']+surface['width']+1 and box['y']+box['height']<=surface['y']+surface['height']+1,(surface,box)
       d.update(surface=surface,box=box)
       d['capture']=screenshot(p,f'{theme}/lightbox-earth');report['lightbox'].append(d)
       p.get_by_role('button',name='Close figure').click();no_errors(ev);save()
     finally:c.close()
  # Browser-only intercepted fixture to prove an unverified map entry is rejected
  # before the inert embed can issue any wrong-path asset requests. Real app/map
  # files never modified, and the user workspace remains untouched.
  c,p,ev=context()
  try:
   fixture=json.loads(json.dumps(figmap));fixture['figures'].pop('media/tangent.pdf')
   p.route('**/edition/data/embedded-pdf-figures.json',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(fixture)))
   p.goto(base+path_for(43),wait_until='domcontentloaded')
   expect(p.locator('.error-panel')).to_contain_text('Verified source PDF figure unavailable: media/tangent.pdf')
   assert p.locator('embed[src]').count()==0 and not any('/media/tangent.pdf' in u for _,u in ev['requests'])
   report['negativeTests'].append({'case':'missing exact map entry (intercepted fixture)','error':p.locator('.error-panel').inner_text(),'capture':screenshot(p,'unknown-map-error'),'events':ev});save()
  finally:c.close()
  b.close()
 for n in rows:assert sha(site/'semantic'/f'ch-{n}.fragment.html')==baseline['chapters'][str(n)]['fragmentSha256']
 assert len(report['routes'])==32 and sum(len(x['images']) for x in report['routes'])==48 and len(report['lightbox'])==2
 report['passed']=True;save();print('PASS 32 routes (48 mapped original figures), 2 color lightboxes, exact pre-existing figure IDs, source SHA and cone pixels.')
finally:
 save();server.terminate();server.wait(timeout=10)
