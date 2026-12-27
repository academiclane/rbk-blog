---
title: Hard Constraints in Primavera P6: When to Use Them
slug: hard-constraints-in-primavera-p6
date: 2026-12-27
description: Which P6 constraints count as hard, when they are justified, how to find and replace them, with a worked float example and the DCMA 5% test.
hook: A pinned date can hide a late project
image: pin_hard-constraints-in-primavera-p6.jpg
hero: hero_hard-constraints-in-primavera-p6.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
Hard constraints in Primavera P6 are justified only when a date is truly imposed from outside the schedule logic and you can show the evidence, such as a contract clause or a permit condition. Even then, a gentler constraint usually does the job. If a date is there to make a bar sit where someone wants it, remove it and fix the logic.

## Which P6 constraints are hard?

The DCMA 14-point assessment treats a constraint as hard when it stops the logic from moving dates as it should, typically must-start-on, must-finish-on, start-no-later-than and finish-no-later-than. In P6 terms, review these:

- **Mandatory Start** and **Mandatory Finish**: force early and late dates to your date, even if this breaks network logic
- **Start On** and **Finish On**: act on both early and late dates
- **Start On or Before** and **Finish On or Before**: cap the late dates

**Start On or After** and **Finish On or After** are normally treated as soft. They push early dates later but still let delays flow to successors.

Checking tools do not all map P6 names in the same way. Confirm which types your client or reviewer counts.

## Worked example: what the constraint does to float

Activity A feeds activity B, and B must be complete for a handover. By logic, B finishes on working day 20. The handover date is day 15.

**With no constraint**, B finishes on day 20. The schedule shows the forecast, but float is not measured against the handover date.

**With Finish On or Before day 15**, B still forecasts day 20. Its late finish becomes day 15, so total float is -5 days. The problem is visible on B and on the path driving it.

**With Mandatory Finish day 15**, B is shown finishing on day 15 although the work before it does not support that date. Predecessors may show negative float, but B and its successors can look on time.

The second option reports the slip. The third can hide it. If you already have negative values, see [why negative float appears in P6 and how to fix it](/blog/negative-float-primavera-p6-causes-and-fixes/).

## When is a constraint justified?

- **Site access or area release by others:** use Start On or After, or better, a milestone for the release linked to your work
- **Contract completion or sectional handover:** use Finish On or Before on the milestone
- **Permit or environmental window:** constrain the start of the window and check the closing date with Finish On or Before
- **Fixed outage or possession booked with a third party:** a tighter constraint may be reasonable, with the booking reference recorded

Weak reasons include holding a resource plan in place, matching an old bar chart, replacing a missing predecessor, or keeping a milestone green.

## How to find and review them

- Add the columns **Primary Constraint**, **Primary Constraint Date** and **Secondary Constraint** to the activity layout
- Filter for activities where either constraint is filled in
- Check the project **Must Finish By** date too, as it affects late dates and float without appearing on an activity
- For each constraint, write down the source, the owner and the reason, using a notebook topic or an activity code
- Remove it in a copy of the project, reschedule with F9, and compare dates and float
- Replace it with logic, a softer constraint, or nothing

If dates jump backwards when you remove a constraint, the activity is probably missing a driving predecessor.

## The DCMA 5% test

The usual threshold is that no more than 5% of incomplete activities carry hard constraints. With 400 incomplete activities, the limit is 20. If 26 have hard constraints, the result is 26 / 400 = 6.5%, which fails.

Passing is not proof of a sound schedule. One unjustified Mandatory Finish on the critical path can matter more than many constraints elsewhere. For the other tests, read [what each DCMA 14-point check means](/blog/dcma-14-point-check/).

## Common mistakes

- Using Mandatory Finish for a contract date
- Leaving old constraints in place after a re-plan
- Checking the primary constraint but not the secondary
- Deleting constraints in the live schedule without comparing the results

## Frequently asked questions

### What is the difference between Finish On and Mandatory Finish in P6?

Finish On shifts early or late dates to align with the date while still respecting network logic. Mandatory Finish imposes the date on both, even where the logic disagrees.

### Is Finish On or Before a hard constraint?

P6 users often call it soft because it does not move early dates. It corresponds to finish-no-later-than, which DCMA counts as hard, so expect it to be flagged in a DCMA review.

### Should a contract milestone have a constraint?

Usually yes. Finish On or Before shows float against the contract date without overriding the forecast. Keep the contract reference with it.

## How the template helps

The DCMA 14-Point Schedule Check template, available on the [templates page](/templates/), gives you a structured Excel check of your P6 schedule data, including hard constraints. Use it to see your percentage before each submission, then review each flagged activity and record why it stays or goes.
