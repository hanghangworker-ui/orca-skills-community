from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
tools = runpy.run_path(str(ROOT / "tools/library.py"))


class Library(unittest.TestCase):
    def test_catalog_and_navigation(self):
        with redirect_stdout(StringIO()):
            tools["validate"]()
        self.assertTrue(dict(tools["entries"]())["work-review"])
        text = (ROOT / "README.md").read_text(encoding="utf8")
        for name in ("01-share.yml", "02-feedback.yml"):
            self.assertIn("?template=" + name, text)
            self.assertTrue((ROOT / ".github/ISSUE_TEMPLATE" / name).is_file())

    def test_preview_and_copy_each_skill(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            base = Path(tmp).resolve() / "trial"
            for name, _ in tools["entries"]():
                with self.subTest(skill=name):
                    target = base / name
                    tools["copy_one"](name, base)
                    self.assertFalse(target.exists())
                    tools["copy_one"](name, base, apply=True)
                    original = ROOT / "skills" / name
                    copied = {p.relative_to(target): p.read_bytes() for p in tools["inventory"](target)}
                    self.assertEqual(copied, {p.relative_to(original): p.read_bytes()
                                              for p in tools["inventory"](original)})

    def test_duplicate_or_unsafe_target_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            base = Path(tmp).resolve()
            existing = base / "work-review"
            existing.mkdir()
            before = existing / "SKILL.md"
            before.write_bytes(b"mine")
            for name in ("work-review", "../work-review", "missing", "x/y", "."):
                with self.assertRaises(ValueError):
                    tools["copy_one"](name, base, apply=True)
            self.assertEqual(before.read_bytes(), b"mine")
            with self.assertRaises(ValueError):
                tools["copy_one"]("work-review", ROOT, apply=True)
