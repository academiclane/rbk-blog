---
title: Baseline Execution Index (BEI): Formula and Example
slug: baseline-execution-index-bei-formula-example
date: 2026-12-25
description: How to calculate the Baseline Execution Index (BEI) from a Primavera P6 schedule, with a worked example, Excel formulas and common mistakes.
hook: A healthy task count can hide missed work
image: pin_baseline-execution-index-bei-formula-example.jpg
hero: hero_baseline-execution-index-bei-formula-example.jpg
product: https://payhip.com/b/B7fAa
product_name: DCMA 14-Point Schedule Check in Excel for Primavera P6
---
The **Baseline Execution Index (BEI)** is the number of activities actually completed divided by the number that should have been completed by the data date, according to the baseline. A BEI of 1.00 means you have finished as many activities as planned. Below 1.00, you are finishing fewer. The DCMA 14-point check flags a value below **0.95**.

It is test 14 in that assessment. For the other thirteen, see [what each DCMA test means for your P6 schedule](/blog/dcma-14-point-check/).

## Baseline Execution Index formula

BEI = activities completed by the data date / activities with a baseline finish on or before the data date

Three rules matter:

- The numerator counts **all** completed activities, including those finished ahead of their baseline date.
- Activities with no baseline finish date are added to the denominator, so missing baseline data cannot improve the score.
- Exclude level of effort and WBS summary activities. DCMA-style checks normally exclude milestones too.

## Worked BEI example

The data date is 31 March. After exclusions, the figures are:

- 40 activities have a baseline finish on or before 31 March
- 31 of those 40 are complete
- 3 activities planned for April or later are also complete
- No activities are missing a baseline date

BEI = (31 + 3) / 40 = 34 / 40 = **0.85**

The schedule fails the 0.95 threshold.

Now look only at the work that was due: 31 / 40 = 0.775. The three early finishes lift the result, although they may have done nothing to protect the end date. Report the BEI, then list the **9 overdue activities** beside it, with total float, cause and a new forecast finish for each.

## How to calculate BEI from a P6 export

- Confirm that the correct baseline is assigned as the project baseline.
- Add columns for Activity ID, BL Project Finish and Actual Finish.
- Filter out the excluded activity types and export to Excel.
- Put Activity ID in column A, baseline finish in B, actual finish in C and the data date in H1.

Completed activities:

`=COUNTIFS(C2:C500,"<"&($H$1+1))`

Activities that should be complete:

`=COUNTIFS(B2:B500,"<"&($H$1+1))+COUNTIFS(A2:A500,"<>",B2:B500,"")`

Divide the first result by the second. Adding one day to the data date keeps activities that finish during that day. Check that the exported dates are real Excel dates, not text.

If you use a built-in schedule check in your P6 version, compare its BEI with this manual count once before relying on it.

## BEI, Missed Tasks and SPI

These measures answer different questions.

- **BEI** compares the volume of completed activities with the plan.
- **Missed Tasks** (DCMA test 11) looks at whether due activities met their own baseline finish dates. The threshold is no more than 5% missed.
- **SPI** compares earned value with planned value, so it is weighted by cost or effort. See the [SPI and CPI worked example](/blog/how-to-calculate-spi-cpi-excel-earned-value/).

Suppose 4 of the 31 completed activities in the example finished late. Together with the 9 overdue ones, 13 of 40 missed their baseline date, or **32.5%**. That is a much sharper warning than a BEI of 0.85 alone.

## Common BEI mistakes

- **Re-baselining every month.** This resets the comparison and hides accumulated slippage. Change the baseline only through your agreed change control.
- **Counting percent complete as complete.** An activity at 95% with no actual finish does not count.
- **Ignoring activity size.** Closing ten short tasks can offset missing several major ones.
- **Changing exclusions between updates.** The trend then stops being comparable.
- **Reading only the cumulative value.** A long history of good performance can mask a poor last month. Also track how many activities due this period were finished.

A short monthly record is enough: data date, completed count, due count, BEI, overdue activities on the critical or near-critical path, and recovery actions with owners.

## Frequently asked questions

### What is a good Baseline Execution Index?

At least 0.95 passes the DCMA check, and 1.00 means completions match the baseline count. A passing value does not prove that the critical activities are on time.

### Can BEI be greater than 1?

Yes. It happens when more activities have been completed than were due, usually because later work was finished early. Check whether overdue activities remain.

### What is the difference between BEI and CPLI?

BEI looks back at completed activities. The Critical Path Length Index (CPLI) looks forward, comparing the remaining critical path length and its total float to judge whether the finish target is realistic.

## Using a template

Our [DCMA 14-Point Schedule Check in Excel for Primavera P6](/templates/) helps you review BEI alongside the other schedule tests, so a single index is not read in isolation. Use the same filters and baseline at every update, and keep the list of overdue activities with your progress report.
