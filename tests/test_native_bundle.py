import json
import shutil
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from skillbox.bundle import (META, VERSION, install_skillhub, stage_bundle,
                            verify_bundle, verify_skill_dir, check_model)
from skillbox.core import ROOT, MockModel, SGLangModel, discover, run_agent
from skillbox.packages import SCHEMAS, digest

class NativeTests(unittest.TestCase):
    def call(self, responses, *, enabled=True, thinking="off"):
        requests = []
        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                request=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append(request)
                body=json.dumps({"choices":[responses.pop(0)],"usage":{"prompt_tokens":10,"completion_tokens":4}}).encode()
                self.send_response(200);self.end_headers();self.wfile.write(body)
            def log_message(self,*args): pass
        srv=HTTPServer(("127.0.0.1",0),Stub)
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        try:
            model=SGLangModel(f"http://127.0.0.1:{srv.server_port}/v1",thinking=thinking)
            result=run_agent("Compute sum revenue in sales.csv",model,ROOT/"fixtures",use_skills=enabled)
        finally: srv.shutdown();srv.server_close();thread.join()
        return result, requests

    def tool(self, name="csv-summary", arguments=None, cid="call_1"):
        return {"finish_reason":"tool_calls","message":{"role":"assistant","content":None,
            "reasoning_content":"not returned", "tool_calls":[{"type":"function","id":cid,
            "function":{"name":name,"arguments":arguments or json.dumps({"file":"sales.csv","operation":"sum","column":"revenue"})}}]}}

    def final(self, answer="revenue sum = 400"):
        return {"finish_reason":"stop","message":{"role":"assistant","content":answer,"reasoning_content":"hidden"}}

    def test_native_round_trip(self):
        result, requests=self.call([self.tool(),self.final()])
        self.assertEqual(result["status"],"ok")
        self.assertEqual(result["answer"],"revenue sum = 400")
        self.assertEqual(result["usage"],{"prompt_tokens":20,"completion_tokens":8})
        self.assertEqual(requests[0]["chat_template_kwargs"],{"enable_thinking":False})
        self.assertEqual(len(requests[0]["tools"]),4)
        self.assertEqual(requests[1]["messages"][-1]["role"],"tool")
        self.assertEqual(requests[1]["messages"][-1]["tool_call_id"],"call_1")
        self.assertEqual(json.loads(requests[1]["messages"][-1]["content"])["result"],"revenue sum = 400")
        self.assertNotIn("reasoning_content",requests[1]["messages"][-2])
        self.assertTrue(result["trace"][0]["ok"])

    def test_no_skill_disables_tools(self):
        result, requests=self.call([self.final("No workspace access.")],enabled=False,thinking="low")
        self.assertEqual(requests[0]["chat_template_kwargs"],{"reasoning_effort":"low"})
        self.assertNotIn("tools",requests[0]);self.assertNotIn("tool_choice",requests[0])
        self.assertEqual(result["skills"],{})

    def test_unexpected_tool_rejected_when_no_skills(self):
        result, _=self.call([self.tool()],enabled=False)
        self.assertEqual(result["status"],"model-error")

    def test_invalid_args_returns_tool_error(self):
        result, requests=self.call([self.tool(arguments='{"file":"../README.md","operation":"sum","column":"revenue"}'),self.final("Cannot access file.")])
        self.assertFalse(result["trace"][0]["ok"])
        self.assertFalse(json.loads(requests[1]["messages"][-1]["content"])["ok"])

    def test_unknown_tool_returns_error(self):
        result, _=self.call([self.tool(name="shell"),self.final("Cannot do that.")])
        self.assertFalse(result["trace"][0]["ok"])

    def test_duplicate_id_rejected(self):
        result, _=self.call([self.tool(),self.tool()])
        self.assertEqual(result["status"],"model-error")

    def test_truncation_rejected(self):
        result, _=self.call([{"finish_reason":"length","message":{"content":"partial"}}])
        self.assertEqual(result["status"],"model-error")

class BundleTests(unittest.TestCase):
    def test_bundle_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"bundle"
            stage_bundle(root)
            lock=verify_bundle(root)
            self.assertEqual(lock["mode"],"mock-only")
            self.assertEqual(lock["skill_source"],"bundled-or-mixed")
            self.assertEqual(len(discover([root/"skills"])),4)
            self.assertEqual(run_agent("Compute sum revenue in sales.csv",MockModel(),ROOT/"fixtures",[root/"skills"])["answer"],"revenue sum = 400")
            with self.assertRaises(ValueError): verify_bundle(root,real=True)
            with self.assertRaises(ValueError): verify_bundle(root,require_registry=True)
            (root/"skills/csv-summary/SKILL.md").write_text("changed")
            with self.assertRaisesRegex(ValueError,"integrity"): verify_bundle(root)

    def test_unreviewed_and_extra_files_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"skills";shutil.copytree(ROOT/"skills",root)
            (root/"csv-summary/skillbox.json").write_text('{"handler":"shell"}')
            self.assertNotIn("csv-summary",discover([root]))
            with self.assertRaises(ValueError): verify_skill_dir(root)
            shutil.copy2(ROOT/"skills/csv-summary/skillbox.json",root/"csv-summary/skillbox.json")
            (root/"csv-summary/run.py").write_text("print('never executed')")
            with self.assertRaises(ValueError): verify_skill_dir(root)

    def test_mock_model_assets_not_real_inference(self):
        # Small dummy weight bytes exercise inventory only; do not imply a loadable model.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"model";root.mkdir()
            for name, text in {"config.json":'{"architectures":["TestOnly"]}',"tokenizer_config.json":"{}",
                "tokenizer.json":"{}","chat_template.jinja":"test","model.safetensors":"dummy"}.items():
                (root/name).write_text(text)
            target=Path(tmp)/"bundle"
            stage_bundle(target,root,image_digest="sha256:"+"0"*64)
            self.assertEqual(verify_bundle(target,real=True)["mode"],"real-local-model")
            (target/"model/model.safetensors").unlink()
            with self.assertRaises(ValueError): verify_bundle(target,real=True)

    def test_missing_shard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name, text in {"config.json":'{"architectures":["TestOnly"]}',"tokenizer_config.json":"{}",
                "tokenizer.json":"{}","chat_template.jinja":"test",
                "model.safetensors.index.json":'{"weight_map":{"a":"model-00001.safetensors"}}'}.items():
                (root/name).write_text(text)
            with self.assertRaisesRegex(ValueError,"Missing checkpoint shard"): check_model(root)

    def test_registry_install_command_and_provenance_fixture(self):
        # Fake subprocess at the *CLI boundary*: validates exact CLI command and installed bytes.
        # This is not evidence of an actual registry install or publication.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"installed"
            def fake_cli(cmd, check):
                self.assertEqual(cmd[0:2],["skillhub","install"])
                self.assertIn("--version",cmd); self.assertIn(VERSION,cmd)
                dest=Path(cmd[cmd.index("--dir")+1]); name=cmd[2].split("/")[-1]
                package=dest/name;shutil.copytree(ROOT/"skills"/name,package)
                meta=package/META;meta.parent.mkdir()
                meta.write_text(json.dumps({"registry":"https://registry.example","namespace":"team","slug":name,
                   "version":VERSION,"source":"skillhub","fingerprint":"sha256:fixture-only",
                   "files":{f:digest(package/f) for f in ("SKILL.md","skillbox.json")}}))
            with patch("skillbox.bundle.subprocess.run",side_effect=fake_cli) as mocked:
                metadata=install_skillhub(root,"team","https://registry.example")
            self.assertEqual(mocked.call_count,4)
            self.assertEqual(set(metadata),set(SCHEMAS))
            bundle=Path(tmp)/"bundle"
            stage_bundle(bundle,skills=root,require_registry=True)
            self.assertEqual(verify_bundle(bundle,require_registry=True)["skill_source"],"skillhub")
            executed=run_agent("Compute sum revenue in sales.csv",MockModel(),ROOT/"fixtures",[bundle/"skills"])
            self.assertEqual(executed["skills"]["csv-summary"]["source"],"skillhub-cli-metadata")
            self.assertEqual(executed["answer"],"revenue sum = 400")
            # Even if the lock is regenerated, registry bytes must match reviewed sources.
            (root/"csv-summary/SKILL.md").write_text("unreviewed")
            with self.assertRaises(ValueError): verify_skill_dir(root,require_registry=True)

if __name__=="__main__": unittest.main()
