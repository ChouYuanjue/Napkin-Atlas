"""Serve the bundled reading desk on localhost, without dependencies."""
import argparse, functools, http.server, pathlib, os
ROOT=pathlib.Path(__file__).resolve().parent/'site'
class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map=dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{'.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.svg':'image/svg+xml'})
    def list_directory(self,path): self.send_error(404); return None
    def end_headers(self):
        self.send_header('Cache-Control','public, no-transform, no-cache, must-revalidate'); self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','strict-origin-when-cross-origin');super().end_headers()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bind',default='127.0.0.1');p.add_argument('--port',type=int,default=8000);args=p.parse_args();os.chdir(str(ROOT));server=http.server.ThreadingHTTPServer((args.bind,args.port),Handler);print(f'Napkin Atlas: http://{args.bind}:{args.port}',flush=True);server.serve_forever()
