"""Local-only web interface. No external assets and no arbitrary paths."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import ROOT, SkillError, discover, run_agent

def serve(model, workspace, roots, port=8080):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,data,kind="application/json"):
            body=json.dumps(data,ensure_ascii=False).encode() if kind=="application/json" else data
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def valid_host(self):
            return self.headers.get("Host","") in {f"127.0.0.1:{port}",f"localhost:{port}"}
        def do_GET(self):
            if not self.valid_host():
                return self.reply(403,{"error":"Invalid host"})
            if self.path=="/":
                return self.reply(200,(ROOT/"web/index.html").read_bytes(),"text/html; charset=utf-8")
            if self.path=="/api/status":
                return self.reply(200,{"backend":model.name,"model":model.model,"skills":discover(roots)})
            return self.reply(404,{"error":"Not found"})
        def do_POST(self):
            if not self.valid_host() or self.path!="/api/run":
                return self.reply(403,{"error":"Rejected"})
            if self.headers.get("Origin") not in (None,f"http://127.0.0.1:{port}",f"http://localhost:{port}"):
                return self.reply(403,{"error":"Invalid origin"})
            try:
                if self.headers.get_content_type()!="application/json":
                    raise SkillError("Expected JSON")
                size=int(self.headers.get("Content-Length","0"))
                if not 1<=size<=16_000:
                    raise SkillError("Invalid size")
                body=json.loads(self.rfile.read(size))
                data=run_agent(body["task"],model,workspace,roots,use_skills=body.get("skills",True) is True)
            except (ValueError,KeyError,TypeError,OSError) as e:
                return self.reply(400,{"error":str(e)[:500]})
            self.reply(200,data)
    print(f"Spark SkillBox: http://127.0.0.1:{port} ({model.name})",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
