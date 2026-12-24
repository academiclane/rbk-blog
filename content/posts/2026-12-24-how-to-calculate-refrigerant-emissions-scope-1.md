---
title: How to Calculate Refrigerant Emissions (Scope 1)
slug: how-to-calculate-refrigerant-emissions-scope-1
date: 2026-12-24
description: How to calculate refrigerant emissions for Scope 1: the top-up method, GWP values, a worked example for a small site and common mistakes.
hook: Your service log holds your Scope 1 leaks
image: pin_how-to-calculate-refrigerant-emissions-scope-1.jpg
hero: hero_how-to-calculate-refrigerant-emissions-scope-1.jpg
product: https://payhip.com/b/2vCKd
product_name: GHG Inventory Calculator Excel Template (Scope 1, 2 & 3)
---
Here is how to calculate refrigerant emissions for a small site: take the kilograms of each gas used to replace leaks during the year, multiply by that gas's global warming potential (GWP), and divide by 1,000. The result is in tonnes of CO2 equivalent (tCO2e), reported in Scope 1 for equipment within your organisational boundary.

The arithmetic is easy. The work lies in getting clean service records and using the right GWP.

## What to collect before you start

List every item that holds refrigerant: split air conditioners, heat pumps, chillers, cold rooms, refrigerated cabinets and company vehicles with air conditioning.

For each one, record:

- Equipment ID and location
- Refrigerant type, from the nameplate
- Full charge in kg
- Kg added at each service, with the date
- Kg recovered when the unit was repaired or scrapped
- Who owns it and who controls its operation

Ask your maintenance contractor for this at the start of the year. An invoice that says only "gas recharge" is not enough; you need the gas and the quantity.

## How to calculate refrigerant emissions with the top-up method

If a system was full, leaked, and was then refilled to full, the top-up equals the quantity lost.

**tCO2e = kg topped up × GWP ÷ 1,000**

The example below uses 100-year GWP values from the IPCC Fifth Assessment Report (AR5). The site has office air conditioning, a cold room and a small server room unit.

- Office splits, R-410A: 3.2 kg × 1,924 ÷ 1,000 = 6.16 tCO2e
- Cold room, R-404A: 5.0 kg × 3,943 ÷ 1,000 = 19.72 tCO2e
- Server room unit, R-32: 0.8 kg × 677 ÷ 1,000 = 0.54 tCO2e

The total is about **26.4 tCO2e**. The cold room accounts for roughly three quarters of it, so that is where a leak check and a repair plan should start.

## Which GWP value to use

GWP values differ between IPCC assessment reports. R-410A is 2,088 on the AR4 basis and about 1,924 on AR5. R-134a is 1,430 on AR4 and 1,300 on AR5.

The EU F-gas Regulation uses its own set of reference values, largely AR4 for common HFCs. Those serve equipment compliance, and your reporting framework or customer may ask for a different set.

Check what your framework requires, write the choice in your method note and apply it to every gas. Our guide on [where to find emission factors](/blog/where-to-find-emission-factors-ghg-inventory/) explains how to record sources.

## When you have no top-up records

Use a screening estimate: full charge × annual leak rate × GWP ÷ 1,000.

Take the leak rate from a recognised source, such as IPCC guidance or your national method, matched to the equipment type. Label the result as an estimate. If it turns out to be a large share of your footprint, get measured data for the next cycle.

Do not enter zero just because no invoice turned up. Confirm with the contractor that nothing was added.

## Installation and disposal

Top-ups cover leaks during operation. Two other events need a line of their own:

- **Installation:** if you charge a system on site, count the gas lost during filling, not the whole charge that stays in the equipment.
- **Disposal:** count the gas in the unit that was not recovered. Keep the recovery certificate.

## Common mistakes

- Counting cylinders bought for stock as emissions
- Using one GWP for every gas
- Treating a blend such as R-407C as if it were one of its components
- Forgetting vehicle air conditioning and small cold cabinets
- Mixing kilograms and tonnes
- Leaving out leased equipment without checking your boundary approach

One special case: R-22 is an HCFC controlled under the Montreal Protocol. The GHG Protocol Corporate Standard keeps such gases outside the scopes, so report it separately.

For how this fits with fuel, electricity and value chain emissions, see [Scope 1, 2 and 3 emissions explained](/blog/scope-1-2-3-emissions-explained/).

## Frequently asked questions

### Are refrigerant leaks Scope 1 or Scope 3?

Leaks from equipment you own or control are generally Scope 1. For leased equipment, the answer depends on the lease and on whether you use an operational control, financial control or equity share approach.

### Is electricity used by air conditioning included here?

No. Purchased electricity belongs in Scope 2. The refrigerant calculation covers only the gas released.

### Do natural refrigerants count?

CO2 (R-744) and hydrocarbons such as propane (R-290) have very low GWPs compared with common HFCs. Record them anyway, so your equipment list is complete.

## Use a consistent worksheet

Our GHG Inventory Calculator Excel template keeps Scope 1, 2 and 3 data in one workbook, so refrigerant results sit beside fuel and electricity. Record the gas, kilograms, GWP source and service evidence for each entry, and check that the factors match the GWP set you have chosen. You can find it on the [templates page](/templates/).
