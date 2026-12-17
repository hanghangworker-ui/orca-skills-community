"""Offline behavior tests with synthetic inputs. Never record real outcomes."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]


def module(pkg, name):
    return runpy.run_path(str(ROOT / "skills" / pkg / "scripts" / (name + ".py")))


def fixture(pkg):
    return json.loads((ROOT / "skills" / pkg / "references/example.json").read_bytes())


wr = module("work-review", "review")
classify = module("event-recap", "shortlist")["classify"]
now = wr["moment"]("2026-06-07T18:00:00+08:00")


class WorkReview(unittest.TestCase):
    def setUp(self):
        self.source = fixture("work-review")
        self.row = self.source["rows"][1]

    def review(self, *rows):
        return wr["review"](dict(rows=list(rows)), now)

    def test_old_confirmed_not_carried_over_or_counted_twice(self):
        report = wr["review"](self.source, now)
        text = wr["render"](report)
        self.assertEqual(len(report["tasks"]), 3)
        self.assertEqual(text.count("v3 · 已派出"), 1)
        self.assertIn("上次本人确认  v2", text)
        self.assertIn("另一台演示机", text)
        self.assertEqual(text.count("- [ ]"), 1)
        self.assertIn("选定演示设备", text)

    def test_decisions_limit_and_paused(self):
        rows = [dict(self.row, goal=str(i), decision=f"choose{i}") for i in range(5)]
        rows[4]["state"] = "paused"
        text = wr["render"](self.review(*rows))
        self.assertEqual(text.count("- [ ]"), 3)
        self.assertIn("另有 1 项", text)
        self.assertIn("choose3", text)
        self.assertNotIn("choose4", text)

    def test_as_of_and_resolved_block(self):
        old = self.source["rows"][4]
        resolved = dict(old, at="2026-06-02T12:00:00Z", state="tested")
        future = dict(old, at="2026-06-08T00:00:00Z")
        report = self.review(old, resolved, future)
        self.assertEqual(report["tasks"], [])
        self.assertEqual(len(report["gaps"]), 1)
        self.assertEqual(len(self.review(dict(self.row, at="2026-06-05T10:00:00Z"))["tasks"]), 1)
        self.assertIn("没有符合", wr["render"](self.review()))

    def test_conflict_missing_proof_and_version(self):
        for rows in ([self.row, dict(self.row, state="confirmed")],
                     [dict(self.row, evidence="", state="tested")],
                     [dict(self.row, rev=0, state="confirmed")],
                     [self.row, dict(self.row, version="other")]):
            self.assertEqual(self.review(*rows)["tasks"][0]["state"], "unknown")
        with self.assertRaises(ValueError):
            self.review(dict(self.row, at="2026-06-05T10:00"))

    def test_old_block_and_markdown(self):
        row = dict(self.row, evidence="![tracking](remote) <img>")
        old = dict(row, rev=1, state="blocked", at="2025-06-01T01:00:00Z")
        text = wr["render"](self.review(old, row))
        self.assertIn("遗留阻塞", text)
        self.assertNotIn("![tracking]", text)
        self.assertNotIn("<img>", text)


class Shortlist(unittest.TestCase):
    def setUp(self):
        self.source = fixture("event-recap")
        self.image = self.source["items"][1]

    def test_approved_only(self):
        result = classify(self.source)
        self.assertEqual(result["shortlist"], ["F1", "M1"])
        self.assertEqual(set(result["internal_only"]), {"M2", "N3", "Q4"})
        self.assertNotIn("试车", str(result))

    def test_repeated_and_conflicting_permit(self):
        self.source["items"].append(deepcopy(self.image))
        self.assertEqual(classify(self.source)["shortlist"].count("M1"), 1)
        self.image["rights"] = "pending"
        self.assertNotIn("M1", classify(self.source)["shortlist"])

    def test_missing_or_wrong_attribution_is_private(self):
        for key, value in (("verified", "true"), ("kind", "internal"), ("faces", ""),
                           ("selected", False), ("slot", "  "), ("channel", "private"),
                           ("source", None), ("event", "other")):
            with self.subTest(key=key):
                data = dict(self.source, items=[dict(self.image, **{key: value})])
                self.assertEqual(classify(data)["shortlist"], [])
        self.assertEqual(classify(dict(self.source, items=[]))["shortlist"], [])
        with self.assertRaises(ValueError):
            classify(dict(self.source, items=[dict(self.image, id="bad name")]))
