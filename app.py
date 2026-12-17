"""Why-FI local-only web server; Python standard library, no setup packages."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, mimetypes, threading, webbrowser
from engine import load_knowledge, validate_knowledge, evaluate
# Vercel Python memakai app.py sebagai entrypoint; handler melayani aset dan API.

ROOT=Path(__file__).resolve().parent
KB=load_knowledge(); validate_knowledge(KB)
CASES=json.loads((ROOT/'tests'/'cases.json').read_text(encoding='utf-8'))
ASSETS={'/': 'index.html','/style.css':'style.css','/app.js':'app.js','/favicon.svg':'favicon.svg'}

class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, data, content_type):
        self.send_response(status); self.send_header('Content-Type',content_type); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def json(self,status,payload): self.send_data(status,json.dumps(payload,ensure_ascii=False).encode(),'application/json; charset=utf-8')
    def do_GET(self):
        from urllib.parse import urlparse,parse_qs; _u=urlparse(self.path); path=parse_qs(_u.query).get('route',[_u.path])[0]
        if path=='/api/knowledge': return self.json(200,{**KB,'cases':CASES})
        if path not in ASSETS: return self.json(404,{'error':'Rute tidak ditemukan.'})
        p=ROOT/'static'/ASSETS[path]; typ=mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
        self.send_data(200,p.read_bytes(),typ+('; charset=utf-8' if typ.startswith('text/') or p.suffix=='.js' else ''))
    def do_POST(self):
        from urllib.parse import urlparse,parse_qs
        _u=urlparse(self.path); path=parse_qs(_u.query).get('route',[_u.path])[0]
        if path != '/api/infer': return self.json(404, {'error':'Rute tidak ditemukan.'})
        if 'application/json' not in self.headers.get('Content-Type',''):
            return self.json(415,{'error':'Content-Type harus application/json.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32768: raise ValueError('Ukuran permintaan tidak valid.')
            payload=json.loads(self.rfile.read(n))
            if not isinstance(payload,dict): raise ValueError('Permintaan tidak valid.')
            return self.json(200,evaluate(payload.get('answers',{}),payload.get('flow','general'),KB))
        except (ValueError,TypeError,AttributeError,UnicodeError): return self.json(400,{'error':'Permintaan tidak valid. Periksa jawaban.'})

    def _method_not_allowed(self):
        self.json(405,{'error':'Metode tidak diizinkan.'})
    do_PUT=do_PATCH=do_DELETE=do_HEAD=do_OPTIONS=_method_not_allowed

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Why-FI local expert system'); parser.add_argument('--port',type=int,default=8765); parser.add_argument('--no-browser',action='store_true'); args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{args.port}/'; print(f'Why-FI aktif di {url}\nTekan Ctrl+C untuk berhenti.',flush=True)
    if not args.no_browser: threading.Timer(.4,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
