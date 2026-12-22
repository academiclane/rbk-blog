---
title: Open Ends in Primavera P6: How to Find and Fix Them
slug: open-ends-primavera-p6-find-and-fix
date: 2026-12-22
description: Find open ends in Primavera P6 with the schedule log and layout columns, then fix missing and dangling logic using a worked example and checklist.
hook: One missing link can hide a real delay
image: pin_open-ends-primavera-p6-find-and-fix.jpg
hero: hero_open-ends-primavera-p6-find-and-fix.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
To find open ends in Primavera P6, press F9, schedule the project with the log option switched on, and read the lists of activities without predecessors and without successors. Then fix each one by adding the link that reflects how the work will really be done.

That catches the obvious gaps. It does not catch every one, because an activity can have both a predecessor and a successor and still be open at its start or finish.

## What counts as an open end

There are two kinds.

- **Missing logic:** an activity has no predecessor or no successor.
- **Dangling logic:** links exist, but they do not control the start or do not depend on the finish.

A dangling start typically has only a finish-to-finish (FF) predecessor. Nothing logically drives when it begins.

A dangling finish typically has only a start-to-start (SS) successor. It can run late without pushing anything through that link.

A project normally has one legitimate opening point and one closing point, usually a start milestone and a finish milestone. Treat other open ends as items to fix or to justify in writing.

## How to find open ends in Primavera P6

Use more than one method.

- **Schedule log:** in the F9 dialog, tick the log option, run the schedule and open the file. Check the counts and activity IDs for missing predecessors and successors.
- **Layout columns:** add Predecessors, Successors and the relationship detail columns. Look for blanks first.
- **Relationship types:** look for activities whose incoming links are all FF, or whose outgoing links are all SS.
- **Check Schedule:** if your P6 version has it, run the logic and dangling checks.
- **Float:** sort by Total Float. Unusually high values often point to a missing successor.

Filter out completed activities when you review remaining logic, but keep the full file for audit.

## Worked example: a slab that can slip unnoticed

Take three activities:

- A: Fix reinforcement
- B: Pour ground floor slab
- C: Erect columns

A is linked to B finish-to-start (FS). B is linked to C with SS plus a lag of 3 days. B has no other successor.

Every activity appears connected. But suppose B was planned at 5 days and now needs 12. C is tied only to the start of B, so C does not move. The schedule can show columns being erected on a slab that is not finished.

The fix is to add the missing finish logic. If columns cannot start until the whole slab is poured and cured, replace the SS link with FS and show curing as its own activity or a justified lag. If work really overlaps by area, split the slab and columns into zones and link each zone FS.

Reschedule and compare the finish date and float before and after. If dates move, the old logic was hiding something.

## Common mistakes when fixing open ends

- **Linking everything to the finish milestone.** The report looks clean, but the activity may still carry false float.
- **Using constraints instead of logic.** A fixed date does not explain what drives the work, and can create [negative float](/blog/negative-float-primavera-p6-causes-and-fixes/).
- **Adding FS links without asking the site team.** Invented sequence is as misleading as missing sequence.
- **Checking only at baseline.** Added, deleted and dissolved activities can break logic during updates.

## How many open ends are acceptable?

The logic test in the [DCMA 14-point check](/blog/dcma-14-point-check/) uses a threshold of 5% of incomplete activities with missing logic. For example, 14 such activities out of 200 is 7%, so the schedule would be flagged.

Passing is not proof of good logic. One open end on a major procurement item can matter more than ten on minor tasks. Check your contract too, as it may set stricter rules.

## Checklist before you issue the schedule

- Only the intended start and finish points are open
- No unexplained dangling starts or finishes
- New activities in this update are linked at both ends
- Lags have a stated reason
- Critical and near-critical paths have been reviewed after the changes
- Exceptions are listed with the reason for each

## Frequently asked questions

### What is an open-ended activity in Primavera P6?

It is an activity missing a predecessor or a successor. Planners also use the term for dangling activities whose start or finish is not properly tied into the logic.

### How do I find activities without successors in P6?

Schedule with F9 and open the log, or add the Successors column to your layout and look for blank cells.

### Do open ends affect the critical path?

Yes. A missing successor can give an activity too much total float and keep it off the critical path. P6 also has a schedule option to make open-ended activities critical, but that changes how they are reported and does not repair the logic.

## Check the logic alongside the other tests

The DCMA 14-Point Schedule Check in Excel for Primavera P6 helps you review missing logic together with lags, constraints, float and the other tests, so you can record results and follow up on each exception. You can find it on the [templates page](/templates/).
