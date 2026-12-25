"""Browser and numerical verification of the four Neon reader-lab modules."""
import functools,http.server,threading,pathlib
from playwright.sync_api import sync_playwright
P=pathlib.Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path=='/test':
   b=b"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><div id=lab></div>";self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b);return
  super().do_GET()
def run():
 s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(P/'site')));threading.Thread(target=s.serve_forever,daemon=True).start()
 with sync_playwright() as pw:
  paths=[pathlib.Path(pw.chromium.executable_path),pathlib.Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),pathlib.Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),pathlib.Path('/usr/bin/chromium')]
  b=pw.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None));p=b.new_page(viewport={'width':375,'height':812});err=[];p.on('pageerror',lambda x:err.append(str(x)));p.goto('http://127.0.0.1:'+str(s.server_port)+'/test')
  for id in ['linear-map-2d','discrete-fourier','quantum-circuit','epsilon-delta']:
   p.evaluate("async id=>{let mod=await import('/edition/labs/'+id+'.js');window.mod=mod;window.rs={};mod.default(document.querySelector('#lab'),{onStateChange:x=>window.rs=x});}",id)
   assert p.locator('.rl-output').inner_text()
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),id
   if id=='linear-map-2d':
    p.get_by_role('button',name='Reflection').click();assert p.evaluate('mod.analyze(rs.matrix).det')==-1;p.get_by_role('button',name='Projection').click();assert p.evaluate('mod.analyze(rs.matrix).singular') and 'Kernel:' in p.locator('output.rl-output').inner_text()
   if id=='discrete-fourier':
    assert p.evaluate("()=>[8,16,32].every(n=>{let input=Array.from({length:n},(_,i)=>Math.cos(2*Math.PI*3*i/n)+.245*Math.sin(2*Math.PI*i/n)+.1),d=mod.transform(input);return input.every((v,i)=>{let [a,b]=mod.reconstruct(d,i/n).at(-1);return Math.hypot(a-v,b)<1e-10})})")
    p.get_by_role('button',name='Toggle harmonic 1',exact=True).click();assert p.evaluate('rs.flags[1]') is False;p.get_by_role('button',name='Play phasors').click();p.wait_for_timeout(80);p.get_by_role('button',name='Pause phasors').click();assert p.evaluate('rs.phase')>0
   if id=='quantum-circuit':
    assert p.evaluate("()=>{let f=mod.evolve(2,[0,0],[{g:'H',t:0,c:[]},{g:'CNOT',t:1,c:[0]}]);return Math.abs(f[0]**2-.5)<1e-9&&Math.abs(f[3]**2-.5)<1e-9&&f[1]===0&&f[2]===0}")
    p.get_by_role('button',name='Toffoli computes AND').click();assert p.evaluate('mod.evolve(rs.n,rs.bits,rs.gates,rs.step)[7]')==1;p.get_by_role('button',name='Toggle input q1').click();assert p.evaluate('mod.evolve(rs.n,rs.bits,rs.gates,rs.step)[4]')==1
   if id=='epsilon-delta':
    assert p.evaluate("()=>[[1,.4],[.2,.06],[.5,.224],[2,.731]].every(([e,d])=>mod.certify('square',e,d).ok===(d*(2+d)<=e))&&!mod.certify('step',1,1e-10).ok&&mod.certify('osc',1.0001,.01).ok&&mod.certify('linear',.5,.25).ok&&!mod.certify('linear',.499,.25).ok")
    p.get_by_label('Function',exact=True).select_option('osc');assert p.locator('.rl-output').get_attribute('data-pass')=='false'
  assert not err,err;b.close()
 s.shutdown();print('4 reader labs: compact viewport, input/state changes, determinant/eigen geometry, DFT reconstruction for n=8/16/32, Bell probabilities & Toffoli truth cases, analytic epsilon-delta certificates: PASS.')
if __name__=='__main__':run()
