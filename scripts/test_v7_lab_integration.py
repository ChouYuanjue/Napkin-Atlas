from pathlib import Path
import json, os, re, sys
from playwright.sync_api import sync_playwright,expect
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:18677'
OUT=Path(sys.argv[2] if len(sys.argv)>2 else r'E:\.project\NapkinSourceBrief\v7-candidate-integration')
OUT.mkdir(parents=True,exist_ok=True)
def go(p,url):
    p.goto(BASE+url,wait_until='domcontentloaded');p.wait_for_function('window.napkinReady===true',timeout=30000)
def snap(p,name):
    p.screenshot(path=OUT/(name+'.png'),animations='disabled')
def width(p,w):return p.evaluate('document.documentElement.scrollWidth')<=w
def theme(p,t):p.evaluate("t=>{localStorage.setItem('napkin-edition-theme',t);document.documentElement.dataset.theme=t}",t)
def controls(p):return p.locator('.lab-interactive').first
def assert_ready(p): p.wait_for_selector('.lab-interactive button, .lab-interactive input,.lab-interactive select',timeout=15000)
def readout(p):return p.locator('.lab-interactive').first.inner_text()[:400]
def activity(p):
    h=controls(p);before=h.inner_text()
    for r in h.locator('input[type=range]').all():
        if r.is_visible():
            r.evaluate("(r)=>{let v=+r.value; r.value=v<+r.max?Math.min(+r.max,v+(+r.step||1)*2):+r.min;r.dispatchEvent(new Event('input',{bubbles:true}));r.dispatchEvent(new Event('change',{bubbles:true}));}");return before,h.inner_text()
    for r in h.locator('select').all():
        if r.is_visible() and r.locator('option').count()>1:
            r.select_option(index=1 if r.evaluate('e=>e.selectedIndex')!=1 else 0);return before,h.inner_text()
    for b in h.locator('button:not([disabled])').all():
        if b.is_visible():
            b.click();return before,h.inner_text()
    return before,h.inner_text()
with sync_playwright() as pw:
    ex=os.getenv('CHROMIUM_PATH') or pw.chromium.executable_path
    if not Path(ex).exists():ex=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    b=pw.chromium.launch(headless=True,executable_path=ex)
    receipts=[]
    for w,h,t in [(1280,900,'paper'),(375,812,'ink'),(375,812,'sepia')]:
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1)
        p=c.new_page();errors=[];outside=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:outside.append(r.url) if r.url.startswith('http') and not r.url.startswith(BASE) else None)
        go(p,'/labs/');theme(p,t);p.wait_for_selector('.lab-card');assert p.locator('.lab-card').count()==103
        assert width(p,w);snap(p,f'gallery-{w}-{t}')
        f=p.get_by_role('searchbox',name='Filter labs by chapter, topic or theorem');f.fill('Jordan');assert p.locator('.lab-card').count()>=1;assert p.get_by_text('Jordan Normal Form',exact=False).count();snap(p,f'gallery-search-{w}-{t}');f.fill('zz no match');assert p.get_by_text('No experiments match these filters.').is_visible();p.get_by_role('button',name='Clear filters').click()
        go(p,'/labs/primitive-root-iso/');theme(p,t);assert_ready(p);before,after=activity(p);assert before!=after,(w,before,after);assert width(p,w);snap(p,f'lab-{w}-{t}')
        p.reload();p.wait_for_function('window.napkinReady===true');assert_ready(p);assert p.get_by_role('button',name='Reset',exact=True).is_visible();p.get_by_role('button',name='Reset',exact=True).click();assert_ready(p)
        go(p,'/read/ch-01-groups');theme(p,t);p.wait_for_selector('#lab-primitive-root-iso');card=p.locator('#lab-primitive-root-iso');order=card.evaluate("""e=>{let a=e.previousElementSibling;while(a&&a.tagName!=='H2')a=a.previousElementSibling;return [a?.id,e.nextElementSibling?.id]}""");assert order[0]=='isomorphisms',order
        p.get_by_role('button',name='Go to the inline laboratories').click();p.wait_for_selector('.nr-outline-labs');assert p.locator('.nr-outline-labs button').count()==2;p.locator('.nr-outline-labs button').filter(has_text='Primitive Roots').click();p.wait_for_timeout(350);card.scroll_into_view_if_needed();snap(p,f'reader-collapsed-{w}-{t}');card.get_by_role('button',name='Play Lab Here').click();p.wait_for_selector('#lab-primitive-root-iso .lab-interactive input');assert width(p,w);snap(p,f'reader-inline-{w}-{t}');card.get_by_role('button',name='Collapse Lab').click();assert not card.locator('.lab-interactive').count()
        receipts.append({'viewport':[w,h],'theme':t,'gallery':103,'anchor':order,'errors':errors,'outside':outside,'width':p.evaluate('document.documentElement.scrollWidth')})
        assert not errors and not outside,(errors,outside)
        c.close()
    b.close()
(OUT/'integration-first.json').write_text(json.dumps(receipts,indent=2),encoding='utf8')
print(json.dumps(receipts))
