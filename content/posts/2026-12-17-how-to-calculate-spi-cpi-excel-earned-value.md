---
title: How to Calculate SPI and CPI in Excel: Worked Example
slug: how-to-calculate-spi-cpi-excel-earned-value
date: 2026-12-17
description: Calculate SPI and CPI from planned value, earned value and actual cost. A worked example with EAC, VAC and TCPI, plus the common mistakes to avoid.
hook: A project can be on budget and still late
image: pin_how-to-calculate-spi-cpi-excel-earned-value.jpg
hero: hero_how-to-calculate-spi-cpi-excel-earned-value.jpg
product: https://payhip.com/b/EmReA
product_name: Earned Value Management Excel Template with S-Curve (SPI, CPI, EAC)
---
To calculate SPI and CPI in Excel, you need three numbers at the same status date: planned value (PV), earned value (EV) and actual cost (AC). **SPI = EV / PV** and **CPI = EV / AC**. A value below 1.0 means behind schedule (SPI) or over budget (CPI). A value above 1.0 means ahead or under budget.

The formulas are simple. Most errors come from how EV is measured. This article shows a full worked example, the forecast formulas that follow from it, and the mistakes we see most often.

## The three inputs you need

Earned value management (EVM) compares what you planned, what you achieved and what you spent.

- **Planned value (PV):** the budget for the work that should be finished by the status date, taken from the baseline.
- **Earned value (EV):** the budget for the work that is actually finished by the status date.
- **Actual cost (AC):** what you spent on that work, from accounting or timesheets.

You also need the **budget at completion (BAC)**, the total baseline budget.

EV is the one that people get wrong. It is not what you spent. It is the budgeted value of the work done. If a task budgeted at 100,000 is 40% complete, its EV is 40,000, whatever it cost.

## Worked example

A small contractor has a project with a BAC of 500,000 and a planned duration of 10 months. At the end of month 4:

- PV = 200,000
- EV = 180,000
- AC = 210,000

The core indicators:

- **Schedule variance (SV)** = EV − PV = 180,000 − 200,000 = −20,000
- **Cost variance (CV)** = EV − AC = 180,000 − 210,000 = −30,000
- **SPI** = 180,000 / 200,000 = **0.90**
- **CPI** = 180,000 / 210,000 = **0.86**

The project has delivered 90% of the planned work and gets about 0.86 of value for each unit spent.

## Forecasting: EAC, VAC and TCPI

The indicators become useful when you forecast from them.

- **EAC (estimate at completion)** = BAC / CPI = 500,000 / 0.857 ≈ 583,333. This assumes the current cost efficiency continues.
- **ETC (estimate to complete)** = EAC − AC = 583,333 − 210,000 ≈ 373,333.
- **VAC (variance at completion)** = BAC − EAC ≈ −83,333.
- **TCPI (to-complete performance index)** = (BAC − EV) / (BAC − AC) = 320,000 / 290,000 ≈ **1.10**.

TCPI tells you the efficiency needed on the remaining work to finish within the original budget. At 1.10, the team must do better than it has so far. If past performance has been 0.86, that is a hard target, and it is worth saying so in the report.

A rough finish date can be taken from the planned duration divided by SPI: 10 / 0.90 ≈ 11.1 months. Treat this as an indication only. SPI based on cost works for early warning, but the real finish date comes from the schedule. See [why negative float appears in Primavera P6](/blog/negative-float-primavera-p6-causes-and-fixes/) and the [DCMA 14-point check](/blog/dcma-14-point-check/) for making sure the schedule can be trusted.

## How to read the two indices together

- **SPI < 1 and CPI < 1:** late and over budget. Look for scope or productivity problems.
- **SPI < 1 and CPI > 1:** late but cheap. Often resources are short, so the cost looks good because work is not happening.
- **SPI > 1 and CPI < 1:** ahead but costly. Overtime or acceleration may be the cause.
- **Both > 1:** on track, but check that progress is measured honestly.

## Setting it up in Excel

1. List work packages with their budget (the baseline).
2. For each, record percent complete at the status date.
3. EV per package = budget × percent complete.
4. PV per package = budget × planned percent complete at that date.
5. Pull AC from your cost records, using the same work package codes.
6. Sum the columns, then calculate SPI, CPI and the forecasts.
7. Keep one row per status date so you can plot the S-curve of PV, EV and AC over time.

## Common mistakes

- **Using spend as progress.** Spending 50% of the budget says nothing about being 50% done.
- **Mixing dates.** PV, EV and AC must all be taken at the same status date.
- **Percent complete by feel.** Use measurable rules, such as 0/100 for short tasks or milestone weights for longer ones.
- **Late cost data.** If invoices arrive a month late, AC is understated and CPI looks better than reality.
- **Changing the baseline silently.** Approved changes should update BAC and PV with a record, not be absorbed into the numbers.
- **Using one index forever.** EAC = BAC / CPI is one method. If the early overrun was a one-off, EAC = AC + (BAC − EV) may be more appropriate.

## Frequently asked questions

**What is a good SPI and CPI?**
A value of 1.0 means on plan. Below 1.0 is behind or over budget. Many organisations set their own tolerance bands, so check what your contract or PMO requires.

**Can SPI be 1.0 at the end even if the project was late?**
Yes. At completion, EV equals PV, so SPI always returns to 1.0. This is why SPI is unreliable late in a project. Use schedule analysis for late-stage delay.

**What is the difference between EAC and BAC?**
BAC is the original budget. EAC is the current forecast of the total cost at completion, based on performance so far.

## How the template helps

The Earned Value Management Excel template with S-curve holds PV, EV and AC for each status date, calculates SPI, CPI, EAC, VAC and TCPI, gives a forecast finish date, and draws the S-curve automatically. You enter progress and cost, and the formulas stay consistent from one report to the next. You can find it on the [templates page](/templates/).
