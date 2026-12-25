"""Real Chromium v3 HCI release gate for the Topic Map, Theorem Web and mobile Home Hub."""
from pathlib import Path
import argparse,functools,http.server,threading,os,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def copyfile(self,src,dest):
        try: super().copyfile(src,dest)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
def run(output):
    output.mkdir(exist_ok=True,parents=True)
    g=json.loads((ROOT/'site/edition/data/graph-deep.json').read_text(encoding='utf8'))
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();home=f'http://127.0.0.1:{server.server_port}/'
    errors=[];offsite=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        def page(theme='paper',w=1280,h=800):
            ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,accept_downloads=True)
            p=ctx.new_page();p.add_init_script("localStorage.setItem('napkin-edition-theme',"+json.dumps(theme)+")");p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:offsite.append(r.url) if r.url.startswith(('https:','http:')) and not r.url.startswith(home) else None);p.set_default_timeout(12000);return p
        def atlas_fit(p,w,h):
            p.set_viewport_size({'width':w,'height':h});p.get_by_role('button',name='Fit to view').click();p.wait_for_timeout(90)
            d=p.locator('.at-stage').evaluate("""stage=>{const B=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};let nodes=[...stage.querySelectorAll('.at-overview')].map(B),over=[...stage.querySelectorAll('.at-tools,.at-board-menu,.at-legend,.at-map,.at-zoom')].filter(e=>e.offsetWidth>0&&e.offsetHeight>0).map(B);return {nodes,over,stage:B(stage),trunc:[...stage.querySelectorAll('.at-overview strong')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.innerText)}}""")
            def overlap(a,b):return a['x']<b['x']+b['w']-.9 and a['x']+a['w']>b['x']+.9 and a['y']<b['y']+b['h']-.9 and a['y']+a['h']>b['y']+.9
            assert len(d['nodes'])==19 and not d['trunc'],(w,d['trunc'])
            for i,n in enumerate(d['nodes']):
                t=d['stage'];assert n['x']>=t['x']-.9 and n['y']>=t['y']-.9 and n['x']+n['w']<=t['x']+t['w']+.9 and n['y']+n['h']<=t['y']+t['h']+.9,(w,n,t)
                assert all(not overlap(n,a) for a in d['nodes'][:i]+d['over']),(w,n,d['over'])
            print('Fit',w,h,'all 19 cards visible, no overlap or truncation')
        p=page();p.goto(home);p.wait_for_selector('.at-overview');p.evaluate('document.fonts.ready');assert p.locator('.at-orientation').is_visible() and p.locator('.at-orientation').bounding_box()['height']==44
        assert p.locator('.at-tools button').count()==3
        assert p.locator('.at-legend').is_visible()
        for w,h in [(1440,900),(1280,800),(820,1180),(1280,800)]:atlas_fit(p,w,h)
        p.mouse.move(1272,29);p.screenshot(path=output/'v3-landing-first-visit-1280-paper.png')
        p.get_by_role('button',name='Sketch & Pin').click();p.get_by_role('button',name='Pen (D)').wait_for();p.get_by_role('button',name='Done').click();assert p.locator('.at-tools button').count()==3
        p.keyboard.press('D');p.get_by_role('button',name='Done').wait_for();p.get_by_role('button',name='Done').click()
        p.locator('.at-tools').get_by_role('button',name='Reading Path').click();assert p.locator('.at-path-control').is_visible();p.get_by_role('button',name='Close path finder').click()
        p.get_by_role('button',name='Drop Math Lab').click();p.get_by_role('searchbox',name='Search math labs').fill('dihedral');assert p.locator('.at-picker [data-lab-title]:visible').count()==1;p.get_by_role('button',name='Close lab picker').click()
        p.locator('.at-board-dropdown summary').click();assert p.locator('.at-board-pop').is_visible();assert 'Saved privately in this browser' in p.locator('.at-board-pop').inner_text()
        with p.expect_download() as d:p.get_by_role('button',name='Export backup').click()
        assert d.value.suggested_filename.endswith('.napkin.json')
        p.locator('.at-board-dropdown summary').click();p.get_by_role('button',name='Dismiss orientation strip').click();p.reload();p.wait_for_selector('.at-overview');assert p.locator('.at-orientation').is_hidden()
        p.evaluate("dispatchEvent(new Event('napkin:show-orientation'))");p.wait_for_selector('.at-orientation');assert p.locator('.at-orientation').bounding_box()['height']==44
        p.get_by_role('button',name='Dismiss orientation strip').click()
        p=page('ink');p.goto(home);p.wait_for_selector('.at-orientation');p.locator('.at-orient-actions').get_by_role('link',name='Ch. 1: Groups').click();p.wait_for_function("location.pathname.startsWith('/read/')");p.locator('header nav a[data-page=atlas]').click();p.wait_for_selector('.at-orientation');assert 'Continue Ch. 1: Groups' in p.locator('.at-orientation').inner_text()
        p.get_by_role('button',name='Sketch & Pin').click();p.get_by_role('button',name='Done').wait_for();p.mouse.move(1270,24);p.screenshot(path=output/'v3-landing-sketch-open-1280-ink.png');p.get_by_role('button',name='Dismiss resume strip').click();p.reload();p.wait_for_selector('.at-overview');assert p.locator('.at-orientation').is_hidden()
        p=page();p.goto(home+'?lens=web&seed=sec:example_spec_Zc60');p.wait_for_selector('.dw-card');p.evaluate('document.fonts.ready');p.wait_for_timeout(120)
        cols=p.locator('.dw-column-headings span').all_inner_texts()
        assert sorted(cols)==sorted(['PREREQUISITES · USES','FOCAL MODULE','USED BY · BACKLINKS','EXTERNAL SOURCES']),cols
        for a,b in [('prop:prime_quotient','sec:example_spec_Zc60'),('sec:example_spec_Zc60','ch-83-stmt-9')]:
            ed=p.locator('.dw-link[data-visual-from='+json.dumps(a)+'][data-visual-to='+json.dumps(b)+']');assert ed.count()==1,(a,b)
            path=ed.locator('path');assert path.get_attribute('marker-end')=='url(#dw-explicit)' and path.evaluate("e=>e.getPointAtLength(0).x<e.getPointAtLength(e.getTotalLength()).x")
        assert p.locator('.dw-link[data-visual-to="ref:vakil"] .dw-edge-pill').is_visible()
        assert p.locator('.dw-link[data-visual-to="ref:vakil"] text').text_content()=='cites [Va17]'
        p.get_by_role('button',name='Graph provenance legend').click();assert p.locator('.dw-provenance').is_visible();p.screenshot(path=output/'v3-web-unfolded-1280-paper.png')
        p=page();p.goto(home+'?lens=web&seed=prob:akizuki');p.wait_for_selector('.dw-card')
        reciprocal=p.locator('.dw-link[data-reciprocal=true]');assert reciprocal.count()==1 and reciprocal.locator('path').get_attribute('marker-start')=='url(#dw-explicit)'
        for theme in ['paper','sepia','ink']:
            p=page(theme,375,812);p.goto(home);p.wait_for_selector('.at-quick-grid')
            assert p.locator('.at-quick-grid a').count()==4 and p.evaluate('document.documentElement.scrollWidth<=375')
            if theme=='paper':p.screenshot(path=output/'v3-mobile-home-375-paper.png')
            for path in ['/sources','/labs','/?lens=web','/problems']:
                p.locator('.at-quick-grid a[href='+json.dumps(path)+']').click();p.wait_for_function("location.pathname+location.search===" + json.dumps(path));p.wait_for_timeout(100);assert p.evaluate('document.documentElement.scrollWidth<=375'),(theme,path);p.goto(home);p.wait_for_selector('.at-quick-grid')
        assert not errors,errors
        assert not offsite,offsite
        print('PASS orientation, recall/resume, 3-action sketch and path, lab search, board export, real directional arrows and reciprocal, columns and visible source labels, mobile one-click navigation across all 3 themes; zero page errors/offsite requests')
        browser.close()
    server.shutdown()
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'screens'/'discoverability');run(a.parse_args().output)
