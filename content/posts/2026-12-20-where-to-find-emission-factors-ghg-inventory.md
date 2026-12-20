---
title: Where to Find Emission Factors for a GHG Inventory
slug: where-to-find-emission-factors-ghg-inventory
date: 2026-12-20
description: Where to find emission factors for a GHG inventory: DEFRA, AIB residual mix, IEA and national sources, plus how to choose, document and avoid common mistakes.
hook: Wrong factor, wrong footprint. Source it once.
image: pin_where-to-find-emission-factors-ghg-inventory.jpg
hero: hero_where-to-find-emission-factors-ghg-inventory.jpg
product: https://payhip.com/b/2vCKd
product_name: GHG Inventory Calculator Excel Template (Scope 1, 2 & 3)
---
If you need **emission factors for a GHG inventory**, start with three free sources. Use the UK government GHG Conversion Factors (DEFRA/DESNZ) for fuels, travel, materials and waste. Use your national grid factor for location-based electricity. Use the AIB European Residual Mix for market-based electricity when you hold no guarantees of origin. Choose one source per category, write down the year and version, and keep using it consistently.

This article explains where each factor comes from, how to choose between them, and the mistakes that cause most of the errors in small-company inventories.

## What an emission factor is

An emission factor converts an activity amount into greenhouse gas emissions. The basic formula is:

**Emissions (kg CO2e) = activity data x emission factor**

Activity data is what you can measure or find on an invoice: litres of diesel, kWh of electricity, kilometres travelled, tonnes of waste. The factor is the kg of CO2e released per unit. The GHG Protocol Corporate Standard is the framework most inventories follow, and it expects factors to be appropriate, documented and consistent.

## The main free sources

### UK Government GHG Conversion Factors (DEFRA/DESNZ)

The UK government publishes a spreadsheet of conversion factors for company reporting, updated yearly. It covers fuels, refrigerants, business travel, freight, water, waste, materials and more. Many European companies use it because it is free, well documented and broad. Check the latest edition each year and note which one you used.

### Residual mix (AIB)

The Association of Issuing Bodies publishes the European Residual Mixes each year. Under the GHG Protocol Scope 2 Guidance, a market-based figure should use supplier-specific factors or contracts where you have them. If you have none, the residual mix is the best available fallback. It avoids counting renewable electricity twice. For the full method, see the article on Scope 2 market-based calculations once published, or the overview in [Scope 1, 2 and 3 emissions explained](/blog/scope-1-2-3-emissions-explained/).

### National grid factors

For location-based electricity, use the average factor of the grid where you consume power. Many countries publish one through an environment agency or ministry. In Italy, ISPRA publishes national electricity emission factors. The IEA also provides country factors, but its detailed datasets are usually paid, so check your licence before relying on them.

### Supplier and utility data

Your electricity or gas supplier may state a specific factor on the bill or on its website. This can be valid for market-based reporting if it is a contractual, verifiable figure. Keep a copy of the document.

### Spend-based databases for Scope 3

When you only have money spent, environmentally extended input-output databases such as EXIOBASE or the US EPA USEEIO models give factors per currency unit. They are rough, so treat the result as an estimate and label it so.

## How to choose a factor: a short checklist

- Match the **activity unit** exactly (litres vs kWh vs kg).
- Match the **fuel or material type** (diesel vs petrol, average car vs medium diesel car).
- Match the **country and year** as closely as you can.
- Check whether the factor includes **well-to-tank** emissions. Report direct combustion and upstream parts separately, or follow one consistent rule.
- Check the **gases and GWP basis** (for example IPCC AR5 or AR6) and keep it the same across the inventory.
- Prefer one source per category over mixing several.

## Worked example

A small site burns 2,000 litres of diesel in a generator and uses 40,000 kWh of grid electricity.

- Diesel: find the DEFRA factor for diesel in kg CO2e per litre. Multiply by 2,000. The result is your Scope 1 figure.
- Electricity, location-based: take the national grid factor in kg CO2e per kWh and multiply by 40,000.
- Electricity, market-based: if you hold no certificates, take the residual mix for your country and multiply by 40,000.

In a table, record the activity, unit, factor value, source name, edition year and date accessed. The numbers change each year, so always read them from the current publication and never copy them from an old article.

The same logic applies to travel. For flights, car and rail, see [Scope 3 business travel and commuting: a simple calculation](/blog/scope-3-business-travel-commuting-emissions-calculation/).

## Common mistakes

- Using an old factor set without saying so.
- Mixing location-based and market-based factors in the same total.
- Applying a per-kg factor to litres, or a per-tonne factor to kg.
- Using a UK-specific grid factor for a plant in another country.
- Not recording the source, so an auditor or customer cannot repeat the result.
- Updating factors mid-year without restating the comparison year.

## Frequently asked questions

### Where can I get free emission factors?

The UK DEFRA/DESNZ conversion factors, the AIB residual mix, and your national environment agency are the main free options. The US EPA publishes its own emission factors hub for US-based activities.

### How often should I update emission factors?

Update them once a year when a new edition is published, and apply the edition that matches your reporting year. Record the version used so year-on-year changes can be explained.

### Can I use DEFRA factors outside the UK?

For fuels and materials, yes, because the chemistry does not change by country. For electricity, use a factor for the country where the power is consumed, not the UK grid.

## How the template helps

The GHG Inventory Calculator in Excel has a factor table where you enter the source, edition and unit once, and every Scope 1, 2 and 3 line pulls from it. That keeps your documentation consistent and makes the yearly factor update a single-sheet change. You can find it on the [templates page](/templates/).
