"""Actual production-shell E2E and unmodified Antigravity v2 reader review captures."""
import json,sys,pathlib,functools,http.server,threading
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path.split('?')[0].startswith('/read/') or self.path in ('/sources','/problems','/labs','/glossary'):self.path='/index.html'
  try:return super().do_GET()
  except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):pass
def run():
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root/'site')));threading.Thread(target=server.serve_forever,daemon=True).start()
 base='http://127.0.0.1:'+str(server.server_port)
 with sync_playwright() as pw:
  paths=[pathlib.Path(pw.chromium.executable_path),pathlib.Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),pathlib.Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),pathlib.Path('/usr/bin/chromium')]
  browser=pw.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None))
  q=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1);errs=[];q.on('pageerror',lambda e:errs.append(str(e)));q.on('console',lambda m:errs.append(m.text) if m.type=='error' and ('Connections could not load' in m.text) else None);q.set_default_timeout(12000)
  def goto(path,theme='paper',connected=True):
   q.goto(base+path);q.wait_for_selector('.nr-prose');q.evaluate("t=>{document.documentElement.dataset.theme=t;return document.fonts.ready}",theme);q.wait_for_selector('.nr-connections-strip' if connected else '.nr-title')
  def shot(k):
   q.wait_for_timeout(180);q.screenshot(path=str(out/k),animations='disabled');print('capture',k,flush=True)
  def center(loc):
   loc.evaluate("e=>e.scrollIntoView({block:'center'})");q.mouse.move(6,90);q.wait_for_timeout(220)
  def target(id):return q.locator('.nr-connections-strip[data-node="'+id+'"]')
  goto('/read/ch-04-rings-and-ideals#prob:akizuki')
  row=target('prob:akizuki');assert row.count()==1;row.get_by_role('button',name='Used by 2').click()
  pane=q.locator('.nr-drawer[data-kind=connections],.nr-reader[data-panel=connections] .nr-drawer')
  expect(pane).to_be_visible();expect(pane.locator('[data-kind=by]')).to_contain_text('Problem 84C')
  pane.locator('[data-kind=by]').get_by_role('button',name='Jump to Problem 84C ★').click()
  q.wait_for_url('**/read/ch-84*');q.wait_for_selector('.nr-connections-strip[data-node="prob:artinian"]');expect(q.locator('.nr-jump-trail')).to_contain_text('Problem 4H');expect(q.locator('.nr-jump-trail')).to_contain_text('Problem 84C')
  target('prob:artinian').get_by_role('button',name='Used by 1').click();pane.locator('[data-kind=by]').get_by_role('button',name='Jump to Problem 4H').click()
  q.wait_for_url('**/read/ch-04*');q.wait_for_selector('.nr-connections-strip[data-node="prob:akizuki"]');row=target('prob:akizuki');center(row);row.get_by_role('button',name='Used by 2').click();q.wait_for_timeout(150)
  # Keep backlink and external author commentary simultaneously visible, without composing an image.
  pane.locator('[data-kind=uses] summary').click();pane.locator('[data-kind=by]').scroll_into_view_if_needed()
  center(row);shot('v2-reader-connections-1440-paper.png')
  q.get_by_role('button',name='Pin trail to Napkin').click();q.wait_for_function("""async()=>{let {db}=await import('/edition/storage.js');return (await db.all('napkinBoards')).some(b=>b.items?.filter(i=>i.statementId==='prob:akizuki'||i.statementId==='prob:artinian').length>=3&&b.connectors?.filter(e=>String(e.label).startsWith('Trail ')).length>=2)}""")
  # Verify local mastery record through reload, independent of graph state.
  row.get_by_role('button',name='Mastery: Unseen').click()
  q.reload();q.wait_for_selector('.nr-connections-strip[data-node="prob:akizuki"]');expect(target('prob:akizuki').locator('.nr-mastery')).to_have_attribute('data-status','learning');assert q.evaluate("""async()=>{let {db}=await import('/edition/storage.js');return (await db.all('napkinBoards')).some(b=>b.connectors?.filter(e=>String(e.label).startsWith('Trail ')).length>=2)}""")
  # Previously rendered source benchmark: prototype proper boundary, no adjacent prose in ribbon.
  q.set_viewport_size({'width':1280,'height':800});goto('/read/ch-01-groups#subgroups')
  section=q.locator('#subgroups');prototype=section.locator('xpath=following-sibling::p[contains(@class,"nr-prototype")][1]');expect(prototype).not_to_contain_text('Earlier we saw that');expect(prototype.locator('xpath=following-sibling::p[1]')).to_contain_text('Earlier we saw that');section.evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-110)");shot('v2-reader-prototype-fix-1280-paper.png')
  goto('/read/ch-64','ink');raster=q.locator('figure.nr-raster:has(img[src$="Projection_color_torus.jpg"])');assert raster.count()==1
  assert raster.locator('img').evaluate('e=>getComputedStyle(e).filter')=='none';expect(raster.locator('figcaption')).to_contain_text('Image credit')
  assert raster.locator('figcaption').evaluate("e=>e.getBoundingClientRect().top>=e.previousElementSibling.getBoundingClientRect().bottom")
  center(raster);raster.locator('img').evaluate("async e=>{await e.decode();return e.naturalHeight}");raster.evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-95)");shot('v2-reader-raster-caption-1280-ink.png')
  q.set_viewport_size({'width':375,'height':812})
  for theme in ('paper','sepia','ink'):
   goto('/read/ch-04-rings-and-ideals#prob:akizuki',theme);row=target('prob:akizuki');row.get_by_role('button',name='Used by 2').click();q.wait_for_selector('.nr-inline-connections')
   accord=q.locator('.nr-inline-connections');assert all(accord.locator('[data-kind='+k+'] > summary').count()==1 for k in ['uses','by','sources']);assert accord.locator('[data-kind=by]').get_attribute('open') is not None
   assert q.evaluate('document.documentElement.scrollWidth')<=375
   if theme=='paper':
    row.evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-147)");shot('v2-reader-connections-375-paper.png');accord.locator('[data-kind=by] summary').click();accord.locator('[data-kind=sources] > summary').click();row.evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-147)");shot('v2-reader-connections-375-sources.png')
   maxw=q.evaluate("""async()=>{let mx=0;for(let y=0;y<document.documentElement.scrollHeight;y+=innerHeight-70){scrollTo(0,y);await new Promise(requestAnimationFrame);mx=Math.max(mx,document.documentElement.scrollWidth)}return mx}""")
   print('expanded connections',theme,'maxWidth',maxw,flush=True);assert maxw==375
  # A plain source-link click appends both source and destination IDs to the trail.
  q.set_viewport_size({'width':1280,'height':800});goto('/read/ch-01-groups');link=q.locator('.nr-prose [data-reference="thm:lagrange_grp"]').first
  link.scroll_into_view_if_needed();link.click();q.wait_for_url('**/read/ch-03*');q.wait_for_selector('.nr-jump-trail:not([hidden])');expect(q.locator('.nr-jump-trail')).to_contain_text('Theorem 3.4.1')
  # A private source attached to an initially connection-free theorem must create a new strip.
  q.goto(base+'/sources');q.wait_for_selector('.src-page');q.get_by_role('button',name='+ Add Personal External Resource').click()
  d=q.locator('dialog[open]');d.get_by_label('URL (http or https)').fill('https://example.com/my-local-resource');d.get_by_label('Title',exact=True).fill('Private algebra reference');d.get_by_label('Link to a Napkin chapter or statement').fill('1.4.9');d.locator('.src-match button').first.click();d.get_by_role('button',name='Save private bookmark').click();q.wait_for_selector('dialog[open]',state='hidden')
  goto('/read/ch-01-groups#ch-1-stmt-41');row=target('ch-1-stmt-41');assert row.count()==1;row.get_by_role('button',name=__import__('re').compile('Sources')).click();expect(q.locator('.nr-reader[data-panel=connections] .nr-drawer')).to_contain_text('Private algebra reference')
  q.reload();q.wait_for_selector('.nr-connections-strip[data-node="ch-1-stmt-41"]');assert target('ch-1-stmt-41').get_by_role('button',name=__import__('re').compile('Sources')).count()==1
  print('source, graph navigation, persisted mastery, balanced prototype, attributed raster and responsive connections: PASS',flush=True)
  assert not errs,errs;browser.close()
 server.shutdown()
if __name__=='__main__':run()
