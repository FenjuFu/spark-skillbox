import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from skillbox.core import ROOT, MockModel, SGLangModel, SkillError, discover, execute_skill, parse_action, run_agent
from skillbox.cli import evaluate

class CoreTests(unittest.TestCase):
    def test_discover(self):
        self.assertEqual(len(discover([ROOT/"skills"])),4)
    def test_csv(self):
        self.assertIn("400",execute_skill("csv-summary",dict(file="sales.csv",column="revenue",operation="sum"),ROOT/"fixtures"))
    def test_doc(self):
        self.assertIn("L2:",execute_skill("document-search",dict(file="manual.md",keyword="restart"),ROOT/"fixtures"))
    def test_actions(self):
        result=execute_skill("action-items",dict(file="meeting.md"),ROOT/"fixtures")
        self.assertIn("Verify offline launch",result)
        self.assertNotIn("Review prototype",result)
    def test_path_traversal(self):
        with self.assertRaises(SkillError):
            execute_skill("text-stats",dict(file="../.gitignore",metric="words"),ROOT/"fixtures")
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp); (path/"escape.txt").symlink_to(ROOT/"fixtures/note.txt")
            with self.assertRaises(SkillError):
                execute_skill("text-stats",dict(file="escape.txt",metric="words"),path)
    def test_external_endpoint(self):
        with self.assertRaises(SkillError):
            SGLangModel("https://api.example.com/v1")
    def test_unknown_tool(self):
        with self.assertRaises(SkillError):
            execute_skill("shell",{},ROOT/"fixtures")
    def test_no_skill(self):
        out=run_agent("Compute sum revenue in sales.csv",MockModel(),ROOT/"fixtures",use_skills=False)
        self.assertFalse(any(t["type"]=="skill" for t in out["trace"]))
    def test_parse(self):
        self.assertEqual(parse_action('<think>private</think>{"action":"final","answer":"ok"}')["answer"],"ok")
    def test_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill=Path(tmp)/"text-stats"; skill.mkdir(); (skill/"SKILL.md").write_text("---\nname: text-stats\ndescription: Count words\n---\n")
            (skill/".skillhub").mkdir(); (skill/".skillhub/metadata.json").write_text('{"namespace":"team","slug":"text-stats","version":"1.0.0"}')
            self.assertEqual(discover([Path(tmp)])["text-stats"]["version"],"1.0.0")
    def test_eval(self):
        tasks=json.loads((ROOT/"fixtures/tasks.json").read_text())
        out=evaluate(MockModel(),tasks,ROOT/"fixtures",[ROOT/"skills"])
        self.assertEqual(out["scope"],"protocol-smoke-only")
        self.assertEqual(out["summary"]["skills"]["passed"],len(tasks))
        self.assertEqual(out["summary"]["no_skills"]["passed"],0)
        self.assertIsNone(out["summary"]["skills"]["mean_reported_tokens"])
    def test_sglang_protocol(self):
        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                request=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert self.path=="/v1/chat/completions"
                assert request["model"]=="spark2.6"
                data=json.dumps({"choices":[{"message":{"content":'{"action":"final","answer":"ok"}'}}],"usage":{"prompt_tokens":10,"completion_tokens":4}}).encode()
                self.send_response(200);self.end_headers();self.wfile.write(data)
            def log_message(self,*args): pass
        srv=HTTPServer(("127.0.0.1",0),Stub)
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        try:
            model=SGLangModel(f"http://127.0.0.1:{srv.server_port}/v1")
            out=run_agent("hello",model,ROOT/"fixtures")
            self.assertEqual(out["answer"],"ok")
            self.assertEqual(out["usage"]["prompt_tokens"],10)
        finally: srv.shutdown();srv.server_close();thread.join()

if __name__=="__main__": unittest.main()
