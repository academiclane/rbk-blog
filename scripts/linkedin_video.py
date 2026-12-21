#!/usr/bin/env python3
"""Post queued videos natively to Rasool's personal LinkedIn profile.

Native upload (autoplays muted in-feed) rather than a YouTube link card;
the YouTube long-video link rides in the commentary text. Queue-driven:
Muse prepares ``queue/video/<UTC-date>.json`` (see queue/video/README.md);
this script validates it through ``scripts/video_queue.py`` and posts only
the ``platform: "linkedin"`` items. Missing/stale/invalid queue fails
closed (nothing published, exit 0). No language model runs here.

Reuses ``api()`` / ``person_urn()`` / ``little()`` from
``scripts/linkedin_post.py`` (same LINKEDIN_TOKEN, w_member_social).
Flow: ``POST /rest/videos?action=initializeUpload`` -> PUT each instructed
part (4 MB ranges) collecting ETags -> ``finalizeUpload`` -> poll until the
video is AVAILABLE -> ``POST /rest/posts`` with ``content.media.id`` set to
the video URN, commentary little-escaped, PUBLIC.

Idempotency: the video URN is recorded in ``data/video_log.json`` as soon
as the upload finalizes, so a crash before the post resumes at the post
step instead of re-uploading; the post id then marks the item done. A
per-platform consumed marker makes reruns no-ops.
``VIDEO_DRY_RUN=1`` validates and reports; no network, no writes.
Note: the Posts API exposes no AI-content label field, so disclosure rides
on the queue's contains_synthetic_media gate plus the burned-in captions;
add the in-app AI label manually if LinkedIn offers it on the post.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video_queue as vq  # noqa: E402
from linkedin_post import TOKEN, api, little, person_urn  # noqa: E402

ROOT = vq.ROOT
VIDEOS = "https://api.linkedin.com/rest/videos"
POSTS = "https://api.linkedin.com/rest/posts"


def build_initialize_body(owner_urn, size_bytes, with_thumbnail=False):
    """Pure: /rest/videos?action=initializeUpload request body."""
    return {"initializeUploadRequest": {"owner": owner_urn,
                                        "fileSizeBytes": size_bytes,
                                        "uploadCaptions": False,
                                        "uploadThumbnail": bool(with_thumbnail)}}


def build_finalize_body(video_urn, upload_token, part_ids):
    """Pure: /rest/videos?action=finalizeUpload request body."""
    return {"finalizeUploadRequest": {"video": video_urn,
                                      "uploadToken": upload_token or "",
                                      "uploadedPartIds": list(part_ids)}}


def build_post_body(author_urn, video_urn, item):
    """Pure: /rest/posts body carrying the native video, PUBLIC."""
    return {"author": author_urn,
            "commentary": little(vq.item_text(item)),
            "visibility": "PUBLIC",
            "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [],
                             "thirdPartyDistributionChannels": []},
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
            "content": {"media": {"id": video_urn,
                                  "title": item["title"].strip()[:200]}}}


def _put_part(url, data, content_type="application/octet-stream"):
    req = urllib.request.Request(url, data=data, method="PUT", headers={
        "Authorization": f"Bearer {TOKEN}", "Content-Type": content_type})
    with urllib.request.urlopen(req, timeout=600) as r:
        return (r.headers.get("ETag") or r.headers.get("etag") or "").strip().strip('"')


def upload_video(owner_urn, item, path):
    """initializeUpload -> part PUTs -> finalizeUpload. Returns video URN."""
    size = os.path.getsize(path)
    st, js, _ = api("POST", f"{VIDEOS}?action=initializeUpload",
                    build_initialize_body(owner_urn, size, bool(item.get("thumbnail"))))
    if st != 200 or "value" not in js:
        sys.exit(f"video initializeUpload failed ({st}): {js}")
    value = js["value"]
    video_urn = value.get("video")
    instructions = value.get("uploadInstructions") or []
    if not video_urn or not instructions:
        sys.exit(f"video initializeUpload returned no video/instructions: {js}")
    part_ids = []
    with open(path, "rb") as f:
        for ins in instructions:
            first, last = int(ins["firstByte"]), int(ins["lastByte"])
            f.seek(first)
            data = f.read(last - first + 1)
            try:
                etag = _put_part(ins["uploadUrl"], data)
            except urllib.error.HTTPError as e:
                sys.exit(f"video part upload failed ({e.code}) at bytes {first}-{last}")
            if not etag:
                sys.exit(f"video part upload at bytes {first}-{last} returned no ETag")
            part_ids.append(etag)
    thumb_url = value.get("thumbnailUploadUrl")
    if item.get("thumbnail") and thumb_url:
        thumb = os.path.join(ROOT, item["thumbnail"])
        ctype = "image/png" if thumb.lower().endswith(".png") else "image/jpeg"
        try:
            _put_part(thumb_url, open(thumb, "rb").read(), ctype)
        except Exception as e:  # thumbnail is cosmetic; never lose the video
            print(f"::warning::LinkedIn thumbnail upload failed: {e}")
    st, js, _ = api("POST", f"{VIDEOS}?action=finalizeUpload",
                    build_finalize_body(video_urn, value.get("uploadToken"), part_ids))
    if st not in (200, 201, 204):
        sys.exit(f"video finalizeUpload failed ({st}): {js}")
    return video_urn


def wait_available(video_urn):
    """Poll GET /rest/videos/{urn} until AVAILABLE (processing can take minutes)."""
    tries = int(os.environ.get("LINKEDIN_VIDEO_POLL_TRIES", "60"))
    delay = float(os.environ.get("LINKEDIN_VIDEO_POLL_SECONDS", "10"))
    url = f"{VIDEOS}/{urllib.parse.quote(video_urn, safe='')}"
    for _ in range(tries):
        st, js, _ = api("GET", url)
        status = (js.get("status") or (js.get("value") or {}).get("status") or "").upper()
        if status == "AVAILABLE":
            return True
        if status in ("PROCESSING_FAILED", "FAILED"):
            sys.exit(f"LinkedIn video processing failed for {video_urn}: {js}")
        time.sleep(delay)
    sys.exit(f"LinkedIn video {video_urn} still not AVAILABLE after polling; "
             "the URN is in data/video_log.json, a rerun resumes at the post step")


def main(argv=None):
    day = vq.today_utc()
    env, items, errs, warns, digest = vq.load_queue()
    for w in warns:
        print("warning:", w)
    if errs:
        return vq.fail_closed("linkedin", "; ".join(errs))
    mine, skip = vq.platform_items(env, items, "linkedin", day=day)
    if skip:
        print(f"linkedin video: {skip}")
        return 0
    log = vq.load_log()
    pending = [i for i in mine if not vq.already_done(log, vq.item_key(env, i))]
    for item in mine:
        if item not in pending:
            print(f"already posted, skipping: {item['file']}")
    if vq.dry_run():
        for item in pending:
            print(f"DRY RUN linkedin: would post {item['file']} "
                  f"({item['kind']}, style {item['style']}, PUBLIC) "
                  f"title={item['title']!r}")
        print(f"linkedin video DRY RUN: {len(pending)} pending, nothing posted, no writes")
        return 0
    if not pending:
        vq.write_marker(ROOT, day, "linkedin", env, digest)
        print("linkedin video: all items already in log; marker written")
        return 0
    if not TOKEN:
        print("LINKEDIN_TOKEN not set; LinkedIn video posting is waiting to be connected.")
        return 0
    urn = person_urn()
    for item in pending:
        key = vq.item_key(env, item)
        entry = dict(log.get("items", {}).get(key) or {})
        video_urn = entry.get("video_urn")
        if not video_urn:
            video_urn = upload_video(urn, item, vq.resolve_media(ROOT, item["file"], item.get("sha256")))
            entry.update({"platform": "linkedin", "file": item["file"],
                          "title": item["title"], "kind": item["kind"],
                          "style": item["style"], "video_urn": video_urn})
            vq.record(log, key, entry)
            vq.save_log(log)  # record before posting: never re-upload
            print(f"uploaded {item['file']} -> {video_urn}")
        else:
            print(f"resuming with already-uploaded {video_urn} for {item['file']}")
        wait_available(video_urn)
        st, js, hd = api("POST", POSTS, build_post_body(urn, video_urn, item))
        if st not in (200, 201):
            sys.exit(f"LinkedIn video post failed ({st}): {js}")
        post_id = hd.get("x-restli-id") or hd.get("X-RestLi-Id") or ""
        entry["post_id"] = post_id
        vq.record(log, key, entry)
        vq.save_log(log)
        print(f"posted LinkedIn video {post_id} ({item['kind']}, style {item['style']})")
    vq.write_marker(ROOT, day, "linkedin", env, digest)
    print(f"linkedin video: done, {len(pending)} posted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
