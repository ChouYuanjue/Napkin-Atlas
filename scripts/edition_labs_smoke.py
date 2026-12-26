"""End-to-end module loading, interactive response and selected independent invariants."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from lab_registry import read_labs
import sys,os,json
base=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:18561').rstrip('/')
with sync_playwright() as pw:
 ex=next((x for x in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',*map(str,Path(os.getenv('LOCALAPPDATA','/none'),'ms-playwright').glob('chromium-*/chrome-win/chrome.exe')),'/usr/bin/chromium'] if Path(x).is_file()),None)
 b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}));results=[]
 for width in [1280,390]:
  ctx=b.new_context(viewport={'width':width,'height':800});p=ctx.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
  p.goto(base+'/labs');p.wait_for_selector('.lab-card');urls=p.locator('.lab-card a.lab-go').evaluate_all('(xs)=>xs.map(x=>x.href)');assert len(urls)==len(read_labs(Path(__file__).resolve().parents[1]/'site'))
  for u in urls:
   p.goto(u);p.wait_for_selector('.lab-interactive button,.lab-interactive select,.lab-interactive input',timeout=25000);p.wait_for_timeout(130)
   t=p.evaluate("""()=>{let q=document.querySelector('.lab-interactive'),t=q.innerText,button=q.querySelector('button:not([disabled])'),r=q.querySelector('input[type=range]'),s=q.querySelector('select');if(r){r.value=+r.value<+r.max?+r.value+(+r.step||1):+r.min;r.dispatchEvent(new Event('input',{bubbles:true}));r.dispatchEvent(new Event('change',{bubbles:true}))} else if(s&&s.options.length>1){s.selectedIndex=(s.selectedIndex+1)%s.options.length;s.dispatchEvent(new Event('change',{bubbles:true}))}else if(button)button.click();return{title:document.title,controls:q.querySelectorAll('button,select,input').length,width:document.documentElement.scrollWidth,svg:q.querySelectorAll('svg,canvas').length}}""")
   assert t['controls']>0 and t['width']<=width+2,(u,width,t);results.append((u.split('/')[-2:],width,t['controls']))
  assert not errs,errs
  numbers=p.evaluate("""async()=>{let a=await import('/edition/labs/complex-contour.js'),b=await import('/edition/labs/covering-helix.js'),c=await import('/edition/labs/spec-explorer.js'),d=await import('/edition/labs/commutative-chaser.js');let inLoop=a.integrate([[-1,-1],[1,-1],[1,1],[-1,1]],a.poles.inv),outLoop=a.integrate([[2,2],[3,2],[3,3],[2,3]],a.poles.inv);return [inLoop.total[1],inLoop.wind[0],outLoop.wind[0],b.unwrap(3.1,-3.1),c.residueAt('Z','19','rational').zero,c.residueAt('Z','5','rational').zero,d.composable(['f','A','B'],['g','B','C'])]}""")
  assert abs(numbers[0]-6.2831853)<.001 and numbers[1:3]==[1,0] and 0<numbers[3]<.1 and numbers[4:]==[None,True,True],numbers
  ctx.close()
 b.close();print(json.dumps({'lab_browser_loads_and_interactions':len(results),'independent_invariants':7,'widths':[1280,390]},ensure_ascii=True))
