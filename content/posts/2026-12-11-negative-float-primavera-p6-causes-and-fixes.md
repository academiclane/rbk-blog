---
title: Why Negative Float Appears in Primavera P6 and How to Fix It
slug: negative-float-primavera-p6-causes-and-fixes
date: 2026-12-11
description: Negative float means your schedule cannot meet a date it is required to meet. Learn the common causes in Primavera P6 and a step-by-step way to resolve it.
image: pin_negative-float-primavera-p6-causes-and-fixes.jpg
hero: hero_negative-float-primavera-p6-causes-and-fixes.jpg
product: https://payhip.com/b/B7fAa
product_name: Schedule Health Check (DCMA 14-point)
---
Negative float is one of the first things a reviewer looks for in a Primavera P6 schedule. It does not mean the software is broken. It means the logic, durations and constraints you entered cannot meet a date the schedule is required to meet.

This article explains what negative float is, the usual causes, and a practical order of work to resolve it.

## What negative float actually means

Total float is the amount of time an activity can slip without delaying the project finish date, or another imposed date. When the early dates computed by the forward pass fall later than the late dates computed by the backward pass, total float becomes negative.

In plain terms: the plan needs more time than the dates allow. If an activity shows -10 days, the path through it is ten days too long for the target it is tied to.

The DCMA 14-point assessment includes a negative float test, and the expected result is zero activities with negative float. A schedule that shows negative float is telling you it is already forecasting a late finish or a missed milestone.

## Common causes in P6

Most cases come from a short list.

- **Project must-finish-by date.** In Project Details, a date entered in the Must Finish By field becomes the late finish for the whole project. If the calculated finish is later, the critical path goes negative.
- **Constraints on activities or milestones.** A Finish On or Before, Start On or Before, or Mandatory constraint sets a late date that the logic may not be able to meet.
- **Progress that has slipped.** Actual dates and remaining durations after a data date update push the forward pass later, while the contractual dates stay fixed.
- **Logic changes.** A new predecessor, a longer lag or a changed relationship type can lengthen a path.
- **Calendar issues.** An activity on a calendar with fewer working days, or a long non-working period, can stretch the real elapsed time.
- **Unrealistic durations.** Durations that were optimistic from the start show up once the logic is fully linked.

## Step-by-step: finding the source

Work in this order, so you fix the cause and not only the symptom.

1. **Check the project settings.** Open Project Details and look for a Must Finish By date. Confirm it is intentional and agrees with the contract.
2. **Filter for negative float.** Create a filter for Total Float less than 0 and sort by early start. The first activities in the chain are usually closest to the cause.
3. **List constraints.** Add the Primary Constraint column and look for finish and mandatory constraints on or near the negative path.
4. **Trace the longest path.** Use the Longest Path option and the Trace Logic view to follow the chain that drives the milestone.
5. **Check the data date.** Confirm the data date is correct and that the progress entered is complete. Missing actual dates or stale remaining durations cause false results.
6. **Review calendars.** Make sure each activity uses the right calendar and that holidays are not duplicated.

## How to fix it honestly

There are legitimate fixes and there are cosmetic ones. The aim is a schedule that tells the truth.

**Legitimate options**

- Correct logic that was wrong, such as a relationship that is Finish to Start but could genuinely overlap.
- Overlap activities with Start to Start relationships and sensible lags, where the work really allows it.
- Resequence work, or split activities so that parts can run in parallel.
- Review durations with the people doing the work, and revise them only with a basis, such as added crews or longer shifts.
- Remove constraints that are not contractual.

**Cosmetic fixes to avoid**

- Deleting the date or constraint that creates the negative float just to make the number zero.
- Shortening durations without a resource or method change.
- Adding or changing lags to absorb the problem.

If, after honest review, the schedule still cannot meet the required date, the negative float is real information. Report it, explain the driving path, and present recovery options or a request for an extension of time, with the supporting analysis.

## Keep it from coming back

- Use constraints sparingly and record the reason for each one.
- Check float after every update, before you issue the schedule.
- Keep a short log of what changed between updates: logic, durations, calendars and constraints.
- Review the driving path with the site team every cycle.

A small routine of checks after each update is far cheaper than explaining a surprise late forecast to a client.

## How the template helps

The DCMA schedule quality check template on RBKToolkits gives you a structured way to run the negative float test alongside the other DCMA checks, such as missing logic, constraints and high durations. It lets you record results for each update in a consistent format, so you can see trends and show a reviewer how you reached a clean schedule.
