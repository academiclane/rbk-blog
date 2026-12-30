# Content-review queue (Muse-operated)

Muse writes one queue file per day here, named by **UTC date**:
`queue/content-review/<YYYY-MM-DD>.json`. The Content review workflow
(started ~19:00 UTC by Tick) validates and applies it to
`strategy_public.md`, optionally refreshes one article at least 10 days old,
and appends up to 3 topics to `topics.md`. A consumed marker is written to
`consumed/<YYYY-MM-DD>.json` so a rerun the same day is a no-op.

No language model runs in GitHub Actions for this workflow and there is no
fallback: a missing, stale or invalid queue fails closed — a warning is
logged and no files change.

This repository is public. Queue files contain guidance only: never numbers,
visitor/sales figures, prices, or names of people or companies.

## Format

```json
{
  "schema_version": 1,
  "idempotency_key": "content-review-2026-12-20-v1",
  "valid_for": "2026-12-20",
  "created_at": "2026-12-20T17:30:00Z",
  "payload": {
    "strategy_md": "# Content strategy (updated by the daily review)\nUpdated: 2026-12-20\n\nGuidance only, under 2000 characters, no numbers or prices.",
    "refresh": [],
    "new_topics": ["Example topic title here | ghg"]
  }
}
```

Rules enforced by `scripts/content_review.py`:

- `valid_for` must equal the runner's current UTC date; prepare the queue
  the evening before or the same day, well before 19:00 UTC.
- `strategy_md`: under 2000 characters, exact header line, second line
  `Updated: <UTC-date>`. Lines leaking figures are stripped before writing.
  It must keep the tease-don't-explain direction (partial answer off-site,
  full answer on the linked persona/article/template page, tagged social
  links, clean email links); a queue that drops it reverts every generator
  that reads `strategy_public.md` the night it is consumed.
- `refresh`: a **list** of 0 or 1 objects `{slug, title, description}`;
  slug must exist in `content/posts`, post at least 10 days old,
  title ≤ 60 chars, description ≤ 155 chars, no prices.
- `new_topics`: list of at most 3 lines `Topic title | productkey`
  (productkey: ghg, vsme, dcma, hse, iso, bundle), not already in
  `topics.md`.

The example above is illustrative only and lives in this README; never
commit a dated example queue that could be consumed.
