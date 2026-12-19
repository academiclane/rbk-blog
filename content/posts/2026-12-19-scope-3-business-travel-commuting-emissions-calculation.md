---
title: Scope 3 Business Travel and Commuting: Simple Calculation
slug: scope-3-business-travel-commuting-emissions-calculation
date: 2026-12-19
description: How to calculate Scope 3 category 6 business travel and category 7 employee commuting emissions with a simple distance-based method and a worked example.
hook: Travel and commuting are the easiest Scope 3 wins
image: pin_scope-3-business-travel-commuting-emissions-calculation.jpg
hero: hero_scope-3-business-travel-commuting-emissions-calculation.jpg
product: https://payhip.com/b/2vCKd
product_name: GHG Inventory Calculator Excel Template (Scope 1, 2 & 3)
---
To calculate Scope 3 business travel (category 6) and employee commuting (category 7), multiply the distance travelled by an emission factor for each transport mode, then add the results. If you have no distance data, multiply spend by a spend-based factor. This is the simplest way to start Scope 3, because the data sits in expense reports, booking tools and a short staff survey.

## What categories 6 and 7 cover

The GHG Protocol Corporate Value Chain (Scope 3) Standard splits these two categories as follows:

- **Category 6, business travel:** transport of employees for business purposes in vehicles you do not own or control. This includes flights, trains, taxis, hire cars and employee-owned cars used for work. Hotel stays are commonly added here as well.
- **Category 7, employee commuting:** travel between home and the workplace in vehicles you do not own or control. Emissions from teleworking (home energy use) are optional under the standard.

If the company owns or leases the vehicle and controls it, the fuel belongs in Scope 1 instead. If you pay for electricity to charge an owned electric car, that is Scope 2. Check this boundary first to avoid double counting. The wider scope logic is explained in [Scope 1, 2 and 3 emissions explained](/blog/scope-1-2-3-emissions-explained/).

## Three calculation methods

1. **Distance-based (preferred):** distance × emission factor per passenger-km. Best quality when you have trip records.
2. **Spend-based:** amount spent × emission factor per currency unit. Use it when only the accounting ledger is available. It is less accurate because price changes affect the result.
3. **Fuel-based:** litres of fuel × fuel factor. Useful when staff claim fuel for their own cars.

Always use the same method for the same data each year, so the trend is meaningful.

## Where to get the data

**Business travel**
- Travel agency or booking tool reports (origin, destination, class)
- Expense claims for rail, taxi, mileage and hotels
- Credit card statements, if nothing else exists

**Commuting**
- A short staff survey: home-to-work distance, transport mode, days in the office per week
- If the response rate is low, calculate from the respondents and scale up to total headcount, and say so in your notes

## Choosing emission factors

Use a published, recent factor set and write down its name and year. Common choices are the UK government GHG conversion factors (DEFRA/DESNZ), which cover flights, rail, taxis, cars and hotel stays. For flights, note whether your factor set includes the radiative forcing uplift, and keep that choice consistent. Do not mix factor sets for the same mode within one year.

## Worked example (illustrative figures)

The factors below are **placeholders to show the arithmetic, not official values**. Replace them with factors from your chosen source.

A company has 40 employees and works 220 days a year.

**Commuting (category 7)**
- 10 employees drive 20 km each way: 10 × 40 km × 220 = 88,000 km. At a placeholder 0.17 kg CO2e/km this gives 14,960 kg.
- 5 employees take the train 30 km each way: 5 × 60 km × 220 = 66,000 km. At a placeholder 0.04 kg CO2e/km this gives 2,640 kg.
- Category 7 total: 17,600 kg, or 17.6 tonnes CO2e.

**Business travel (category 6)**
- Flights: 12,000 km at a placeholder 0.15 kg CO2e/km = 1,800 kg.
- Hotels: 30 nights at a placeholder 20 kg CO2e/night = 600 kg.
- Category 6 total: 2,400 kg, or 2.4 tonnes CO2e.

In this example commuting is much larger than travel. That is common for small office-based companies, but check it with your own data rather than assuming it.

## Common mistakes

- Counting company-owned or leased vehicles here instead of in Scope 1.
- Counting a flight twice: once from the booking tool and once from the expense claim.
- Using one-way distance for commuting and forgetting the return journey.
- Ignoring remote-working days, which makes the commuting figure too high.
- Changing the factor source every year without restating the earlier year.
- Not recording assumptions. A short note on method, factors and data gaps is part of the result.

## Frequently asked questions

**Are business travel and commuting mandatory to report?**
Under the GHG Protocol, Scope 3 is reported voluntarily, but customers, banks and reporting frameworks such as ESRS or VSME may ask for it. Check what your requester actually needs before building the full inventory.

**Is employee commuting Scope 3 or Scope 1?**
It is Scope 3 category 7 when employees use their own vehicles or public transport. It is Scope 1 only for vehicles the company owns or controls.

**Do I need to include working from home?**
It is optional under the GHG Protocol. If you include it, state the method and keep it separate so it can be removed for comparison.

## How the template helps

The GHG Inventory Calculator Excel Template (see the [templates page](/templates/)) has structured sheets for Scope 1, 2 and 3 inputs, so you can enter distances, modes and factors for categories 6 and 7, keep your factor sources next to the data and get totals by category without rebuilding formulas each year.
