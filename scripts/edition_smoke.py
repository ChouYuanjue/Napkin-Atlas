"""Real published or loopback navigation, responsive, storage and laboratory checks."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urljoin
import argparse,json
a=argparse.ArgumentParser();a.add_argument('base',nargs='?',default='http://127.0.0.1:18561/');a.add_argument('--screens');a.add_argument('--quick',action='store_true');arg=a.parse_args();base=arg.base.rstrip('/')+'/'
checks=[]; problems=[]
with sync_playwright() as pw:
 import os
 fallback=[pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',*map(str,Path(os.getenv('LOCALAPPDATA','/nonexistent'),'ms-playwright').glob('chromium-*/chrome-win/chrome.exe')),'/usr/bin/chromium']
 exe=next((x for x in fallback if Path(x).is_file()),None); b=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}))
 for width,height in ([(1280,800),(390,844)] if arg.quick else [(1440,900),(1280,800),(820,1180),(390,844),(375,812)]):
  ctx=b.new_context(viewport={'width':width,'height':height},device_scale_factor=1,accept_downloads=True);p=ctx.new_page()
  errs=[]
  p.on('pageerror',lambda x:errs.append(str(x)))
  p.add_init_script("if(!localStorage.getItem('napkin-atlas-notebook-v1'))localStorage.setItem('napkin-atlas-notebook-v1',JSON.stringify({v:1,marks:[],notes:{'1:1':'Legacy regression fixture'},progress:{}}))")
  for theme in (['paper'] if arg.quick else ['paper','sepia','ink']):
   p.goto(base);p.evaluate("(v)=>{localStorage.setItem('napkin-edition-theme',v);document.documentElement.dataset.theme=v}",theme)
   for route,view in [('', 'canvas'),('read/ch-01-groups#def:group','reader'),('labs','labs'),('problems','problems'),('glossary','glossary')]:
    if theme!='paper' and view not in ('canvas','reader'):continue
    p.goto(urljoin(base,route));p.wait_for_function("document.querySelector('#edition-view')?.children?.length>0",timeout=30000)
    p.wait_for_timeout(300)
    result=p.evaluate("""()=>({width:document.documentElement.scrollWidth,viewport:innerWidth,main:document.querySelector('#edition-root').innerText.slice(0,200),error:!!document.querySelector('.error-panel'),math:document.querySelectorAll('#edition-root math').length,theme:document.documentElement.dataset.theme})""")
    checks.append([width,theme,view,result]); 
    if result['width']>width+2 or result['error'] or not result['main'].strip() or (view=='reader' and not result['math']):problems.append([width,theme,view,result])
    if arg.screens and view in ('canvas','reader'):
     d=Path(arg.screens);d.mkdir(parents=True,exist_ok=True);p.screenshot(path=str(d/f'{view}-{width}-{theme}.png'),animations='disabled')
  p.goto(base);p.locator('#search-open').click();p.wait_for_selector('input[aria-label="Search the book"]');p.get_by_role('searchbox').fill('Cayley');p.wait_for_selector('.palette-list a');checks.append([width,'Search Cayley',p.locator('.palette-list a').count()]);p.keyboard.press('Escape');p.goto(base+'read/ch-01-groups#def:group');p.wait_for_selector('#edition-root math',timeout=30000);assert 'Legacy regression fixture' in p.evaluate("localStorage.getItem('napkin-atlas-notebook-v1')")
  if errs:problems.append([width,'runtime errors',errs])
  ctx.close()
 b.close()
print(json.dumps({'checks':len(checks),'issues':problems},ensure_ascii=True))
if arg.screens:(Path(arg.screens)/'results.json').write_text(json.dumps({'checks':checks,'issues':problems},ensure_ascii=False,indent=2),encoding='utf8')
raise SystemExit(bool(problems))
