---
title: Total Float vs Free Float in P6: Worked Example
slug: total-float-vs-free-float-primavera-p6
date: 2026-12-26
description: Total float vs free float in Primavera P6: the difference, a worked example, how to show both columns and the mistakes to avoid.
hook: Free float protects the next crew
image: pin_total-float-vs-free-float-primavera-p6.jpg
hero: hero_total-float-vs-free-float-primavera-p6.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
The difference between **total float vs free float** is what the delay affects. Total float is how long an activity can slip before it delays the project finish or a constrained date. Free float is how long it can slip before it delays the early start of any immediate successor.

In Primavera P6, total float helps you manage paths and the end date. Free float helps you manage handovers between activities and crews.

## Total float vs free float: a worked example

Take a small network with finish-to-start links, no lags and one working calendar:

- **A**, Excavation: 5 days
- **B**, Order and deliver steel: 10 days, after A
- **C**, Install drainage: 3 days, after A
- **E**, Backfill: 2 days, after C
- **D**, Erect frame: 4 days, after B and E

In the table, day 0 is the project start. ES and EF are early start and finish; LF is late finish.

- A: ES 0, EF 5, LF 5, total float 0, free float 0
- B: ES 5, EF 15, LF 15, total float 0, free float 0
- C: ES 5, EF 8, LF 13, total float 5, free float 0
- E: ES 8, EF 10, LF 15, total float 5, free float 5
- D: ES 15, EF 19, LF 19, total float 0, free float 0

The path A, B, D drives the 19-day finish.

Now look at C. It has **5 days of total float but no free float**. If drainage slips by two days, the project finish does not move, but backfill starts two days later.

E has 5 days of both. It can slip up to five days without moving the frame.

The 5 days on C and E are **shared**, not 5 days each. If C uses three, E has only two left.

## How P6 calculates the two values

Total float is normally late finish minus early finish. P6 also lets you calculate it from start dates, or take the smaller of start float and finish float. Check this under the scheduling options before comparing two programmes.

For a simple finish-to-start link, free float is the successor's early start minus the activity's early finish, allowing for any lag. With several successors, the smallest gap counts.

Mixed calendars, constraints and other relationship types can make hand calculations differ from what you expect. Trace the driving relationships before you assume the software is wrong.

## How to show both floats in P6

- Open the Activities window.
- Open the column settings and add **Total Float** and **Free Float**.
- Press F9 to schedule with the correct data date.
- Group or filter by WBS, then sort by total float.
- Check successors in the Relationships tab for any activity you want to explain.

## Common mistakes

- **Giving every subcontractor the total float.** It belongs to a path, so one delay reduces what is left for others.
- **Treating zero free float as critical.** Activity C has none, yet it is not on the critical path.
- **Trusting float in a schedule with missing logic.** Missing successors can inflate total float. See [how to find and fix open ends](/blog/open-ends-primavera-p6-find-and-fix/).
- **Ignoring negative total float.** It means a required date cannot be met with the current logic and durations. See [why negative float appears in P6](/blog/negative-float-primavera-p6-causes-and-fixes/).
- **Accepting very high float without review.** The DCMA 14-point assessment flags total float above 44 working days, with a guideline of no more than 5% of incomplete activities.

## A quick check before you report float

- Is the data date correct and the schedule recalculated?
- Does each activity have suitable predecessors and successors, apart from the start and finish?
- Is every hard constraint justified?
- Which near-critical paths lost total float since the last update?
- Which activities with zero free float hand over to another contractor?

## Frequently asked questions

### Can free float be greater than total float?

In a simple network like the example, no. If P6 shows this, check calendars, constraints, relationship types and the total float calculation setting.

### What does zero free float mean?

Any slip may delay the early start or finish of at least one successor. It does not necessarily delay the project.

### Is an activity with total float always non-critical?

Not always. It depends on how critical is defined in the project: a total float threshold or the longest path. With a threshold above zero, activities with some float are marked critical.

## How the matching template helps

Float values are only as reliable as the logic behind them. Our [DCMA 14-point check template](/templates/) for Excel helps you review a P6 export for missing logic, hard constraints, high float and negative float, so you can correct the schedule before you report from it.
