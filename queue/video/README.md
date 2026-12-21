# Video queue (Muse-operated)

Muse prepares one queue file per publishing day, named by **UTC date**:
`queue/video/<YYYY-MM-DD>.json`, with the day's media under
`queue/video/media/` (or already-committed files under `content/`).
Media may ship as `<name>.mp4.b64` (base64 text, because the GitHub App
push path is text-only), or split as `<name>.mp4.b64.part01`, `.part02`, …
when a single push would exceed the App request-size limit (variation C,
2026-12-21); consumers concatenate the parts in order, decode to
`<name>.mp4` and verify the MP4 header before uploading. Split parts must
be contiguous from `part01` or the media is refused.
`scripts/youtube_upload.py` consumes the `youtube` items and
`scripts/linkedin_video.py` the `linkedin` items; both validate through
`scripts/video_queue.py` first. No language model runs in GitHub Actions
for these workflows and there is no fallback: a missing, stale or invalid
queue fails closed — a warning is logged and nothing is published.

Rotation (owner-approved 2026-12-21): styles **A/B/C** rotate across
shorts/teasers; LinkedIn gets the native upload, YouTube the Short the
next day, and twice-weekly ≥10-minute long videos go to YouTube with a
LinkedIn teaser whose commentary links the full video. Nothing here
publishes until the workflows in `docs/video-workflows/` are copied into
`.github/workflows/` by the owner and a queue file for that UTC date
exists.

This repository is public. Queue files contain publishable copy only:
never prices, sales/view figures, or client names.

## Format

Envelope: `{schema_version, idempotency_key, valid_for, created_at,
payload:{items:[...]}}`. See `example.json` in this folder — it is marked
`"example": true` with a far-future `valid_for`, and consumers always skip
example envelopes, so it can never be published by accident.

Each item:

| field | rules |
|---|---|
| `platform` | `youtube` or `linkedin` |
| `style` | `A`, `B` or `C` (rotation) |
| `kind` | `short`, `long` or `teaser` |
| `file` | `.mp4` under `queue/video/media/` or `content/`; must exist; ≤500 MB for LinkedIn |
| `title` | required; YouTube ≤100 chars (shorts/teasers warn over 60) |
| `description` | required for YouTube (≤5000 chars) |
| `commentary` | required for LinkedIn (≤3000 chars); put the YouTube long-video link here on teaser days |
| `tags` | optional list, ≤15 strings |
| `privacy` | **required, explicit**: `public` / `unlisted` / `private`. Never defaulted — an omitted YouTube privacy now means public. LinkedIn items must be `public` (the API posts PUBLIC) |
| `contains_synthetic_media` | must be exactly `true` — AI voiceover is always disclosed |
| `captions_srt` | optional `.srt` under the same folders (YouTube insert needs the `youtube.force-ssl` scope; without it the upload warns and continues) |
| `thumbnail` | optional `.jpg`/`.png`; YouTube ≤2 MB |
| `publish_at` | optional, YouTube only, ISO 8601, requires `privacy: "private"` |
| `sha256` | optional, 64 lowercase hex: digest of the decoded `.mp4`; consumers verify after reassembling `.b64` parts and refuse on mismatch (long videos must set it) |

An envelope with `"held": true` is prepared-but-not-approved (owner
spot-check gate, e.g. long videos): consumers always refuse it. On approval,
remove the flag and ship it as the publishing day's `<YYYY-MM-DD>.json`.

No prices anywhere in title, description, commentary or tags — validation
rejects currency amounts and discount phrasing.

## Idempotency and dry run

Every uploaded item is recorded in `data/video_log.json` under
`<idempotency_key>:<platform>:<file>` the moment its upload finishes
(LinkedIn records the video URN before posting, so a crash resumes at the
post step). Once a platform's items for the day are all done, a marker is
written to `queue/video/consumed/<date>-<platform>.json`; reruns are
no-ops, and a marker for different queue content fails closed.

`VIDEO_DRY_RUN=1 python3 scripts/youtube_upload.py` (or
`linkedin_video.py`) validates and reports what would publish, with no
network calls and no writes. `python3 scripts/video_queue.py --platform
youtube` just validates today's queue. `python3 scripts/youtube_upload.py
--check` is read-only: it prints the token's scopes and channel and
verifies the handle is `@rasoolbuxkhosophd` before any upload is allowed.
