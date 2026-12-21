#!/usr/bin/env python3
"""Local tests for the video queue gate and the upload payload builders.

Pure functions + temp fixture files only. No network, no credentials.
Run: python3 tests/test_video_queue.py
"""
import base64, datetime as dt, json, os, shutil, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import video_queue as vq          # noqa: E402
import youtube_upload as yt       # noqa: E402
import linkedin_video as li       # noqa: E402

TODAY = dt.datetime.now(dt.timezone.utc).date()


def yt_item(**over):
    item = {"platform": "youtube", "style": "A", "kind": "short",
            "file": "queue/video/media/a-short.mp4",
            "title": "Your customer sent an ESG questionnaire",
            "description": "Answer it once, reuse it everywhere.",
            "tags": ["VSME", "ESG"], "privacy": "public",
            "contains_synthetic_media": True}
    item.update(over)
    return item


def li_item(**over):
    item = {"platform": "linkedin", "style": "B", "kind": "teaser",
            "file": "queue/video/media/b-teaser.mp4",
            "title": "CBAM year one, in forty seconds",
            "commentary": "Hook line.\nFull walkthrough: https://youtu.be/example\n#CBAM",
            "tags": ["CBAM"], "privacy": "public",
            "contains_synthetic_media": True}
    item.update(over)
    return item


def envelope(items, **over):
    env = {"schema_version": 1, "idempotency_key": f"video-{TODAY}-v1",
           "valid_for": str(TODAY), "created_at": f"{TODAY}T06:00:00Z",
           "payload": {"items": items}}
    env.update(over)
    return env


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="rbk-video-")
        os.makedirs(os.path.join(self.root, "queue", "video", "media"))
        os.makedirs(os.path.join(self.root, "data"))
        for name in ("a-short.mp4", "b-teaser.mp4"):
            with open(os.path.join(self.root, "queue", "video", "media", name), "wb") as f:
                f.write(b"\x00" * 1024)

    def tearDown(self):
        shutil.rmtree(self.root)

    def validate(self, env):
        return vq.validate_envelope(env, root=self.root, today=TODAY)

    def test_valid_envelope_passes(self):
        items, errs, warns = self.validate(envelope([yt_item(), li_item()]))
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 2)

    def test_price_rejected_everywhere(self):
        for over in ({"title": "Now only €49"}, {"description": "Just 49 EUR today"},
                     {"tags": ["$10 deal"]}, {"description": "Get 10% off now"}):
            _items, errs, _w = self.validate(envelope([yt_item(**over)]))
            self.assertTrue(any("price" in e for e in errs), over)

    def test_synthetic_flag_required_true(self):
        for over in ({}, {"contains_synthetic_media": False},
                     {"contains_synthetic_media": "true"}):
            item = yt_item()
            item.pop("contains_synthetic_media")
            item.update(over)
            _i, errs, _w = self.validate(envelope([item]))
            self.assertTrue(any("contains_synthetic_media" in e for e in errs), over)

    def test_privacy_required_explicit(self):
        item = yt_item()
        del item["privacy"]
        _i, errs, _w = self.validate(envelope([item]))
        self.assertTrue(any("privacy is required" in e for e in errs))
        _i, errs, _w = self.validate(envelope([yt_item(privacy="friends")]))
        self.assertTrue(any("privacy must be one of" in e for e in errs))
        # LinkedIn cannot honour unlisted/private: refuse rather than guess.
        _i, errs, _w = self.validate(envelope([li_item(privacy="unlisted")]))
        self.assertTrue(any("LinkedIn" in e for e in errs))

    def test_publish_at_rules(self):
        _i, errs, _w = self.validate(envelope(
            [yt_item(publish_at=f"{TODAY}T13:00:00Z")]))  # public + publish_at
        self.assertTrue(any("publish_at requires" in e for e in errs))
        _i, errs, _w = self.validate(envelope(
            [yt_item(privacy="private", publish_at=f"{TODAY}T13:00:00Z")]))
        self.assertEqual(errs, [])
        _i, errs, _w = self.validate(envelope(
            [li_item(publish_at=f"{TODAY}T13:00:00Z")]))
        self.assertTrue(any("YouTube-only" in e for e in errs))

    def test_file_rules(self):
        for over, needle in (
                ({"file": "queue/video/media/missing.mp4"}, "does not exist"),
                ({"file": "../outside.mp4"}, "clean repo-relative"),
                ({"file": "scripts/a-short.mp4"}, "must live under"),
                ({"file": "queue/video/media/a-short.mov"}, "must end in")):
            _i, errs, _w = self.validate(envelope([yt_item(**over)]))
            self.assertTrue(any(needle in e for e in errs), (over, errs))

    def test_linkedin_size_cap(self):
        big = os.path.join(self.root, "queue", "video", "media", "b-teaser.mp4")
        with open(big, "wb") as f:
            f.truncate(vq.SIZE_CAPS["linkedin"] + 1)  # sparse, no real bytes
        _i, errs, _w = self.validate(envelope([li_item()]))
        self.assertTrue(any("over the" in e and "cap" in e for e in errs))

    def test_title_limits(self):
        _i, errs, _w = self.validate(envelope([yt_item(title="x" * 101, kind="long")]))
        self.assertTrue(any("at most 100" in e for e in errs))
        _i, errs, warns = self.validate(envelope([yt_item(title="x" * 61)]))
        self.assertEqual(errs, [])
        self.assertTrue(any("<= 60" in w for w in warns))

    def test_example_and_stale_and_duplicate_rejected(self):
        _i, errs, _w = self.validate(envelope([yt_item()], example=True))
        self.assertTrue(any("example" in e for e in errs))
        _i, errs, _w = self.validate(envelope(
            [yt_item()], valid_for=str(TODAY - dt.timedelta(days=1))))
        self.assertTrue(any("valid_for" in e for e in errs))
        _i, errs, _w = self.validate(envelope([yt_item(), yt_item()]))
        self.assertTrue(any("duplicates" in e for e in errs))

    def test_idempotency_log_and_marker(self):
        env = envelope([yt_item(), li_item()])
        log = {"items": {}}
        key = vq.item_key(env, yt_item())
        self.assertFalse(vq.already_done(log, key))
        vq.record(log, key, {"platform": "youtube", "video_id": "abc123"})
        self.assertTrue(vq.already_done(log, key))
        vq.save_log(log, root=self.root)
        self.assertTrue(vq.already_done(vq.load_log(root=self.root), key))
        # Consumed marker: same queue -> no-op skip; different queue -> fail closed.
        items, errs, _w = self.validate(env)
        self.assertEqual(errs, [])
        mine, skip = vq.platform_items(env, items, "youtube", root=self.root, day=TODAY)
        self.assertEqual((len(mine), skip), (1, None))
        vq.write_marker(self.root, TODAY, "youtube", env, "deadbeef")
        mine, skip = vq.platform_items(env, items, "youtube", root=self.root, day=TODAY)
        self.assertEqual(mine, [])
        self.assertIn("already consumed", skip)
        other = envelope([yt_item()], idempotency_key="video-other-v1")
        mine, skip = vq.platform_items(other, items, "youtube", root=self.root, day=TODAY)
        self.assertEqual(mine, [])
        self.assertIn("different content", skip)
        # The other platform is unaffected by YouTube's marker.
        mine, skip = vq.platform_items(env, items, "linkedin", root=self.root, day=TODAY)
        self.assertEqual((len(mine), skip), (1, None))

    def test_committed_example_is_skipped(self):
        env = json.load(open(os.path.join(REPO, "queue", "video", "example.json")))
        self.assertTrue(env["example"])
        _i, errs, _w = vq.validate_envelope(env, root=REPO, today=TODAY)
        self.assertTrue(any("example" in e for e in errs))


class PayloadTest(unittest.TestCase):
    def test_youtube_metadata_shape(self):
        body = yt.build_video_metadata(yt_item(privacy="unlisted"))
        self.assertEqual(body["status"], {"privacyStatus": "unlisted",
                                          "containsSyntheticMedia": True,
                                          "selfDeclaredMadeForKids": False})
        self.assertEqual(body["snippet"]["title"],
                         "Your customer sent an ESG questionnaire")
        self.assertEqual(body["snippet"]["tags"], ["VSME", "ESG"])
        body = yt.build_video_metadata(yt_item(
            privacy="private", publish_at="2026-12-22T13:00:00Z"))
        self.assertEqual(body["status"]["publishAt"], "2026-12-22T13:00:00Z")
        cap = yt.build_captions_metadata("abc123")
        self.assertEqual(cap["snippet"]["videoId"], "abc123")
        self.assertFalse(cap["snippet"]["isDraft"])

    def test_linkedin_bodies_shape(self):
        init = li.build_initialize_body("urn:li:person:x", 12345, with_thumbnail=True)
        self.assertEqual(init["initializeUploadRequest"],
                         {"owner": "urn:li:person:x", "fileSizeBytes": 12345,
                          "uploadCaptions": False, "uploadThumbnail": True})
        fin = li.build_finalize_body("urn:li:video:y", "", ["etag1", "etag2"])
        self.assertEqual(fin["finalizeUploadRequest"]["uploadedPartIds"],
                         ["etag1", "etag2"])
        post = li.build_post_body("urn:li:person:x", "urn:li:video:y",
                                  li_item(commentary="Costs (real) *check* #CBAM"))
        self.assertEqual(post["author"], "urn:li:person:x")
        self.assertEqual(post["visibility"], "PUBLIC")
        self.assertEqual(post["lifecycleState"], "PUBLISHED")
        self.assertEqual(post["content"]["media"]["id"], "urn:li:video:y")
        # little-text escaping: parentheses and asterisks escaped, hashtag kept.
        self.assertIn(r"\(real\)", post["commentary"])
        self.assertIn(r"\*check\*", post["commentary"])
        self.assertIn("#CBAM", post["commentary"])


class SplitMediaTest(unittest.TestCase):
    def test_split_b64_parts_resolve_and_validate(self):
        root = tempfile.mkdtemp(prefix="rbk-video-split-")
        try:
            media = os.path.join(root, "queue", "video", "media")
            os.makedirs(media)
            mp4 = b"\x00\x00\x00\x18ftypmp42" + b"\x01" * 5000
            b64 = base64.encodebytes(mp4)
            half = len(b64) // 2
            for n, chunk in ((1, b64[:half]), (2, b64[half:])):
                with open(os.path.join(media, f"c-short.mp4.b64.part{n:02d}"), "wb") as f:
                    f.write(chunk)
            item = yt_item(style="C", file="queue/video/media/c-short.mp4")
            _items, errs, _warns = vq.validate_envelope(envelope([item]), root=root)
            self.assertEqual(errs, [])
            resolved = vq.resolve_media(root, "queue/video/media/c-short.mp4")
            with open(resolved, "rb") as f:
                self.assertEqual(f.read(), mp4)
            # A missing middle part must fail closed, not truncate.
            os.remove(os.path.join(media, "c-short.mp4.b64.part01"))
            os.remove(resolved)
            with self.assertRaises(FileNotFoundError):
                vq.resolve_media(root, "queue/video/media/c-short.mp4")
        finally:
            shutil.rmtree(root)


class SlotTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="rbk-video-slot-")
        os.makedirs(os.path.join(self.root, "queue", "video", "media"))
        for name in ("a-short.mp4", "b-teaser.mp4", "c-short.mp4", "d-short.mp4"):
            with open(os.path.join(self.root, "queue", "video", "media", name), "wb") as f:
                f.write(b"\x00" * 1024)

    def tearDown(self):
        shutil.rmtree(self.root)

    def validate(self, env):
        return vq.validate_envelope(env, root=self.root, today=TODAY)

    def test_slot_validation(self):
        for over, needle in (({"slot_utc": "25:00"}, "slot_utc"),
                             ({"slot_utc": "7am"}, "slot_utc")):
            _i, errs, _w = self.validate(envelope([yt_item(**over)]))
            self.assertTrue(any(needle in e for e in errs), (over, errs))
        _i, errs, _w = self.validate(envelope([li_item(slot_utc="12:00")]))
        self.assertTrue(any("YouTube-only" in e for e in errs))
        dup = [yt_item(slot_utc="12:00"),
               yt_item(file="queue/video/media/c-short.mp4", slot_utc="12:00")]
        _i, errs, _w = self.validate(envelope(dup))
        self.assertTrue(any("duplicates platform+slot_utc" in e for e in errs))

    def test_due_items(self):
        items = [yt_item(slot_utc="12:00"), yt_item(slot_utc="22:00"), yt_item()]
        at = lambda h: dt.datetime(2026, 12, 22, h, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(len(vq.due_items(items, now=at(6))), 1)   # no-slot only
        self.assertEqual(len(vq.due_items(items, now=at(12))), 2)
        self.assertEqual(len(vq.due_items(items, now=at(23))), 3)

    def test_multi_item_envelope_validates(self):
        items = [yt_item(slot_utc="12:00"),
                 yt_item(file="queue/video/media/c-short.mp4", slot_utc="17:00"),
                 yt_item(file="queue/video/media/d-short.mp4", slot_utc="22:00"),
                 li_item()]
        got, errs, _w = self.validate(envelope(items))
        self.assertEqual(errs, [])
        self.assertEqual(len(got), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
