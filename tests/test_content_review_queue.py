#!/usr/bin/env python3
"""Local tests for the Muse-operated content-review queue consumer.

Runs scripts/content_review.py in a temp fixture repo. No network, no model.
Run: python3 tests/test_content_review_queue.py
"""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.datetime.now(dt.timezone.utc).date()
OLD = TODAY - dt.timedelta(days=20)


def queue(**payload_over):
    payload = {
        "strategy_md": ("# Content strategy (updated by the daily review)\n"
                        f"Updated: {TODAY}\n\n"
                        "Double down on tool-intent topics.\n"
                        "The top article got 123 views yesterday.\n"
                        "Keep calls to action plain: open the article or send a message."),
        "refresh": [{"slug": "old-post", "title": "Old post, clearer title",
                     "description": "A clearer description matching what people search."}],
        "new_topics": ["Scope three supplier data checklist | ghg"],
    }
    payload.update(payload_over)
    return {"schema_version": 1, "idempotency_key": f"content-review-{TODAY}-v1",
            "valid_for": str(TODAY), "created_at": f"{TODAY}T17:30:00Z", "payload": payload}


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="rbk-cr-")
        os.makedirs(os.path.join(self.root, "scripts"))
        os.makedirs(os.path.join(self.root, "content", "posts"))
        os.makedirs(os.path.join(self.root, "queue", "content-review"))
        shutil.copy(os.path.join(REPO, "scripts", "content_review.py"),
                    os.path.join(self.root, "scripts", "content_review.py"))
        self.write("strategy_public.md", "# Content strategy (updated by the daily review)\nUpdated: 2000-01-01\n\nOld.\n")
        self.write("topics.md", "# Topics\n\n- Existing topic title here | iso\n")
        self.write("content/posts/old.md",
                   f"---\nslug: old-post\ntitle: Old title\ndescription: Old description.\n"
                   f"date: {OLD}\nproduct_name: GHG\n---\nBody.\n")

    def tearDown(self):
        shutil.rmtree(self.root)

    def write(self, rel, text):
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel):
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def put_queue(self, env):
        self.write(f"queue/content-review/{TODAY}.json", json.dumps(env))

    def run_script(self, dry=False):
        env = dict(os.environ)
        if dry:
            env["CONTENT_REVIEW_DRY_RUN"] = "1"
        return subprocess.run([sys.executable, os.path.join(self.root, "scripts", "content_review.py")],
                              capture_output=True, text=True, env=env)

    def snapshot(self):
        return {rel: self.read(rel) for rel in
                ("strategy_public.md", "topics.md", "content/posts/old.md")}

    def test_apply_strips_leak_and_marks_consumed(self):
        self.put_queue(queue())
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        strat = self.read("strategy_public.md")
        self.assertNotIn("123 views", strat)
        self.assertIn("Double down on tool-intent topics.", strat)
        self.assertIn("title: Old post, clearer title", self.read("content/posts/old.md"))
        self.assertIn(f"updated: {TODAY}", self.read("content/posts/old.md"))
        self.assertIn("- Scope three supplier data checklist | ghg", self.read("topics.md"))
        marker = json.loads(self.read(f"queue/content-review/consumed/{TODAY}.json"))
        self.assertEqual(marker["idempotency_key"], f"content-review-{TODAY}-v1")

    def test_rerun_is_idempotent_noop(self):
        self.put_queue(queue())
        self.assertEqual(self.run_script().returncode, 0)
        before = self.snapshot()
        r = self.run_script()
        self.assertEqual(r.returncode, 0)
        self.assertIn("already consumed", r.stdout)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.read("topics.md").count("Scope three supplier"), 1)

    def test_missing_queue_fails_closed(self):
        before = self.snapshot()
        r = self.run_script()
        self.assertEqual(r.returncode, 0)
        self.assertIn("FAIL CLOSED", r.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_stale_queue_fails_closed(self):
        env = queue(); env["valid_for"] = str(TODAY - dt.timedelta(days=1))
        self.put_queue(env)
        before = self.snapshot()
        r = self.run_script()
        self.assertIn("FAIL CLOSED", r.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_refresh_bare_object_rejected(self):
        self.put_queue(queue(refresh={"slug": "old-post", "title": "T", "description": "D"}))
        before = self.snapshot()
        r = self.run_script()
        self.assertIn("refresh must be a list", r.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_price_in_refresh_rejected(self):
        self.put_queue(queue(refresh=[{"slug": "old-post", "title": "Now only €49",
                                        "description": "A description."}]))
        before = self.snapshot()
        r = self.run_script()
        self.assertIn("contains a price", r.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_dry_run_writes_nothing(self):
        self.put_queue(queue())
        before = self.snapshot()
        r = self.run_script(dry=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("DRY RUN", r.stdout)
        self.assertNotIn("123 views", r.stdout)
        self.assertIn("leak lines stripped: 1", r.stdout)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(os.path.exists(os.path.join(self.root, "queue", "content-review", "consumed")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
