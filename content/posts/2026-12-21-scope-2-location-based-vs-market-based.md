---
title: Scope 2 Location-Based vs Market-Based: Which to Report
slug: scope-2-location-based-vs-market-based
date: 2026-12-21
description: Scope 2 location-based vs market-based: what each figure means, when to report which, and a worked example with guarantees of origin for a small company.
hook: Two Scope 2 numbers, one meter reading
image: pin_scope-2-location-based-vs-market-based.jpg
hero: hero_scope-2-location-based-vs-market-based.jpg
product: https://payhip.com/b/2vCKd
product_name: GHG Inventory Calculator Excel Template (Scope 1, 2 & 3)
---
**Scope 2 location-based vs market-based:** report both. The GHG Protocol Scope 2 Guidance asks companies with operations in markets that offer contractual instruments to report both figures. The ESRS E1 standard under CSRD also asks for both. If you must pick one for internal tracking, use location-based to see your real grid exposure. Use market-based to show the effect of your electricity purchasing choices.

The two figures start from the same data, your kWh from invoices or meters. They differ only in the emission factor applied to those kWh.

## What each method measures

**Location-based** uses the average emission factor of the grid where the electricity is consumed. It answers: how carbon-intensive is the grid I draw from? Your purchasing contract makes no difference to it.

**Market-based** uses the factor linked to what you bought. In order of preference, this is usually:

- a supplier-specific factor or contract for a named source;
- energy attribute certificates, such as guarantees of origin (GOs) in Europe or RECs in North America;
- the supplier's own mix, if it is disclosed;
- the residual mix, which is the grid mix left after all certificates have been claimed.

If none of these is available, the Scope 2 Guidance says to use the residual mix, or the location-based factor as a fallback and disclose it.

## Worked example (illustrative numbers)

A small manufacturer in Italy uses **200,000 kWh** a year. The factors below are made up to show the method. Take real ones from official sources (see [where to find emission factors](/blog/where-to-find-emission-factors-ghg-inventory/)).

**Location-based**

- Grid average factor: 0.25 kg CO2e/kWh (illustrative)
- 200,000 × 0.25 = 50,000 kg = **50.0 t CO2e**

**Market-based**

- The company bought GOs for 120,000 kWh. Factor: 0 kg CO2e/kWh.
- The remaining 80,000 kWh have no certificate, so the residual mix applies: 0.45 kg CO2e/kWh (illustrative).
- 80,000 × 0.45 = 36,000 kg = **36.0 t CO2e**

Result: 50.0 t location-based and 36.0 t market-based. The residual mix is higher than the grid average because the certified green share has been removed from it. That is why uncertified electricity can look worse on a market-based basis.

## Which one to report

- **CSRD / ESRS E1:** gross Scope 2 in both location-based and market-based terms.
- **GHG Protocol corporate reporting:** both, where contractual instruments exist in your market.
- **Customer or bank questionnaires:** read the question. If it does not say, give both and label them.
- **Internal targets:** pick one method and keep it for the whole series, otherwise your trend line is meaningless.

For VSME or other frameworks, check the current wording of the disclosure you are answering. Do not assume one method is accepted.

## Common mistakes

- **Reporting only the lower number.** Showing only market-based because it is smaller hides the grid reality.
- **Counting certificates twice.** A GO must be cancelled for your use in the reporting year and must not be resold.
- **Mismatched years.** Use certificates and factors for the same period as the consumption.
- **Using a zero factor for "green tariff" without evidence.** Ask the supplier for GO cancellation proof or a documented factor.
- **Mixing methods across years.** Changing the method between years without restating breaks the comparison.
- **Ignoring other energy.** District heating, steam and cooling count in Scope 2 too.

## A short checklist

1. List every site and its annual kWh from invoices or meters.
2. Apply the location-based grid factor for the country and year.
3. List contracts and certificates held, with volumes and dates.
4. Apply the certificate or supplier factor to the covered kWh, and the residual mix to the rest.
5. Record sources and years of all factors.
6. Report both totals and state the method used for targets.

For how Scope 2 fits next to the other scopes, see [Scope 1, 2 and 3 emissions explained](/blog/scope-1-2-3-emissions-explained/).

## Frequently asked questions

### Which Scope 2 method is better, location-based or market-based?

Neither is better. They answer different questions. Location-based shows grid exposure and market-based shows the effect of your purchasing choices. Frameworks that follow the GHG Protocol ask for both.

### Do guarantees of origin reduce my Scope 2 emissions?

They reduce the market-based figure when they are valid, cancelled on your behalf and match your consumption period. They do not change the location-based figure.

### What is the residual mix?

The residual mix is the electricity mix left after the certificates sold to other buyers have been removed. It is the market-based factor to use when you hold no certificates or supplier-specific data.

## How the template helps

The GHG Inventory Calculator Excel Template (Scope 1, 2 and 3) has a Scope 2 sheet where you enter kWh per site, a grid factor and certificate volumes. It returns the location-based and market-based totals side by side. It also keeps a source and year column for each factor, so the figures are easy to trace when a customer or auditor asks. You can find it on the [templates page](/templates/).
