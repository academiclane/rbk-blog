# Follower and content playbook (2026-12-30)

Sanitized operating rules from the LinkedIn / YouTube / Pinterest audit.
No prices, no sales or view figures, no client names.

## The four buyers, every channel, every week

1. Supplier with an ESG questionnaire deadline (VSME / EcoVadis / bank).
2. CBAM importer (scope, tonnes, declarant status, supplier data, records).
3. Contractor who must win HSE prequalification and defend a P6 schedule.
4. Company that must stay ISO audit-ready between surveillance visits.

Balance rule: no buyer takes more than a third of any channel's week.
GIS supports these buyers; it does not lead a week. Off-brand products
get no new promotion.

## Hooks and titles

- Search phrase first, then the pain: "CBAM Net Mass: Count Tonnes the
  Way Customs Does", "Negative Float in P6: Read It, Do Not Hide It".
- First line / first frame names the buyer and the deadline or approval
  at stake. A hook that could belong to any consultant belongs to none.
- Distinct script every time. The same script in a new visual style is
  a repeat, not a new post.

## Tease, do not explain (owner direction, 2026-12-30)

Off-site content must not explain everything: a post that answers in full
gives the reader no reason to visit. Every LinkedIn post, pin and Short
names the buyer and the deadline or approval at stake, gives a partial
answer only (two of five checks, one worked step, or one mistake and its
fix), says plainly what the rest covers, and links to one specific
destination: the matching persona checklist page, the matching article, or
the matching template page. The blog and persona pages are the destination
and answer fully, with the complete checklist or worked example the post
withheld; the withheld material must really be there. No clickbait, no
false urgency, no invented numbers or results: the open loop is honest or
it does not ship.

Before / after, by platform:

- LinkedIn. Before: opener, the full method in short points, link at the
  end. After: opener naming buyer and deadline, two checks or one worked
  step, one line naming what the full guide or checklist adds (the
  remaining checks, the worked example), that link, one genuine question.
- Pinterest. Before: a pin listing every step of the method. After: two or
  three checks on the pin, the last card pointing to the full list, and a
  description that names who it helps, what is shown, and that the complete
  checklist or template is on the linked page.
- Shorts. Before: hook, three checks, checklist link. After: hook, two
  checks shown, description naming what the free checklist adds beyond the
  video, its tagged link, one genuine question, AI disclosure. The spoken
  ending stays verbatim: "Visit the website, and follow for more."

## Link tagging and outbound measurement

Every social link carries `utm_source`, `utm_medium` and `utm_content`
naming the item, so visits are attributable per post, pin and video:
LinkedIn text `linkedin` / `post` / article slug or template key, LinkedIn
video `linkedin` / `video` / item slug, YouTube `youtube` / `short` / item
slug, Pinterest `pinterest` / `pin` / pin id (already in the RSS feeds).
Email links stay clean: no visible tracking parameters in email, ever.

Measurement uses the site's existing cookieless counter (no new service):
page hits carry the utm_source and the utm_content variant, and clicks
from the site to the shops are recorded as outbound hits. The weekly
review reads, per channel and per item: outbound visits (hits by
utm_source and utm_content), shop-bound outbound clicks, checklist-page
visits, enquiries and sales. Judge the tease format on outbound visits
and shop-bound clicks per item against older full-explainer items, not on
views alone. Generator logs record the destination and utm_content of
each LinkedIn post and pin so items can be matched to their visits.

## Calls to action (exactly one primary, every item)

- Free checklist matched to the buyer, or the matching template, or
  "Follow for one practical ESG, CBAM, HSE/P6 or ISO check every day."
- LinkedIn and Shorts descriptions close with one genuine practitioner
  question. Never engagement bait: no asks for likes, tags, shares or
  keyword comments.
- Video ending stays verbatim: "Visit the website, and follow for more."
  AI voiceover disclosure on every video item.

## Timing

- YouTube Shorts: 07:00 / 12:00 / 17:00 / 20:00 ET (12:00 / 17:00 /
  22:00 / 01:00 UTC in winter), one buyer per slot, buyer order rotates
  daily so no buyer owns a weak slot.
- LinkedIn video Mon/Wed/Fri is additive only; text posts never stop.
- Pinterest RSS is read on Pinterest's schedule, so release timing is
  not a lever. Title, board fit and landing-page match are.

## Pinterest

- Search-phrase titles, one idea per pin, two or three checks shown and
  the rest on the linked page, description naming who it helps and what
  the full checklist or template adds, link to that template or persona
  checklist page.
- Four buyer boards, rotated evenly. Volume without board/landing fit
  cannibalizes itself; fewer, matched pins beat daily variations of
  every product.

## January 2027 Shorts

Staged plan: `queue/video/held/january-2027-staged-plan.json`
(2027-01-01..07, 4 Shorts/day, one per buyer per day, LinkedIn video
Jan 1/4/6). It is an example envelope, so consumers always skip it.
Promote a day to `queue/video/<date>.json` only when that day's media
exists under `queue/video/media/` and caption zero-overlap QA passes.
