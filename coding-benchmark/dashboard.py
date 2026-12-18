from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import html,re,json
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=self.path.split('?')[0]
        if path=='/':
            rows=[]
            for f in sorted((ROOT/'runs').glob('*/summary.json'),reverse=True):
                try:
                    d=json.loads(f.read_text());name=f.parent.name;status=json.loads((f.parent/'run.json').read_text()).get('status');rows.append(f'<li><a href="/run/{html.escape(name)}">{html.escape(name)}</a> – {d["completed"]}/{d["planned"]} · Pass@1 {d["first"]["pass_percent"]}% · {html.escape(str(status))}</li>')
                except (ValueError,KeyError):continue
            body='<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="10"><title>Coding benchmark</title><style>body{font:18px system-ui;max-width:900px;margin:3rem auto}li{margin:1rem}</style><h1>Local coding benchmarks</h1><p><a href="/latest">Current full report (snapshot)</a></p><h2>Run history</h2><ul>'+''.join(rows)+'</ul>'
        elif path=='/latest' or re.fullmatch(r'/run/[A-Za-z0-9_-]+',path):
            f=ROOT/'reports/benchmark_report.html' if path=='/latest' else ROOT/'runs'/path.split('/')[-1]/'benchmark_report.html'
            if not f.is_file():self.send_error(404);return
            body=f.read_text()
        else:self.send_error(404);return
        data=body.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; script-src 'none'; base-uri 'none'; frame-ancestors 'none'");self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8095),Handler).serve_forever()
