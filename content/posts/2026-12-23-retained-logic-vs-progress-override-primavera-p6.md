---
title: Retained Logic vs Progress Override in P6: Which to Use
slug: retained-logic-vs-progress-override-primavera-p6
date: 2026-12-23
description: Retained logic vs progress override in Primavera P6: a worked example, when to use each, and how to fix out-of-sequence progress.
hook: One setting can move your finish date
image: pin_retained-logic-vs-progress-override-primavera-p6.jpg
hero: hero_retained-logic-vs-progress-override-primavera-p6.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
In the choice of **retained logic vs progress override**, use retained logic as your normal setting in Primavera P6. It makes the remaining work of an out-of-sequence activity wait for its unfinished predecessors. Progress override lets that work continue at once, which can show an earlier finish. Use it only when the logic really no longer applies, and first consider correcting the logic itself.

The setting matters only when progress is out of sequence: for example, a successor has started although its Finish-to-Start predecessor is not finished.

## Retained logic vs progress override: a worked example

Take three activities on one calendar, with no constraints and Finish-to-Start links without lag:

- **A, install pipework:** in progress, 4 working days remaining
- **B, pressure test:** successor of A, already started, 3 days remaining
- **C, insulation:** successor of B, not started, 2 days duration

Day 1 is the first working day of the remaining schedule.

**With retained logic:**

- A runs on days 1 to 4
- The rest of B waits for A and runs on days 5 to 7
- C runs on days 8 and 9
- Forecast finish: **day 9**, with A, B and C all driving it

**With progress override:**

- A runs on days 1 to 4
- The rest of B ignores A and runs on days 1 to 3
- C runs on days 4 and 5
- Forecast finish: **day 5**, and A now has 1 day of total float

The site data is identical, but the finish differs by four working days. Under progress override, A no longer drives anything, although a pressure test cannot normally be completed on pipework that is not installed.

## When to use each option

**Retained logic** fits when the link describes a real physical, safety or contractual dependency. Part of the successor may have started early, but it cannot finish as planned until the predecessor is done.

**Progress override** can be defensible when the remaining work is genuinely independent of the predecessor. The weakness is that it applies the same assumption to every out-of-sequence activity in the run, including those where the dependency is still real.

P6 also offers **Actual Dates**. It is relevant mainly where activities carry actual dates later than the data date. Normally, correct those dates instead.

Before changing any option, check your contract and scheduling specification. They may prescribe the method.

## How to check the setting and fix out-of-sequence progress

In P6 Professional, open **Tools, Schedule**, select **Options**, and look for **When scheduling progressed activities** on the General tab.

Then work through this list at each update:

- Schedule the project with the log switched on
- Find the activities reported as out of sequence
- Confirm actual dates and remaining durations with the site team
- Ask whether the original link is still true
- If only part of the work can overlap, split the activity or use a suitable relationship type
- If the link is wrong, replace it and record why
- Check that no activity is left without a valid predecessor or successor
- Reschedule and compare the finish date and critical path

Our guide to [finding and fixing open ends](/blog/open-ends-primavera-p6-find-and-fix/) helps with the logic check.

## Common mistakes

- **Switching to progress override to recover a date.** The forecast improves on screen, but no work has been accelerated.
- **Changing the option between updates without saying so.** Movement caused by the setting then looks like site performance. Run both options on a copy and report the difference.
- **Leaving broken logic in place for months.** Retained logic is not a substitute for updating the plan. Outdated links can delay the forecast and contribute to [negative float](/blog/negative-float-primavera-p6-causes-and-fixes/) where a finish constraint exists.
- **Deleting links without replacements.** This creates open ends and unreliable float.

## Frequently asked questions

### Is retained logic the default in Primavera P6?

Yes, it is the usual default. Still check each project you receive, especially imported files, because the option may have been changed.

### Does progress override delete relationships?

No. The links stay in the file, but the scheduling calculation disregards them where progress is out of sequence.

### Why did my finish date change when nothing else did?

Check the schedule options. If there is out-of-sequence progress on a driving path, changing this setting can move the finish date. Also check the data date, calendars and constraints.

## How the matching template helps

Out-of-sequence progress is a good reason to recheck schedule quality. Our [DCMA 14-Point Schedule Check template](/templates/) in Excel helps you review your P6 data for points such as missing logic, relationship types, negative float and invalid dates, so you can see what needs correcting before you issue the update.
