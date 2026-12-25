"""End-to-end regression check with Playwright. Defaults to an ephemeral local server."""
import os,sys,subprocess,socket,time,tempfile,pathlib,json,re
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
base=sys.argv[1].rstrip('/') if len(sys.argv)>1 else ''
proc=None
if not base:
    s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
    proc=subprocess.Popen([sys.executable,str(root/'serve.py'),'--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base='http://127.0.0.1:'+str(port);time.sleep(.7)
def main():
  with sync_playwright() as p:
    paths=[getattr(p.chromium,'executable_path',None),r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome']
    candidate=next((x for x in paths if x and os.path.isfile(x)),None)
    browser=p.chromium.launch(headless=True,**({'executable_path':candidate} if candidate else {}))
    for size,mobile in [({'width':1365,'height':900},False),({'width':390,'height':844},True)]:
        ctx=browser.new_context(viewport=size,has_touch=mobile,device_scale_factor=1,accept_downloads=True)
        pg=ctx.new_page();pg.set_default_timeout(20000);errs=[];pg.on('pageerror',lambda exc: errs.append(str(exc)))
        pg.goto(base+'/reader.html');pg.locator('#nodes button').first.wait_for()
        assert pg.locator('.node').count()==24
        assert pg.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
        pg.locator('#fit').click();pg.locator('#homePos').click();pg.locator('.detailBtn').click();assert pg.locator('.chapterNode').count()==4;pg.locator('.backNode').click()
        pg.locator('#listTab').click();pg.locator('#filter').fill('compactness');assert pg.locator('#indexItems .item').count()>0
        pg.locator('#search').click();pg.locator('#q').fill('Orders of groups');pg.locator('#results button').first.click()
        pg.wait_for_function('document.querySelectorAll("#textLayer span").length>10 && document.getElementById("status").textContent===""',timeout=60000)
        assert 'c=1&p=8' in pg.url,pg.url
        pg.locator('#toggleNotes').click();pg.locator('#note').fill('The stabilizer acts here.');pg.locator('#mark').click()
        pg.locator('#next').click();pg.wait_for_function('document.querySelector("#pageInput").value==="9"');pg.locator('#prev').click()
        pg.wait_for_function('document.getElementById("pageInput").value==="8"'); assert pg.locator('#note').input_value()=='The stabilizer acts here.'
        pg.reload();pg.wait_for_function('document.querySelectorAll("#textLayer span").length>10',timeout=40000)
        assert pg.locator('#mark').get_attribute('aria-pressed')=='true'
        pg.locator('#deskTab').click();pg.get_by_text('The stabilizer acts here.',exact=True).wait_for()
        with pg.expect_download() as dl:pg.locator('#export').click()
        data=json.loads(dl.value.path().read_text());assert data['notes']['1:8']=='The stabilizer acts here.'
        pg.locator('#import').set_input_files({'name':'notebook.json','mimeType':'application/json','buffer':json.dumps({'v':1,'marks':[2],'notes':{'2:1':'Imported note'},'progress':{}}).encode()})
        pg.get_by_text('Imported note',exact=True).wait_for()
        pg.goto(base+'/reader.html#c=1&p=1');pg.wait_for_function('document.querySelectorAll("#textLayer span").length>10',timeout=40000)
        pg.evaluate('navigator.serviceWorker.ready');pg.locator('#cache').click()
        pg.wait_for_function('document.querySelector("#cache").textContent==="Remove offline"',timeout=30000)
        ctx.set_offline(True);pg.reload();pg.wait_for_function('document.querySelectorAll("#textLayer span").length>10',timeout=35000)
        assert not pg.locator('#reader').is_hidden();ctx.set_offline(False)
        pg.goto(base+'/studies.html#symmetry');pg.get_by_text('Rotate 120°').click();assert 'C, A, B' in pg.locator('#out').inner_text()
        pg.goto(base+'/studies.html#distance');pg.get_by_text('Manhattan').click();assert '5.00' in pg.locator('#out').inner_text()
        pg.goto(base+'/studies.html#linear');assert 'det A =' in pg.locator('#out').inner_text()
        pg.goto(base+'/compactness.html');assert pg.locator('math').count()==19;pg.locator('#count').fill('22');assert pg.locator('#ear circle').count()==22
        assert not errs,errs
        print(('mobile' if mobile else 'desktop')+': canvas, index, search, typeset/text layers, notes, bookmark, resume, import/export, offline reload, 3 experiments PASS',flush=True)
        if not mobile and '--screenshots' in sys.argv:
            out=root/'.test-tmp';out.mkdir(exist_ok=True);pg.goto(base+'/reader.html#map');pg.screenshot(path=str(out/'atlas.png'))
        ctx.close()
    browser.close()
try:main()
finally:
    if proc:proc.terminate();proc.wait()
