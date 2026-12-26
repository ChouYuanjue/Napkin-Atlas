"""Exercise the 12 V7 linear/representation labs on their actual ES modules in Chromium."""
import argparse, functools, http.server, json, os, pathlib, threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
SLUGS='cayley-hamilton-wedge gram-schmidt-orthogonalizer boolean-fourier-arrow adjoint-spectral-normal burnside-conjugacy-lab sylow-simple-sieve smith-normal-abelian s3-subrep-splitter maschke-wedderburn-lab character-table-decomposer frobenius-group-det qubit-pauli-entanglement'.split()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
def run():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path);out=ap.parse_args().output
    if out:out.mkdir(parents=True,exist_ok=True)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'));page=browser.new_page(viewport={'width':375,'height':812})
        errors=[];external=[];res=[];page.on('pageerror',lambda e:errors.append(str(e)))
        base='http://127.0.0.1:'+str(srv.server_port)
        page.on('request',lambda r:external.append(r.url) if not r.url.startswith(base+'/') else None)
        page.route('**/__rep_fixture__',lambda r:r.fulfill(content_type='text/html',body='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/edition/tokens.css"><link rel="stylesheet" href="/edition/edition.css"><main id="lab" style="width:100%;min-width:0"></main>'))
        page.goto(base+'/__rep_fixture__')
        for slug in SLUGS:
            page.evaluate("""async id=>{window.m=await import('/edition/labs/'+id+'.js');window.states=[];window.app=m.mount(lab,{mode:'page',onStateChange:s=>states.push(s)})}""",slug)
            count=[0]
            def verify():
                count[0]+=1
                s=page.locator('.rl-output').inner_text()
                assert s and 'NaN' not in s and 'undefined' not in s,(slug,s)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(slug,'overflow',page.evaluate("document.documentElement.scrollWidth"))
                assert page.evaluate("Array.from(lab.querySelectorAll('button,select,input')).filter(e=>e.getClientRects().length).every(e=>e.getBoundingClientRect().height>=43.9)"),(slug,'tap targets')
                assert not errors,errors
            verify()
            for theme in ('sepia','ink','paper'):
                page.evaluate('theme=>document.documentElement.dataset.theme=theme',theme);verify()
            native=page.locator('#lab select:visible')
            if native.count():
                first=native.first; options=first.locator('option').evaluate_all('(es)=>es.filter(e=>!e.disabled).map(e=>e.value)')
                for v in options:
                    first.select_option(v); verify()
                first.select_option(options[0])
            if slug=='boolean-fourier-arrow':
                page.get_by_role('button',name='Dictator 1',exact=True).click();assert '0/216' in page.locator('.rl-output').inner_text();page.get_by_role('button',name='Majority',exact=True).click();assert '12/216' in page.locator('.rl-output').inner_text();page.get_by_role('button',name='Change output for −−−').click()
            elif slug=='adjoint-spectral-normal':
                page.get_by_role('button',name='Complex rank example').click();assert 'Non-normal' in page.locator('.rl-output').inner_text()
            elif slug=='burnside-conjugacy-lab':
                page.get_by_label('Action',exact=True).select_option('D₁₄ · bead rotations and reflections');page.get_by_label('Colors',exact=True).focus();page.keyboard.press('ArrowRight');assert '198 orbits' in page.locator('.rl-output').inner_text()
            elif slug=='sylow-simple-sieve':page.get_by_role('button',name='Order 56').click();assert 'only be one' in page.locator('.rl-output').inner_text()
            elif slug=='smith-normal-abelian':
                for i in range(30):
                    if 'Smith form reached' in page.locator('.rl-output').inner_text():break
                    page.get_by_role('button',name='Auto-step',exact=True).click()
                assert 'ℤ/2 ⊕ ℤ/6' in page.locator('.rl-output').inner_text()
            elif slug=='maschke-wedderburn-lab':page.get_by_role('button',name='Average',exact=True).click();assert 'invariant plane' in page.locator('.rl-output').inner_text()
            elif slug=='character-table-decomposer':
                page.get_by_label('Group',exact=True).select_option('S₃');page.get_by_label('First irrep').select_option('2');page.get_by_label('Second irrep').select_option('2');assert '1 ⊕ sgn ⊕ std' in page.locator('.rl-output').inner_text();page.get_by_role('button',name='Toggle custom class function').click();page.get_by_label('Value on e',exact=True).fill('3');page.get_by_label('Value on e',exact=True).press('Tab')
            elif slug=='qubit-pauli-entanglement':
                page.get_by_label('Preparation',exact=True).select_option('Two qubits');page.get_by_role('button',name='Measure 100',exact=True).click();assert 'always differ' in page.locator('.rl-output').inner_text()
            rs=page.locator('input[type=range]:visible')
            if rs.count():rs.first.focus();rs.first.press('ArrowRight');verify()
            drag=page.locator('svg [data-drag]:visible')
            if drag.count():
                p=drag.first.bounding_box()
                x=p['x']+p['width']/2;y=p['y']+p['height']/2
                page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+10,y-8,steps=4);page.mouse.up();verify()
            verify();assert page.evaluate('states.length')>0,slug
            saved=page.evaluate('app.snapshot()');page.evaluate("""s=>{app.dispose();if(lab.children.length)throw Error('dispose');window.app=m.mount(lab,{mode:'board',initialState:s})}""",saved)
            assert page.evaluate('app.snapshot()')==saved,slug;verify()
            if out:page.locator('#lab').screenshot(path=str(out/(slug+'-mobile.png')))
            page.set_viewport_size({'width':1100,'height':840});verify()
            if out:page.locator('#lab').screenshot(path=str(out/(slug+'-desktop.png')))
            page.set_viewport_size({'width':375,'height':812});res.append({'slug':slug,'states_checked':count[0],'snapshot':saved,'readout':page.locator('.rl-output').inner_text()})
            page.evaluate('app.dispose()')
        assert not errors and not external,(errors,external);browser.close()
    srv.shutdown()
    if out:(out/'states.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS:',len(res),'labs,',sum(x['states_checked'] for x in res),'Chromium interaction states, 375px and desktop; no offsite requests/error.')
if __name__=='__main__':run()
