"""Capture the real manipulated scheme laboratory, not a mock."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import socket,threading,http.server,functools,os,sys
r=Path(__file__).resolve().parents[1];dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(r/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 candidates=[pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium']
 ex=next((a for a in candidates if Path(a).is_file()),None);b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}));ctx=b.new_context(viewport={'width':1280,'height':800});p=ctx.new_page();p.goto('http://127.0.0.1:'+str(srv.server_port)+'/labs/spec-explorer');p.locator('.lab-interactive select').first.select_option('Z');p.locator('.lab-interactive select').nth(1).select_option('rational');p.locator('.lab-interactive select').nth(3).select_option('19');p.wait_for_function("document.querySelector('.lab-note')?.innerText.includes('not regular at (19)')");assert p.locator('#theme-cycle').is_visible();p.screenshot(path=str(dest/'verify-labs-1280.png'));print(p.locator('.lab-note').inner_text());b.close()
srv.shutdown()
