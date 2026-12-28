---
title: High Duration Activities in P6: DCMA 44-Day Check
slug: high-duration-activities-primavera-p6
date: 2026-12-28
description: Find high duration activities in Primavera P6, calculate the DCMA 5% result with a worked example, and decide which long tasks to break down.
hook: Long bars hide late work
image: pin_high-duration-activities-primavera-p6.jpg
hero: hero_high-duration-activities-primavera-p6.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
High duration activities are incomplete activities with a baseline duration of more than **44 working days**. The DCMA 14-point assessment looks for them to make up no more than 5% of incomplete activities. If you are over that, break down the long tasks that hide separate steps, and document the ones that are long for a good reason.

The 5% limit is a screening threshold, not proof that a schedule is good or bad. Check what your contract or client specification requires. For the other tests, see our guide to the [DCMA 14-point check](/blog/dcma-14-point-check/).

## Why long activities are a problem

A 90-day bar called "Electrical installation" tells you very little in week three. Progress becomes an opinion, and a slip may only show when most of the float has gone.

Long activities also hide logic. Cable trays, cable pulling and terminations may connect to different trades, but one bar gives them a single start and a single finish.

## How to calculate the high duration percentage

**High duration % = incomplete activities over 44 working days ÷ all incomplete activities × 100**

Before counting:

- Remove completed activities.
- Leave out milestones, Level of Effort and WBS Summary activities.
- Use baseline duration, measured in working days.
- Apply any rolling wave rule in your assessment method, so that far-term planning packages are treated consistently.

## How to find high duration activities in Primavera P6

For a transparent count, use the activity table:

- Add columns for Activity Type, Activity Status, Original Duration, Remaining Duration and BL Project Duration.
- Confirm that the correct project baseline is assigned.
- Filter out completed activities, milestones, LOE and WBS Summary activities.
- Filter BL Project Duration to greater than 44 days.
- Export the list and add a reason and an action for each line.

P6 also has a **Check Schedule** function with a Large Durations test. Its default is often shown as 352 hours, which is 44 days at 8 hours per day. On a 10-hour calendar, 44 days is 440 hours.

Do not assume its result matches your DCMA figure. The P6 test may work from remaining duration, and its exclusions can differ by release, so read the help for your version.

## Worked example of high duration activities

A schedule has 240 incomplete activities that qualify for the test. Of these, 21 have a baseline duration over 44 working days.

**21 ÷ 240 × 100 = 8.75%**

This is above 5%. With 240 activities, the limit allows 12 long ones.

Before approving the baseline, the planner splits nine of the long activities into three shorter ones each. There are now 12 long activities and 258 incomplete activities.

**12 ÷ 258 × 100 = 4.65%**

The schedule is now within the threshold. The remaining 12 still need a short explanation.

## When to break an activity down

Split it when you can answer yes to any of these:

- Does it contain more than one deliverable, area, floor or system?
- Does more than one crew or subcontractor do the work?
- Could a successor start when only part of it is finished?
- Is there an inspection, hold point or handover in the middle?
- Would the site team struggle to estimate its remaining duration?

A long activity may be reasonable for equipment manufacturing or a fixed authority review period. Even then, consider adding checkpoints you can verify, such as drawing approval, factory test and delivery.

## Common mistakes

- **Cutting by time only.** "Piping part 1" and "Piping part 2" add rows but no control. Split by area, system or deliverable.
- **Leaving the new pieces unlinked.** Give each one real predecessors and successors, then check for [open ends](/blog/open-ends-primavera-p6-find-and-fix/).
- **Changing the calendar to shorten the count.** Calendars should reflect how work is actually done.
- **Losing cost and resources.** Redistribute budgeted units and costs across the new activities and reconcile the totals.
- **Splitting after approval without change control.** The DCMA measure uses baseline duration, so editing the current schedule alone may not change the result. Follow your rebaseline procedure.

## Frequently asked questions

### What is a high duration activity in DCMA?

It is an incomplete activity with a baseline duration greater than 44 working days, roughly two months on a five-day week.

### Is 44 days in calendar days or working days?

Working days. Check the hours per day and the calendar assigned to each activity before converting from hours.

### Are long-lead procurement activities a failure?

Not necessarily. They can still appear in the count, depending on the assessment method. Record why the duration is realistic and how progress will be verified.

## Using the matching template

Our [DCMA 14-Point Schedule Check in Excel for Primavera P6](/templates/) helps you review your P6 data against the 14 tests, including high duration. Use it before baseline submission and at each update, and keep your reasons for any accepted long activities with the results.
