#!/usr/bin/env python3
"""Upload queued videos to the RBK YouTube channel (@rasoolbuxkhosophd).

Queue-driven like content review: Muse prepares
``queue/video/<UTC-date>.json`` (see queue/video/README.md); this script
validates it through ``scripts/video_queue.py`` and uploads only the
``platform: "youtube"`` items. Missing/stale/invalid queue fails closed
(nothing published, exit 0). No language model runs here.

Auth: OAuth refresh token in env — ``GSC_CLIENT_ID``, ``GSC_CLIENT_SECRET``,
``YT_REFRESH_TOKEN`` (same secrets as .github/workflows/yt-check.yml). Values
are never printed. Before any upload the token's channel handle must equal
``@rasoolbuxkhosophd`` (override: ``YT_EXPECTED_HANDLE``); a mismatch aborts
loudly (exit 1) because the channel and the Google Cloud project sit under
different Google accounts and a wrong-account token must never publish.

Upload: resumable ``videos.insert`` (init session, chunked PUT), explicit
``privacyStatus`` from the queue (never defaulted — omitted now means
public), ``containsSyntheticMedia: true``, ``selfDeclaredMadeForKids:
false``. Optional custom thumbnail and SRT captions; captions need the
``youtube.force-ssl`` scope, so a 403 there only warns — the video itself
is already up and recorded in ``data/video_log.json``.

``--check`` is read-only: refresh, print granted scopes and channel.
``VIDEO_DRY_RUN=1`` validates and reports; no network, no writes.
Stdlib only (urllib), like the other scripts.
"""
import json, mimetypes, os, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video_queue as vq  # noqa: E402

ROOT = vq.ROOT
EXPECTED_HANDLE = os.environ.get("YT_EXPECTED_HANDLE", "@rasoolbuxkhosophd").strip().lower()
CHUNK = 8 * 1024 * 1024  # multiple of 256 KB, per resumable-upload rules
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_API = "https://www.googleapis.com/upload/youtube/v3"


def build_video_metadata(item):
    """Pure: queue item -> videos.insert request body. Privacy is explicit."""
    status = {"privacyStatus": item["privacy"],
              "containsSyntheticMedia": True,
              "selfDeclaredMadeForKids": False}
    if item.get("publish_at"):
        status["publishAt"] = item["publish_at"]
    return {"snippet": {"title": item["title"].strip(),
                        "description": (item.get("description") or "").strip(),
                        "tags": list(item.get("tags") or []),
                        "categoryId": "27",  # Education
                        "defaultLanguage": "en",
                        "defaultAudioLanguage": "en"},
            "status": status}


def build_captions_metadata(video_id, language="en", name="English"):
    """Pure: captions.insert snippet."""
    return {"snippet": {"videoId": video_id, "language": language,
                        "name": name, "isDraft": False}}


def credentials():
    vals = tuple(os.environ.get(k, "").strip()
                 for k in ("GSC_CLIENT_ID", "GSC_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    return vals if all(vals) else None


def refresh_access_token(creds):
    """Exchange the refresh token; return (access_token, scopes). Never logs secrets."""
    cid, csec, rtok = creds
    data = urllib.parse.urlencode(
        {"client_id": cid, "client_secret": csec, "refresh_token": rtok,
         "grant_type": "refresh_token"}).encode()
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            js = json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        sys.exit(f"YouTube token refresh failed ({e.code}): {detail}")
    if not js.get("access_token"):
        sys.exit("YouTube token refresh returned no access_token "
                 f"(error: {js.get('error', 'unknown')})")
    return js["access_token"], (js.get("scope") or "").split()


def api_json(token, method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def channel(token):
    st, js = api_json(token, "GET", f"{API}/channels?part=snippet,statistics&mine=true")
    if st != 200:
        sys.exit(f"channels?mine=true failed ({st}): "
                 f"{(js.get('error') or {}).get('message', js)}")
    items = js.get("items") or []
    if not items:
        sys.exit("NO CHANNEL on this account: YT_REFRESH_TOKEN was minted with a "
                 "Google account that has no YouTube channel; re-mint it selecting "
                 "the channel account. Nothing uploaded.")
    c = items[0]
    return {"id": c["id"], "title": c["snippet"].get("title", ""),
            "handle": (c["snippet"].get("customUrl") or "").lower(),
            "videos": (c.get("statistics") or {}).get("videoCount")}


def verify_channel(token):
    ch = channel(token)
    if ch["handle"] != EXPECTED_HANDLE:
        sys.exit(f"channel handle {ch['handle']!r} != expected {EXPECTED_HANDLE!r}; "
                 "aborting before any upload.")
    return ch


def resumable_upload(token, item, path):
    """videos.insert via a resumable session; returns the new video id."""
    size = os.path.getsize(path)
    body = json.dumps(build_video_metadata(item)).encode()
    req = urllib.request.Request(
        f"{UPLOAD_API}/videos?uploadType=resumable&part=snippet,status",
        data=body, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4",
                 "X-Upload-Content-Length": str(size)})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            session = r.headers.get("Location")
    except urllib.error.HTTPError as e:
        sys.exit(f"resumable session init failed ({e.code}): "
                 f"{e.read().decode(errors='replace')[:500]}")
    if not session:
        sys.exit("resumable session init returned no Location header")

    offset = 0
    with open(path, "rb") as f:
        while offset < size:
            f.seek(offset)
            chunk = f.read(min(CHUNK, size - offset))
            end = offset + len(chunk) - 1
            req = urllib.request.Request(session, data=chunk, method="PUT", headers={
                "Content-Type": "video/mp4",
                "Content-Range": f"bytes {offset}-{end}/{size}"})
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    if r.status in (200, 201):
                        return json.loads(r.read().decode() or "{}")["id"]
                    offset = end + 1
            except urllib.error.HTTPError as e:
                if e.code == 308:  # Resume Incomplete: trust the Range header
                    rng = e.headers.get("Range") or ""
                    offset = int(rng.rsplit("-", 1)[1]) + 1 if "-" in rng else end + 1
                    continue
                if e.code in (500, 502, 503, 504):
                    time.sleep(5)
                    offset = _session_offset(session, size, offset)
                    continue
                sys.exit(f"video upload chunk failed ({e.code}): "
                         f"{e.read().decode(errors='replace')[:500]}")
            except urllib.error.URLError:
                time.sleep(5)
                offset = _session_offset(session, size, offset)
    sys.exit("video upload ended without a video id")


def _session_offset(session, size, fallback):
    """Ask the session how many bytes it holds (empty PUT, bytes */size)."""
    req = urllib.request.Request(session, data=b"", method="PUT", headers={
        "Content-Range": f"bytes */{size}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            if r.status in (200, 201):
                sys.exit("upload session already complete but id was lost; "
                         "check the channel before re-queueing (idempotency log "
                         "has no video_id for this item)")
    except urllib.error.HTTPError as e:
        rng = e.headers.get("Range") or ""
        if e.code == 308 and "-" in rng:
            return int(rng.rsplit("-", 1)[1]) + 1
    return fallback


def set_thumbnail(token, video_id, path):
    ctype = mimetypes.guess_type(path)[0] or "image/jpeg"
    req = urllib.request.Request(
        f"{UPLOAD_API}/thumbnails/set?videoId={urllib.parse.quote(video_id)}",
        data=open(path, "rb").read(), method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status in (200, 201)
    except urllib.error.HTTPError as e:
        print(f"::warning::thumbnail set failed ({e.code}) for {video_id}; video is up")
        return False


def insert_captions(token, video_id, srt_path):
    """captions.insert (multipart). Needs youtube.force-ssl; 403 only warns."""
    boundary = "rbk-captions-boundary"
    meta = json.dumps(build_captions_metadata(video_id)).encode()
    srt = open(srt_path, "rb").read()
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()
            + meta
            + f"\r\n--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n".encode()
            + srt + f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        f"{UPLOAD_API}/captions?uploadType=multipart&part=snippet",
        data=body, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": f"multipart/related; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status in (200, 201)
    except urllib.error.HTTPError as e:
        hint = (" (captions need the youtube.force-ssl scope; burned-in captions "
                "still show)") if e.code == 403 else ""
        print(f"::warning::captions insert failed ({e.code}) for {video_id}{hint}; video is up")
        return False


def check():
    creds = credentials()
    if not creds:
        print("GSC_CLIENT_ID/GSC_CLIENT_SECRET/YT_REFRESH_TOKEN not all set; "
              "YouTube upload is waiting to be connected.")
        return 0
    token, scopes = refresh_access_token(creds)
    print("scopes:", " ".join(scopes) or "(none reported)")
    if not any(s.endswith("/youtube.upload") or s.endswith("/youtube") for s in scopes):
        print("::warning::no youtube.upload scope; uploads will fail until the "
              "refresh token is re-minted with that scope")
    if not any(s.endswith("/youtube.force-ssl") for s in scopes):
        print("note: no youtube.force-ssl scope; SRT caption upload will warn and skip")
    ch = channel(token)
    print(f"CHANNEL: {ch['title']} | id {ch['id']} | handle {ch['handle']} "
          f"| videos {ch['videos']}")
    if ch["handle"] != EXPECTED_HANDLE:
        print(f"::warning::handle != expected {EXPECTED_HANDLE}; uploads would abort")
        return 1
    return 0


def _run_day(day, log, token_holder):
    """Upload due pending YouTube items for one UTC day.

    Returns (uploaded_count, future_count, fatal). Marker is written only
    when no future-slot items remain for that day. token_holder is a list
    [token_or_None] so auth happens once, only when something is due.
    """
    env, items, errs, warns, digest = vq.load_queue(day=day)
    for w in warns:
        print("warning:", w)
    if errs:
        # Missing queue on a catch-up day is normal; invalid fails closed.
        if any(e.startswith("missing queue file") for e in errs):
            print(f"youtube video: no queue for {day}, nothing to do")
            return 0, 0, False
        vq.fail_closed("youtube", "; ".join(errs))
        return 0, 0, True
    mine, skip = vq.platform_items(env, items, "youtube", day=day)
    if skip:
        print(f"youtube video ({day}): {skip}")
        return 0, 0, False
    pending_all = [i for i in mine if not vq.already_done(log, vq.item_key(env, i))]
    for item in mine:
        if item not in pending_all:
            print(f"already uploaded, skipping: {item['file']}")
    # Yesterday's leftovers are all due (catch-up past midnight); today's
    # items wait for their slot_utc.
    if day < vq.today_utc():
        pending = pending_all
    else:
        pending = vq.due_items(pending_all)
    future = [i for i in pending_all if i not in pending]
    if vq.dry_run():
        for item in pending:
            print(f"DRY RUN youtube: would upload {item['file']} "
                  f"({item['kind']}, style {item['style']}, privacy={item['privacy']}, "
                  f"slot_utc={item.get('slot_utc') or 'immediate'}) "
                  f"title={item['title']!r}")
        for item in future:
            print(f"DRY RUN youtube: waiting for slot {item['slot_utc']} UTC: "
                  f"{item['file']} title={item['title']!r}")
        print(f"youtube video DRY RUN ({day}): {len(pending)} due, "
              f"{len(future)} waiting, nothing uploaded, no writes")
        return 0, len(future), False
    if not pending_all:
        vq.write_marker(ROOT, day, "youtube", env, digest)
        print(f"youtube video ({day}): all items already in log; marker written")
        return 0, 0, False
    if not pending:
        print(f"youtube video ({day}): {len(future)} item(s) waiting for later slots")
        return 0, len(future), False
    if token_holder[0] is None:
        creds = credentials()
        if not creds:
            print("GSC_CLIENT_ID/GSC_CLIENT_SECRET/YT_REFRESH_TOKEN not all set; "
                  "YouTube upload is waiting to be connected.")
            return 0, len(future), True
        token, _scopes = refresh_access_token(creds)
        ch = verify_channel(token)
        print(f"uploading to {ch['title']} ({ch['handle']})")
        token_holder[0] = token
    token = token_holder[0]
    for item in pending:
        key = vq.item_key(env, item)
        video_id = resumable_upload(token, item, vq.resolve_media(ROOT, item["file"]))
        entry = {"platform": "youtube", "file": item["file"], "title": item["title"],
                 "kind": item["kind"], "style": item["style"],
                 "privacy": item["privacy"], "video_id": video_id,
                 "url": f"https://youtu.be/{video_id}"}
        vq.record(log, key, entry)
        vq.save_log(log)  # record before optional extras: never re-upload
        print(f"uploaded {item['file']} -> {entry['url']} ({item['privacy']})")
        if item.get("thumbnail"):
            entry["thumbnail_set"] = set_thumbnail(
                token, video_id, os.path.join(ROOT, item["thumbnail"]))
            vq.record(log, key, entry); vq.save_log(log)
        if item.get("captions_srt"):
            entry["captions_inserted"] = insert_captions(
                token, video_id, os.path.join(ROOT, item["captions_srt"]))
            vq.record(log, key, entry); vq.save_log(log)
    if future:
        print(f"youtube video ({day}): {len(pending)} uploaded, "
              f"{len(future)} item(s) waiting for later slots")
    else:
        vq.write_marker(ROOT, day, "youtube", env, digest)
        print(f"youtube video ({day}): done, {len(pending)} uploaded")
    return len(pending), len(future), False


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        return check()
    import datetime as _dt
    today = vq.today_utc()
    log = vq.load_log()
    token_holder = [None]
    # Yesterday catch-up first (a late slot delayed past midnight), then today.
    _run_day(today - _dt.timedelta(days=1), log, token_holder)
    uploaded, _future, _fatal = _run_day(today, log, token_holder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
