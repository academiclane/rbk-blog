#!/usr/bin/env python3
"""Tease-don't-explain direction (owner, 2026-12-30) must survive edits.

Off-site content gives a partial answer and links to one specific page
(persona checklist, article or template) with tagged social links; the
blog answers fully. A future content-review queue that drops the rule
would revert every generator reading strategy_public.md, so unconsumed
future queues are checked too. No network, no model.
Run: python3 tests/test_tease_direction.py
"""
import datetime as dt
import glob
import json
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.datetime.now(dt.timezone.utc).date()
PRICE = re.compile(r"[€$£]\s?\d|\bdiscount\b", re.I)


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


class TeaseDirectionTest(unittest.TestCase):
    def test_strategy_and_topics_carry_the_rule(self):
        for rel in ("strategy_public.md", "topics.md",
                    "docs/follower-content-playbook.md"):
            text = " ".join(read(rel).lower().split())
            self.assertIn("tease, do not explain", text, rel)
            self.assertIn("partial answer", text, rel)
            self.assertIn("utm_content", text, rel)
        self.assertIn("email links stay clean", " ".join(read("strategy_public.md").lower().split()))

    def test_generators_tease_and_tag_links(self):
        linkedin = read("scripts/linkedin_post.py")
        self.assertIn("Tease, do not explain", linkedin)
        self.assertIn("utm_source=linkedin&utm_medium=post", linkedin)
        self.assertNotIn("?ref=linkedin", linkedin)
        pins = read("scripts/pins.py")
        self.assertIn("TEASE, DO NOT EXPLAIN", pins)
        self.assertIn('"utm_content": pid', pins)
        # the blog is the destination: it must answer fully, never withhold
        self.assertIn("must answer fully and never withhold",
                      read("scripts/write_post.py"))

    def test_future_content_review_queues_keep_the_rule(self):
        for path in sorted(glob.glob(os.path.join(
                REPO, "queue", "content-review", "20*.json"))):
            env = json.load(open(path, encoding="utf-8"))
            if dt.date.fromisoformat(env["valid_for"]) < TODAY:
                continue  # past or consumed: never edited retroactively
            strategy = env["payload"]["strategy_md"]
            self.assertLess(len(strategy), 2000, path)
            self.assertIn("Tease, do not explain", strategy, path)
            self.assertEqual(strategy.splitlines()[1],
                             f"Updated: {env['valid_for']}", path)

    def test_future_video_queues_tease_with_tagged_links(self):
        for path in sorted(glob.glob(os.path.join(
                REPO, "queue", "video", "20*.json"))):
            env = json.load(open(path, encoding="utf-8"))
            if dt.date.fromisoformat(env["valid_for"]) < TODAY:
                continue
            for item in env["payload"]["items"]:
                text = item.get("description") or item.get("commentary") or ""
                self.assertIn("utm_source=", text, item["title"])
                self.assertIn("utm_content=", text, item["title"])
                self.assertIn("AI-generated voiceover", text, item["title"])
                self.assertTrue(item["contains_synthetic_media"])
                self.assertIsNone(PRICE.search(text), item["title"])
                bullets = [l for l in text.splitlines() if l.startswith("- ")]
                self.assertLessEqual(len(bullets), 2, item["title"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
