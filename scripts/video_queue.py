#!/usr/bin/env python3
"""Shared validation for the Muse-operated video queue.

Muse prepares one queue file per publishing day:
``queue/video/<UTC-date>.json`` with envelope
``{schema_version, idempotency_key, valid_for, created_at, payload:{items:[...]}}``.
``scripts/youtube_upload.py`` and ``scripts/linkedin_video.py`` consume only
their own platform's items from that file. This module is the single strict
gate both consumers share: any error means fail closed (publish nothing).

Rules that matter (see queue/video/README.md):
- ``privacy`` is required and explicit on every item. Since 2026-11-02 an
  omitted YouTube ``privacyStatus`` defaults to *public*, so omission is an
  error here, never a default.
- ``contains_synthetic_media`` must be exactly ``true`` (AI voiceover
  disclosure; we always disclose).
- No prices anywhere in title / description / commentary / tags.
- Media files must live under ``queue/video/media/`` or ``content/``, be
  ``.mp4``, exist, and fit the platform size cap.
- An envelope with ``"example": true`` is documentation only and is always
  skipped by consumers.
- Idempotency: every uploaded item is recorded in ``data/video_log.json``
  under a stable key, and a per-platform consumed marker is written to
  ``queue/video/consumed/<date>-<platform>.json`` once that platform's items
  are all done. Reruns are no-ops.
- ``VIDEO_DRY_RUN=1`` validates and reports, writes nothing, calls no API.

Stdlib only, like the other scripts in this repo.
"""
import base64, datetime as dt, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE_DIR = os.path.join(ROOT, "queue", "video")
LOG = os.path.join(ROOT, "data", "video_log.json")

PLATFORMS = ("youtube", "linkedin")
STYLES = ("A", "B", "C")
KINDS = ("short", "long", "teaser")
PRIVACIES = ("public", "unlisted", "private")
# YouTube accepts up to 256 GB; LinkedIn native video is capped at 500 MB.
SIZE_CAPS = {"youtube": 256 * 1024 ** 3, "linkedin": 500 * 1024 * 1024}
THUMBNAIL_CAP = 2 * 1024 * 1024  # YouTube custom thumbnail limit
MEDIA_PREFIXES = ("queue/video/media/", "content/")
ITEM_KEYS = {"platform", "style", "kind", "file", "title", "description",
             "commentary", "tags", "privacy", "contains_synthetic_media",
             "captions_srt", "thumbnail", "publish_at", "sha256"}
PRICE = re.compile(
    r"[€$£]\s?\d|\b\d+(?:[.,]\d+)?\s*(?:eur|usd|gbp|euros?|dollars?|pounds?)\b"
    r"|\b\d+(?:[.,]\d+)?\s*%\s*off\b|\bdiscount(?:ed)?\s+(?:price|code)\b", re.I)


def dry_run():
    return os.environ.get("VIDEO_DRY_RUN") == "1"


def today_utc():
    return dt.datetime.now(dt.timezone.utc).date()


def item_text(item):
    """The publishable text: LinkedIn commentary, else YouTube description."""
    return (item.get("commentary") or item.get("description") or "").strip()


def item_key(env, item):
    """Stable idempotency key for one item within one queue envelope."""
    return f"{env.get('idempotency_key')}:{item.get('platform')}:{item.get('file')}"


def _safe_rel(path):
    return (isinstance(path, str) and path.strip() == path and path
            and not os.path.isabs(path) and ".." not in path.split("/")
            and "\\" not in path)


def _b64_parts(full):
    """Base64 payload files for media at ``full``: ``<file>.b64``, or split
    ``<file>.b64.part01``, ``.part02``, ... when one push would be too large
    for the GitHub App request limit. Returns [] if neither form exists;
    split parts must be contiguous from part01 or the payload is refused."""
    if os.path.isfile(full + ".b64"):
        return [full + ".b64"]
    parts, n = [], 1
    while os.path.isfile(f"{full}.b64.part{n:02d}"):
        parts.append(f"{full}.b64.part{n:02d}")
        n += 1
    # A gap (part03 without part02) would silently truncate the media.
    if os.path.isfile(f"{full}.b64.part{n + 1:02d}"):
        return []
    return parts


def _check_media(root, rel, exts, cap, label, errs, required=True):
    if rel is None:
        if required:
            errs.append(f"{label} is required")
        return
    if not _safe_rel(rel):
        errs.append(f"{label} {rel!r} must be a clean repo-relative path")
        return
    if not rel.startswith(MEDIA_PREFIXES):
        errs.append(f"{label} {rel!r} must live under queue/video/media/ or content/")
        return
    if os.path.splitext(rel)[1].lower() not in exts:
        errs.append(f"{label} {rel!r} must end in {'/'.join(exts)}")
        return
    full = os.path.join(root, rel)
    if not os.path.isfile(full):
        # Media may ship base64-encoded (<file>.b64) because the GitHub App
        # push path is text-only; resolve_media() decodes it before upload.
        parts = _b64_parts(full)
        if parts:
            size = sum(os.path.getsize(p) for p in parts) * 3 // 4
            if size <= 0:
                errs.append(f"{label} {rel!r} is empty")
            elif cap and size > cap:
                errs.append(f"{label} {rel!r} is ~{size} bytes decoded, over the {cap}-byte cap")
            return
        errs.append(f"{label} {rel!r} does not exist")
        return
    size = os.path.getsize(full)
    if size <= 0:
        errs.append(f"{label} {rel!r} is empty")
    elif cap and size > cap:
        errs.append(f"{label} {rel!r} is {size} bytes, over the {cap}-byte cap")


def validate_item(item, root, errs, warns, idx):
    where = f"items[{idx}]"
    if not isinstance(item, dict):
        errs.append(f"{where} must be an object")
        return
    unknown = set(item) - ITEM_KEYS
    if unknown:
        errs.append(f"{where} has unknown keys {sorted(unknown)}")
    platform = item.get("platform")
    if platform not in PLATFORMS:
        errs.append(f"{where}.platform must be one of {PLATFORMS}")
        platform = None
    if item.get("style") not in STYLES:
        errs.append(f"{where}.style must be one of {STYLES} (A/B/C rotation)")
    if item.get("kind") not in KINDS:
        errs.append(f"{where}.kind must be one of {KINDS}")

    # Privacy: required, explicit, never defaulted (omitted = public on YT).
    if "privacy" not in item:
        errs.append(f"{where}.privacy is required and must be explicit "
                    f"(one of {PRIVACIES}); it is never defaulted")
    elif item["privacy"] not in PRIVACIES:
        errs.append(f"{where}.privacy must be one of {PRIVACIES}")
    elif platform == "linkedin" and item["privacy"] != "public":
        errs.append(f"{where}.privacy: LinkedIn native video posts are PUBLIC; "
                    "unlisted/private cannot be honoured, refusing to guess")

    # AI disclosure: always on, no exceptions.
    if item.get("contains_synthetic_media") is not True:
        errs.append(f"{where}.contains_synthetic_media must be exactly true "
                    "(AI voiceover is always disclosed)")

    sha = item.get("sha256")
    if sha is not None and not (isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha)):
        errs.append(f"{where}.sha256 must be 64 lowercase hex chars (decoded media digest)")

    title = item.get("title")
    if not isinstance(title, str) or not title.strip():
        errs.append(f"{where}.title must be a non-empty string")
        title = ""
    elif platform == "youtube" and len(title) > 100:
        errs.append(f"{where}.title is {len(title)} chars; YouTube allows at most 100")
    elif item.get("kind") in ("short", "teaser") and len(title) > 60:
        warns.append(f"{where}.title is {len(title)} chars; shorts should stay <= 60")

    text = item_text(item)
    if platform == "youtube" and not (item.get("description") or "").strip():
        errs.append(f"{where}.description is required for YouTube")
    if platform == "linkedin" and not text:
        errs.append(f"{where}.commentary is required for LinkedIn")
    if platform == "youtube" and len(text) > 5000:
        errs.append(f"{where}.description over YouTube's 5000-char limit")
    if platform == "linkedin" and len(text) > 3000:
        errs.append(f"{where}.commentary over LinkedIn's 3000-char limit")

    tags = item.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
        errs.append(f"{where}.tags must be a list of non-empty strings")
        tags = []
    elif len(tags) > 15:
        errs.append(f"{where}.tags has {len(tags)} entries; at most 15")

    if PRICE.search(" ".join([title, text] + list(tags))):
        errs.append(f"{where} title/description/tags contains a price; prices are never published")

    cap = SIZE_CAPS.get(platform)
    _check_media(root, item.get("file"), (".mp4",), cap, f"{where}.file", errs)
    _check_media(root, item.get("captions_srt"), (".srt",), None,
                 f"{where}.captions_srt", errs, required=False)
    _check_media(root, item.get("thumbnail"), (".jpg", ".jpeg", ".png"),
                 THUMBNAIL_CAP if platform == "youtube" else None,
                 f"{where}.thumbnail", errs, required=False)

    publish_at = item.get("publish_at")
    if publish_at is not None:
        if platform != "youtube":
            errs.append(f"{where}.publish_at is YouTube-only; LinkedIn cannot schedule via this API")
        elif item.get("privacy") != "private":
            errs.append(f"{where}.publish_at requires privacy 'private' (YouTube API rule)")
        else:
            try:
                dt.datetime.fromisoformat(str(publish_at).replace("Z", "+00:00"))
            except ValueError:
                errs.append(f"{where}.publish_at {publish_at!r} is not ISO 8601")


def validate_envelope(env, root=ROOT, today=None):
    """Return (items, errors, warnings). Any error => fail closed.

    ``today`` defaults to the current UTC date; ``valid_for`` must equal it,
    so a stale or future queue is never consumed by accident.
    """
    errs, warns = [], []
    today = today or today_utc()
    if not isinstance(env, dict):
        return [], ["queue is not a JSON object"], warns
    if env.get("example") is True:
        return [], ["example queue: documentation only, consumers must skip it"], warns
    if env.get("held") is True:
        # Owner spot-check gate (e.g. long videos): prepared and validated
        # locally, but consumers must refuse until the owner approves and
        # the flag is removed in a fresh queue file for the publishing day.
        return [], ["held queue: owner approval pending, consumers must skip it"], warns
    if env.get("schema_version") != 1:
        errs.append("schema_version must be 1")
    if not isinstance(env.get("idempotency_key"), str) or not env["idempotency_key"].strip():
        errs.append("idempotency_key missing")
    if env.get("valid_for") != str(today):
        errs.append(f"valid_for {env.get('valid_for')!r} != today (UTC) {today}")
    if not isinstance(env.get("created_at"), str) or not env["created_at"].strip():
        errs.append("created_at missing")
    payload = env.get("payload")
    if not isinstance(payload, dict):
        return [], errs + ["payload missing or not an object"], warns
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        return [], errs + ["payload.items must be a non-empty list"], warns
    if len(items) > 10:
        errs.append("payload.items has more than 10 entries; refusing a bulk publish")
    seen = set()
    for idx, item in enumerate(items):
        validate_item(item, root, errs, warns, idx)
        if isinstance(item, dict):
            key = (item.get("platform"), item.get("file"))
            if key in seen:
                errs.append(f"items[{idx}] duplicates platform+file {key}")
            seen.add(key)
    return items, errs, warns


def queue_path(root, day):
    return os.path.join(root, "queue", "video", f"{day}.json")


def marker_path(root, day, platform):
    return os.path.join(root, "queue", "video", "consumed", f"{day}-{platform}.json")


def load_queue(root=ROOT, day=None):
    """Load today's envelope. Return (env, items, errors, warnings, digest).

    Missing/invalid/example queues come back as errors: consumers fail closed
    (publish nothing) and exit 0, exactly like the content-review queue.
    """
    day = day or today_utc()
    path = queue_path(root, day)
    if not os.path.exists(path):
        return None, [], [f"missing queue file queue/video/{day}.json"], [], ""
    raw = open(path, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        env = json.loads(raw.decode("utf-8"))
    except Exception as e:
        return None, [], [f"queue is not valid JSON: {e}"], [], digest
    items, errs, warns = validate_envelope(env, root=root, today=day)
    return env, items, errs, warns, digest


def resolve_media(root, rel, sha256=None):
    """Return a real file path for queue media, decoding <rel>.b64 if needed.

    The decoded file is written next to the .b64 (Actions workspace) and its
    MP4 ftyp box is sanity-checked; anything else raises and the consumer
    fails closed rather than uploading garbage.
    """
    full = os.path.join(root, rel)
    if os.path.isfile(full):
        if sha256 and hashlib.sha256(open(full, "rb").read()).hexdigest() != sha256:
            raise ValueError(f"{rel} sha256 mismatch; refusing to upload")
        return full
    parts = _b64_parts(full)
    if not parts:
        raise FileNotFoundError(rel)
    raw = b"".join(open(p, "rb").read() for p in parts)
    # Strict decode: a corrupted/truncated part must fail closed, never
    # silently drop characters and upload a damaged long video.
    try:
        data = base64.b64decode(b"".join(raw.split()), validate=True)
    except Exception as e:
        raise ValueError(f"{rel}.b64 parts do not decode as base64: {e}")
    if sha256 and hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"{rel} sha256 mismatch after decoding "
                         f"{len(parts)} b64 part(s); refusing to upload")
    if len(data) < 12 or data[4:8] != b"ftyp":
        raise ValueError(f"{rel}.b64 did not decode to an MP4 (no ftyp box)")
    with open(full, "wb") as f:
        f.write(data)
    return full


def load_log(root=ROOT):
    try:
        log = json.load(open(os.path.join(root, "data", "video_log.json"), encoding="utf-8"))
        if isinstance(log, dict) and isinstance(log.get("items"), dict):
            return log
    except Exception:
        pass
    return {"items": {}}


def save_log(log, root=ROOT):
    path = os.path.join(root, "data", "video_log.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def record(log, key, entry):
    """Merge one item's outcome into the log (caller persists immediately)."""
    log.setdefault("items", {}).setdefault(key, {}).update(entry)
    return log["items"][key]


def already_done(log, key):
    entry = log.get("items", {}).get(key) or {}
    return bool(entry.get("video_id") or entry.get("post_id"))


def write_marker(root, day, platform, env, digest):
    path = marker_path(root, day, platform)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"platform": platform, "valid_for": str(day),
                   "idempotency_key": env.get("idempotency_key"),
                   "sha256": digest,
                   "consumed_at": dt.datetime.now(dt.timezone.utc).isoformat()},
                  f, indent=1)
        f.write("\n")


def fail_closed(platform, msg):
    print(f"::warning::{platform} video queue not applied: {msg}")
    print(f"{platform} video: FAIL CLOSED, nothing published ({msg})")
    return 0


def platform_items(env, items, platform, root=ROOT, day=None):
    """Gate shared by both consumers.

    Returns (mine, skip_reason). ``mine`` is this platform's validated items;
    when ``skip_reason`` is set the consumer must publish nothing and exit 0.
    A consumed marker for this platform+queue makes a rerun a no-op, while a
    marker for *different* queue content fails closed.
    """
    day = day or today_utc()
    mine = [i for i in items if i.get("platform") == platform]
    if not mine:
        return [], f"no {platform} items in today's queue"
    marker = marker_path(root, day, platform)
    if os.path.exists(marker):
        try:
            done = json.load(open(marker, encoding="utf-8"))
        except Exception:
            done = {}
        if done.get("idempotency_key") == env.get("idempotency_key"):
            return [], f"queue for {day} already consumed for {platform}, no-op"
        return [], f"queue for {day} already consumed for {platform} with different content"
    return mine, None


def main(argv=None):
    """Manual check: validate today's queue without publishing anything."""
    argv = sys.argv[1:] if argv is None else argv
    platform = None
    if "--platform" in argv:
        platform = argv[argv.index("--platform") + 1]
    env, items, errs, warns, _ = load_queue()
    for w in warns:
        print("warning:", w)
    if errs:
        print("video queue INVALID:", "; ".join(errs))
        return 1
    mine = [i for i in items if platform is None or i["platform"] == platform]
    log = load_log()
    for item in mine:
        state = "already uploaded" if already_done(log, item_key(env, item)) else "pending"
        print(f"{item['platform']} style {item['style']} {item['kind']} "
              f"privacy={item['privacy']} {item['file']} [{state}] {item['title']}")
    print(f"video queue OK: {len(mine)} item(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
