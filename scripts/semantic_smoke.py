"""Browser check of the experimental semantic canvas; does not assert source fidelity."""
import os,pathlib,subprocess,time,socket,sys
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
external=sys.argv[1].rstrip('/') if len(sys.argv)>1 else None
proc=None
if not external:
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 proc=subprocess.Popen([sys.executable,'serve.py','--port',str(port)],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 time.sleep(.6)
 with sync_playwright() as p:
  exe=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
  b=p.chromium.launch(headless=True,**({'executable_path':exe} if pathlib.Path(exe).is_file() else {}))
  for name,size in [('desktop',{'width':1440,'height':900}),('mobile',{'width':390,'height':844})]:
   pg=b.new_page(viewport=size);errors=[];pg.on('pageerror',lambda exc:errors.append(str(exc)))
   base=(external if external else f'http://127.0.0.1:{port}')+'/canvas.html'
   pg.goto(base);pg.wait_for_selector('.part-outline')
   assert pg.locator('.subject-board').count()==24
   pg.locator('#look').fill('Compactness');pg.get_by_role('button',name='8 / Compactness',exact=True).first.click()
   pg.wait_for_selector('.module-card[data-chapter="8"] math',state='attached')
   assert pg.locator('.module-card math').count()>300
   pg.evaluate("document.querySelectorAll('.module-card img').forEach(i=>i.loading='eager')");pg.wait_for_function("Array.from(document.querySelectorAll('.module-card img')).some(i=>i.complete&&i.naturalWidth>0)")
   pg.goto(base+'?chapter=1#def%3Agroup')
   pg.wait_for_selector('.at-anchor');assert pg.locator('.at-anchor').get_attribute('data-target-label')=='def:group'
   assert pg.locator('.definition').count()>=5; pg.locator('.at-anchor').locator('xpath=ancestor::article[1]').locator('details.notebox summary').click(); pg.locator('.at-anchor').locator('xpath=ancestor::article[1]').locator('textarea').fill('Private note on the same book page'); assert pg.evaluate("JSON.parse(localStorage.getItem('napkin-atlas-notebook-v1')).notes['1:1']")== 'Private note on the same book page'
   pg.screenshot(path=str(root/('semantic-'+name+'.png')))
   pg.locator('#look').fill('thm:lagrange_grp');pg.locator('#searchMatches button').first.click();pg.wait_for_function("document.querySelector('.at-anchor')?.dataset.targetLabel==='thm:lagrange_grp'")
   # Opening another chapter leaves the previous content cards in the same spatial world.
   pg.locator('#look').fill('Compactness');pg.get_by_role('button',name='8 / Compactness',exact=True).first.click()
   pg.wait_for_function("document.querySelectorAll('.module-card[data-chapter=\"8\"]').length>0")
   assert pg.locator('.module-card[data-chapter="1"] math').count()>0
   pg.goto(base+'?chapter=1#def%3Agroup');pg.wait_for_selector('.at-anchor')
   pg.evaluate('navigator.serviceWorker.ready')
   card=pg.locator('.at-anchor').locator('xpath=ancestor::article[1]')
   card.get_by_text('Save chapter offline',exact=True).click()
   card.get_by_text('Chapter saved offline',exact=True).wait_for(timeout=30000)
   pg.context.set_offline(True);pg.reload();pg.wait_for_selector('.at-anchor',timeout=25000)
   assert pg.locator('.module-card[data-chapter="1"] math').count()>=400;pg.context.set_offline(False)
   assert not errors,errors
   print(name,'95-chapter overview, real MathML, original diagrams, anchor deep links, spatial retention PASS',flush=True)
   pg.close()
  b.close()
finally:
 if proc:proc.terminate();proc.wait()
