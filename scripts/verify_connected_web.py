"""Connected Theorem Web actual-browser verification and visual approval pack."""
from pathlib import Path
import argparse, json, threading, functools, http.server, os, time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'site/edition/data'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def copyfile(self,source,outputfile):
        try: super().copyfile(source,outputfile)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass
def run(out):
    out.mkdir(exist_ok=True,parents=True)
    g=json.loads((DATA/'graph-deep.json').read_text(encoding='utf-8'))
    si=json.loads((DATA/'sources.json').read_text(encoding='utf-8'))
    stm={**g.get('contexts',{}),**g['statements']}; sources={x['id']:x for a in ['authorReferences','communityCompanions','inlineExternalUrls','imageAttributions'] for x in si[a]}
    real=[e for e in g['edges'] if e['from'] in stm and e['to'] in stm and e['provenance']=='explicit_source']
    vocab=[e for e in g['edges'] if e['provenance']=='vocab_auto']
    se=[e for e in g['edges'] if e['to'] in sources and sources[e['to']].get('provenance')=='explicit_source']
    nout={};nin={};ne={}
    for a in real:nout.setdefault(a['from'],[]).append(a);nin.setdefault(a['to'],[]).append(a)
    for a in se:ne.setdefault(a['from'],[]).append(a)
    both=[n for n in stm if n in nout and n in nin and n in ne and any('<math' in stm[k].get('mathmlSnippetHtml','') for k in [n,nout[n][0]['to'],nin[n][0]['from']])]
    if not both:raise AssertionError('No real statement has uses, backlinks, and author-cited sources: cannot construct requested screenshot.')
    strong='sec:example_spec_Zc60';assert strong in both
    primary='prob:akizuki';assert primary in stm and 'prob:artinian' in stm
    # Prefer demonstrably real statements with direct math source, no fabricated edges.
    print('source-backed visual seed:',strong,stm[strong].get('title'),len(nout[strong]),len(nin[strong]),len(ne[strong]))
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();home=f'http://127.0.0.1:{server.server_port}/'
    errors=[]
    def check_overlap(p):
        coords=p.locator('.dw-cards .dw-card').evaluate_all('els=>els.map(e=>({x:parseFloat(e.style.left),y:parseFloat(e.style.top),w:parseFloat(e.style.width),h:parseFloat(e.style.height)}))')
        for i,a in enumerate(coords):
            for b in coords[:i]:
                if a['x']<b['x']+b['w']+23 and a['x']+a['w']+23>b['x'] and a['y']<b['y']+b['h']+23 and a['y']+a['h']+23>b['y']:raise AssertionError(('collision',a,b))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        def page(theme='paper',w=1280,h=800):
            p=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1);p.add_init_script(f"localStorage.setItem('napkin-edition-theme',{json.dumps(theme)})");p.on('pageerror',lambda e:errors.append(str(e)));return p
        p=page();p.goto(home);p.wait_for_selector('.at-overview')
        found=False
        for key in ['alg-geo-2-3','cat-th','abs-alg','topology','alg-nt-2']:
            p.locator('button[data-node="'+key+'"]').click()
            p.wait_for_selector('.at-web-inspector details')
            summaries=p.locator('.at-web-inspector summary').all_inner_texts()
            if len(summaries)==2 and all('(0)' not in s for s in summaries):
                # Ensure both sections really appear in the screenshot (collapse prior chapter list only if designer allows — here use natural inspector scroll).
                p.locator('.at-web-inspector summary').first.scroll_into_view_if_needed();p.locator('.at-inspector').evaluate("e=>{const a=e.querySelector('.at-web-inspector summary').getBoundingClientRect(),b=e.getBoundingClientRect();e.scrollTop+=a.top-b.top-16}");p.wait_for_timeout(100);p.screenshot(path=out/'v2-canvas-atlas-inspector-1280-paper.png');found=True;break
        assert found,'No island displays both provenanced sections'
        p=page();p.goto(home+'?lens=web&seed='+strong);p.wait_for_selector('.dw-cards .dw-card');p.wait_for_timeout(180);check_overlap(p)
        print('paper card counts, math, explicit, external:',p.locator('.dw-card').count(),p.locator('.dw-card math').count(),p.locator('.dw-link.explicit').count(),p.locator('.dw-link.external').count())
        assert p.locator('.dw-card math').count()>0 and p.locator('.dw-link.explicit').count()>0 and p.locator('.dw-link.external').count()>0
        p.screenshot(path=out/'v2-web-unfolded-1280-paper.png')
        # Personal pins actually receive the graph MathML.
        p.locator('.dw-card[data-id="'+strong+'"]').get_by_role('button',name='Pin to My Napkin').click()
        p.wait_for_timeout(150);p.get_by_role('link',name='Topic dependency map (19 domains)').click();p.wait_for_selector('.at-book_pin')
        p.wait_for_timeout(200);assert p.locator('.at-book_pin math').count()>0 or '<math' not in stm[strong].get('mathmlSnippetHtml','')
        p.get_by_role('link',name='Unfold theorem, definition & source links',exact=True).click();p.wait_for_selector('.dw-card');assert p.locator('.dw-card[data-id="'+strong+'"]').count()
        k=p.locator('.dw-card[data-id="'+strong+'"] .dw-h-right');count=p.locator('.dw-card').count()
        if k.count(): k.click();p.wait_for_timeout(100);k.click();p.wait_for_timeout(100);check_overlap(p)
        perf=p.evaluate("""async()=>{const f=document.querySelector('.dw-field'),dt=[];let prev=performance.now();for(let i=0;i<75;i++){await new Promise(resolve=>requestAnimationFrame(resolve));let now=performance.now();if(i>2)dt.push(now-prev);prev=now;f.dispatchEvent(new WheelEvent('wheel',{bubbles:true,cancelable:true,deltaX:(i<37?1:-1)*3,deltaY:0}))};return {median:dt.sort((a,b)=>a-b)[dt.length>>1],p95:dt[Math.floor(dt.length*.95)]}}""");assert perf['p95']<20,perf;print('75-frame performance:',perf)
        p=page('ink');p.goto(home+'?lens=web&seed='+primary);p.wait_for_selector('.dw-card');assert p.locator('[data-id="prob:artinian"]').count();p.locator('[data-layer=concept]').check();p.wait_for_timeout(150)
        c=p.locator('.dw-card[data-id="'+primary+'"] .dw-mastery');c.click();c.click();p.wait_for_timeout(70)
        if p.locator('.dw-link.concept').count()==0:
            # An actual visible card must have a graph-vocab edge. Enable it using its handle, not a manufactured relation.
            visible=p.locator('.dw-card').evaluate_all('els=>els.map(e=>e.dataset.id)')
            for n in visible:
                edge=next((e for e in vocab if e['from']==n or e['to']==n),None)
                if not edge:continue
                direction='left' if edge['from']==n else 'right';btn=p.locator('.dw-card[data-id="'+n+'"] .dw-h-'+direction)
                if btn.count():
                    if btn.get_attribute('aria-expanded')=='true':btn.click()
                    btn.click();p.wait_for_timeout(120)
                if p.locator('.dw-link.concept').count():break
        assert p.locator('.dw-link.concept').count()>0 and p.locator('.dw-card.dw-status-understood').count()>0
        check_overlap(p);p.get_by_role('button',name='Fit web').click();p.screenshot(path=out/'v2-web-unfolded-1280-ink.png')
        p=page('sepia');p.goto(home+'?lens=web&new=1');p.wait_for_selector('.dw-launch h1');assert p.locator('.dw-trails button').count()==4;p.screenshot(path=out/'v2-web-starter-empty-1280-sepia.png'); assert p.locator('.dw-trail-badge').filter(has_text='Explicit Refs').count()==3; p.locator('.dw-trails button').filter(has_text='Preface Waypoints').click(); p.wait_for_selector('.dw-trail-notice');assert p.locator('[data-layer=concept]').is_checked();p.wait_for_selector('.dw-waypoint');check_overlap(p)
        for theme in ['paper','sepia','ink']:
            p=page(theme,375,844);p.goto(home+'?lens=web&seed='+primary);p.wait_for_selector('.dw-tree .dw-card');assert p.locator('.dw-tree').is_visible();assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            first=p.locator('.dw-tree .dw-card').first;first.scroll_into_view_if_needed();p.wait_for_timeout(80)
            if theme=='ink':p.screenshot(path=out/'v2-web-mobile-375-ink.png')
            p.get_by_role('button',name='Switch to Touch Canvas').click();p.wait_for_selector('.dw-cards .dw-card');assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        assert not errors,errors;print('PASS: real graph, native MathML in cards and pins, 4 starter trails, real author-cited external cards, provenance filters, mastery, recursive handles, no collisions, 375px tree/touch and zero page errors.')
        browser.close()
    server.shutdown()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'screens'/'connected');run(p.parse_args().output)
