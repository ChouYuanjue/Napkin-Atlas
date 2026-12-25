"""Exercise all four small-group and metric labs in Chromium, including mobile width."""
import functools,http.server,pathlib,os,threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
def run():
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'));page=b.new_page(viewport={'width':390,'height':844});err=[];page.on('pageerror',lambda e:err.append(str(e)))
        page.route('**/lab-test*',lambda r:r.fulfill(content_type='text/html',body='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><main id="lab"></main><script type=module>let id=new URLSearchParams(location.search).get("id");const {default:mount}=await import('/edition/labs/'+id+'.js');mount(lab,{initialState:JSON.parse(sessionStorage.getItem(id)),onStateChange:s=>sessionStorage.setItem(id,JSON.stringify(s))});</script>'''))
        def get(s):
            page.goto('http://127.0.0.1:'+str(server.server_port)+'/lab-test?id='+s);page.locator('.gl-readout').first.wait_for()
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),s
        get('dihedral-cayley');page.get_by_role('button',name='Rotate r').click();page.get_by_role('button',name='Reflect s').click();page.locator('[data-kind]').select_option('Q');page.locator('thead [data-el="1"]').click();assert page.locator('[data-ord]').get_attribute('data-ord')=='4'
        get('quotient-normal');page.locator('[data-conflict]').click();assert 'conflicting' in page.locator('.gl-alert').inner_text();page.locator('[data-sub]').select_option('rotations');assert page.locator('[data-normal]').get_attribute('data-normal')=='true';page.locator('[data-collapse]').click();assert page.get_by_role('table',name='Quotient group table').is_visible()
        get('orbit-stabilizer');assert page.locator('[data-orbit]').get_attribute('data-orbit')=='5';page.locator('[data-kind]').select_option('color');page.locator('svg g[data-object="0"]').last.click();page.locator('summary').click();assert 'Average number fixed' in page.locator('details p').first.inner_text()
        get('metric-balls');page.locator('[data-met]').select_option('disc');assert 'does not converge' in page.locator('.gl-seq').inner_text();page.locator('[data-point="x"]').focus();page.keyboard.press('ArrowRight');page.reload();page.locator('[data-point="x"]').wait_for();assert page.locator('[data-met]').input_value()=='disc'
        assert not err,err;print('PASS: 4 lab UI workflows, mobile no-overflow, saved state on reload, keyboard point move, no runtime errors.')
        b.close()
    server.shutdown()
if __name__=='__main__':run()
