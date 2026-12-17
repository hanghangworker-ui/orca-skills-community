import unittest, tempfile, os, json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import state, review

class Test(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)/"工作 测试"
        self.root.mkdir()
        for obj in (state,review):
            m=patch.object(obj,"HOME",Path(d.name)/"private")
            m.start()
            self.addCleanup(m.stop)
        self.p=self.root/"PROJECT_STATE.md"
        self.p.write_bytes(b"original\r\n")
    def call(self,action,actor="A",task="task",**args):
        a=SimpleNamespace(action=action,root=self.root,task=task,actor=actor,to=None,
                          **{k:"中文" for k in state.FIELDS})
        a.__dict__.update(args)
        with patch.dict(os.environ,CODEX_THREAD_ID=actor):
            return state.run(a)
    def do(self,action,**kw):
        return self.call(action,rev=self.call("show")["rev"],**kw)
    def test_owner(self):
        self.do("save")
        self.do("offer",to="B")
        for actor in ["A","C"]:
            with self.assertRaises(ValueError):
                self.do("claim",actor=actor)
        with self.assertRaises(ValueError):
            self.do("save")
        self.do("claim",actor="B")
        with self.assertRaises(ValueError):
            self.do("save")
        self.do("save",actor="B")
        self.assertIn("中文",self.call("show")["body"])
    def test_preserve(self):
        v=self.do("save")
        self.do("save",task="task2")
        self.do("save",goal="新版")
        self.assertTrue(self.p.read_bytes().startswith(b"original\r\n"))
        self.assertIn("中文",self.call("show",task="task2")["body"])
        with self.assertRaises(ValueError):
            self.call("save",rev=v["rev"])
    def test_cancel(self):
        self.do("save")
        self.do("offer")
        self.do("cancel")
        with self.assertRaises(ValueError):
            self.do("claim",actor="B")
    def test_legacy(self):
        self.p.write_bytes(b"# Info\r\n## task\r\nhistory")
        self.assertTrue(self.call("show")["legacy"])
        with self.assertRaises(ValueError):
            self.do("save")
        self.assertTrue(self.p.read_bytes().endswith(b"history"))
    def test_drift(self):
        f=self.root/"文件.txt"
        f.write_text("a")
        self.do("save",file=[f.name])
        self.do("offer",to="B")
        f.write_text("b")
        with self.assertRaises(ValueError):
            self.do("claim",actor="B")
        self.assertEqual(self.call("show")["meta"]["owner"],"A")
    def test_broken(self):
        self.p.write_text("<!-- WH task -->")
        with self.assertRaises(ValueError):
            self.call("show")
    def test_head_changed(self):
        with patch.object(state,"baseline",return_value={"head":"old","branch":"main"}):
            self.do("save")
            self.do("offer",to="B")
        with patch.object(state,"baseline",return_value={"head":"new","branch":"main"}):
            with self.assertRaisesRegex(ValueError,"baseline"):
                self.do("claim",actor="B")
            self.do("cancel")
            self.do("save")
            self.do("offer",to="B")
            self.do("claim",actor="B")
    def test_removed_evidence(self):
        f=self.root/"one.txt"
        f.write_bytes(b"abc")
        self.do("save",file=[f.name])
        f.unlink()
        with self.assertRaisesRegex(ValueError,"evidence"):
            self.do("offer")
        self.do("save",clear_files=True)
        self.assertEqual(self.call("show")["meta"]["files"],{})
    def test_escape(self):
        with self.assertRaises(ValueError):
            self.do("save",file=["../not-mine"])
        self.assertEqual(self.p.read_bytes(),b"original\r\n")
    def test_open_offer(self):
        self.do("save")
        rev=self.do("offer")["rev"]
        self.call("claim",actor="B",rev=rev)
        with self.assertRaisesRegex(ValueError,"stale"):
            self.call("claim",actor="C",rev=rev)
        self.assertEqual(self.call("show")["meta"]["owner"],"B")
    def test_metric(self):
        self.do("save")
        r,_=review.report()
        self.assertEqual(r["new"],{"save":1})
        self.assertNotIn("中文",json.dumps(r,ensure_ascii=False))
        review.main(["ack",r["batch"]])
        self.assertFalse(review.report()[0]["new"])
    def test_hook(self):
        e=dict(trigger="auto",hook_event_name="PostCompact",session_id="session")
        for ignored in [dict(e,trigger="manual"),dict(e,agent_id="x")]:
            self.assertEqual(review.compact(ignored),{})
        self.assertEqual([bool(review.compact(e)) for _ in range(4)],[False,False,True,False])
        self.assertFalse(review.compact(dict(e,session_id="other")))
    def test_hook_platform(self):
        for platform, name in [("win32","windows-handoff"), ("darwin","mac-handoff")]:
            e=dict(trigger="auto",hook_event_name="PostCompact",session_id=platform)
            with patch.object(review.sys,"platform",platform):
                for _ in range(2):
                    self.assertFalse(review.compact(e))
                prompt=review.compact(e)["systemMessage"]
            self.assertIn("$context-check",prompt)
            self.assertIn("$"+name,prompt)
            self.assertFalse(review.report()[0]["new"])
if __name__=="__main__":
    unittest.main()
