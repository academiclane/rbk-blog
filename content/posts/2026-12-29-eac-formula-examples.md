---
title: EAC Formula: 4 Worked Examples and When to Use Each
slug: eac-formula-examples
date: 2026-12-29
description: EAC formula examples: four ways to calculate Estimate at Completion, with one worked project, Excel formulas and guidance on which to report.
hook: One project, four forecasts: state your why
image: pin_eac-formula-examples.jpg
hero: hero_eac-formula-examples.jpg
product: https://payhip.com/b/EmReA
product_name: Earned Value Management Excel Template with S-Curve (SPI, CPI, EAC)
---
The most used **EAC formula** is **EAC = BAC / CPI**: divide the Budget at Completion by the Cost Performance Index. It assumes the cost efficiency achieved so far will continue to the end. If that assumption does not fit your project, use one of the other three formulas below.

Estimate at Completion (EAC) is the forecast total cost of the project: what you have spent plus what you now expect still to spend.

## The inputs you need

- **BAC**: total approved budget
- **PV**: budgeted value of work planned to date
- **EV**: budgeted value of work actually done
- **AC**: actual cost of that work
- **CPI** = EV / AC
- **SPI** = EV / PV

All values must share the same data date. Include accruals in AC, or work done but not yet invoiced will make CPI look better than it is. For the two indices, see [how to calculate SPI and CPI in Excel](/blog/how-to-calculate-spi-cpi-excel-earned-value/).

## EAC formula examples on one project

Take an illustrative project with BAC €500,000, PV €250,000, EV €200,000 and AC €230,000. CPI is 0.87 and SPI is 0.80.

### 1. Current cost performance continues

**EAC = BAC / CPI** = **€575,000**

Use it when the causes of the overrun are still there, such as low productivity or underpriced rates. You may also see it written as AC + (BAC − EV) / CPI, which gives the same result.

### 2. The variance was a one-off

**EAC = AC + (BAC − EV)** = 230,000 + 300,000 = **€530,000**

Use it only if you can name the event, show it is closed and explain why the remaining work will run at budget.

### 3. Cost and schedule both affect the remaining work

**EAC = AC + (BAC − EV) / (CPI × SPI)** = **€661,250**

Use it when recovering the delay is likely to cost money, for example through overtime or extra crews with a fixed end date. It is a severe case when both indices are below 1.

### 4. The original estimate no longer holds

**EAC = AC + bottom-up ETC**

ETC is the Estimate to Complete. Here you re-estimate the remaining work package by package. If that gives €330,000, EAC is **€560,000**.

Use it after a major scope change, a redesign, a new subcontractor or a poor original estimate.

## Which EAC should you report?

Report one figure as your forecast and state the assumption behind it. A range helps: in this example, the formulas run from €530,000 to €661,250.

Then test the forecast with the To-Complete Performance Index:

**TCPI = (BAC − EV) / (BAC − AC)** = 300,000 / 270,000 = **1.11**

To finish on the original budget, every remaining euro must earn about €1.11 of work, against €0.87 so far. Without a specific recovery action, holding the forecast at €500,000 is hard to defend.

## EAC formulas in Excel

Put BAC in B2, PV in B3, EV in B4, AC in B5 and your bottom-up ETC in B6.

- Current performance: `=B2/(B4/B5)`
- One-off variance: `=B5+(B2-B4)`
- Cost and schedule: `=B5+(B2-B4)/((B4/B5)*(B4/B3))`
- Bottom-up: `=B5+B6`
- Variance at Completion: `=B2-EAC`, replacing EAC with the cell you report

A negative Variance at Completion means a forecast overrun.

## Common mistakes

- Switching formula each month to get a friendlier number
- Trusting CPI very early, when little work has been earned and the index can swing sharply
- Relying on SPI near the end: cost-based SPI returns to 1.0 when all work is complete, even if the project is late
- Forgetting approved changes in BAC
- Assuming Primavera P6 uses your preferred method: check the earned value settings at WBS level

A late forecast date needs its own check in the schedule. The [Baseline Execution Index](/blog/baseline-execution-index-bei-formula-example/) shows whether activities are being completed at the planned rate.

## Frequently asked questions

### What is the difference between EAC and ETC?

EAC is the forecast cost of the whole project. ETC is the cost still to be spent. EAC = AC + ETC.

### Which EAC formula is most commonly used?

BAC / CPI. It is quick and objective, but it is only as good as the assumption that cost performance will stay the same.

### Can EAC be lower than BAC?

Yes. If CPI is above 1, BAC / CPI gives a forecast below budget. Check that costs are complete before reporting the saving.

## A template to keep the forecast consistent

Our Earned Value Management Excel template brings SPI, CPI, EAC and the S-curve into one workbook, so you can track the forecast from one reporting period to the next and explain what changed. You can find it on the [templates page](/templates/).
