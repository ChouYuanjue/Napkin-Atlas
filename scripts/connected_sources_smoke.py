"""Verify the author's external source lens and local-only user bookmarks on real Chromium."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urljoin
import argparse,json,http.server,threading,functools,os
a=argparse.ArgumentParser();a.add_argument('base',nargs='?');a.add_argument('--screens');args=a.parse_args()
root=Path(__file__).resolve().parents[1]/'site';srv=None
if args.base:base=args.base.rstrip('/')
else:
 class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*aa):pass
 srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
proof=Path(args.screens) if args.screens else None
if proof:proof.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
 ex=next((p for p in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(p).is_file()),None)
 b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}));results=[]
 for width,height in [(1280,800),(390,844),(375,812),(820,1000)]:
  c=b.new_context(viewport={'width':width,'height':height});p=c.new_page();errs=[];offsite=[]
  p.on('pageerror',lambda e:errs.append(str(e)));p.on('request',lambda r:offsite.append(r.url) if r.url.startswith('http') and not r.url.startswith(base) else None)
  p.goto(base+'/sources');p.locator('.src-card').first.wait_for(timeout=120000)
  assert p.get_by_role('button',name='Author Cited (32)').is_visible()
  p.get_by_role('button',name='Course Notes',exact=True).click();assert p.locator('.src-card').count()==4
  assert all('Notes edited by Evan Chen' in x for x in p.locator('.src-card').all_inner_texts())
  p.get_by_role('button',name='Author Cited (32)').click();assert p.locator('.src-card').count()==32
  assert not __import__('re').search(r'\[ref:|Ch\. (?:10[0-3]|30[0-4])\b',p.locator('.src-list').inner_text())
  if proof and width==1280:
   first=p.locator('.src-card').first;first.evaluate("n=>scrollTo(0,n.getBoundingClientRect().top+scrollY-100)")
   first.locator('.src-ref-pills').evaluate("n=>n.scrollTop=n.scrollHeight")
   p.screenshot(path=str(proof/'v2-fix-sources-1280-paper.png'))
  p.get_by_role('button',name='+ Add Personal External Resource').click();dialog=p.locator('#edition-dialog');dialog.get_by_label('URL (http or https)').fill('https://example.org/napkin-resource');dialog.get_by_label('Title',exact=True).fill('Personal reading fixture');dialog.get_by_label('Private note').fill('A private note for the workspace test only.');dialog.get_by_label('Link to a Napkin chapter or statement').fill('1.4.9')
  choices=dialog.locator('.src-match button');choices.first.wait_for();choices.first.click();dialog.get_by_role('button',name='Save private bookmark').click();p.wait_for_function("!document.querySelector('#edition-dialog').open")
  p.get_by_role('button',name='My Bookmarks',exact=True).click();p.locator('.src-card').first.wait_for();assert p.locator('.src-card').count()==1;assert p.locator('.src-card').inner_text().find('Personal reading fixture')>=0
  if proof and width==1280:p.screenshot(path=str(proof/'v2-sources-private-bookmark.png'))
  record_test=p.evaluate("""async()=>{const {db,exportData,importData}=await import('/edition/storage.js');let item=(await db.all('externalBookmarks'))[0];if(!item)return false;const saved=await exportData();await db.del('externalBookmarks',item.id);await importData(saved,false);return item.linkedNodeIds.includes('ch-1-stmt-41')&&(await db.get('externalBookmarks',item.id)).title==='Personal reading fixture'}""")
  assert record_test
  if width==1280:
   p.goto(base+'/read/ch-01-groups#ch-1-stmt-41');strip=p.locator('.nr-connections-strip[data-node="ch-1-stmt-41"]');strip.wait_for(timeout=90000)
   strip.get_by_role('button',name=__import__('re').compile('Sources',__import__('re').I)).first.click()
   p.get_by_text('Personal reading fixture',exact=True).first.wait_for(timeout=30000)
   if proof:p.screenshot(path=str(proof/'v2-reader-private-bookmark.png'))
   p.goto(base+'/sources')
  p.reload();p.locator('.src-card').first.wait_for();p.get_by_role('button',name='My Bookmarks',exact=True).click();assert p.locator('.src-card').count()==1
  p.get_by_role('button',name='All',exact=True).click()
  for theme in ['paper','sepia','ink']:
   p.evaluate("(x)=>{document.documentElement.dataset.theme=x;localStorage.setItem('napkin-edition-theme',x)}",theme);p.wait_for_timeout(100)
   assert p.evaluate('document.documentElement.scrollWidth')<=width,(width,theme,p.evaluate('document.documentElement.scrollWidth'))
   if proof and width==1280 and theme=='paper':p.screenshot(path=str(proof/'v2-sources-1280-paper.png'))
  if proof and width==1280:
   p.get_by_role('button',name='Community Companions',exact=True).click();p.screenshot(path=str(proof/'v2-sources-community.png'))
   p.get_by_role('button',name='Image Credits',exact=True).click();p.get_by_role('searchbox',name='Search sources').fill('snsd');p.screenshot(path=str(proof/'v2-sources-dead-in-source.png'))
  assert not offsite,offsite
  assert not errs,errs
  results.append(dict(width=width,noCrossOriginRequests=True,noPageErrors=True,authorRecords=32,courseNotes=4,localBookmarkRoundtrip=True));c.close()
 b.close()
if srv:srv.shutdown()
print(json.dumps(results,ensure_ascii=False))
if proof:(proof/'sources-proof-checks.json').write_text(json.dumps(results,indent=2),encoding='utf8')
