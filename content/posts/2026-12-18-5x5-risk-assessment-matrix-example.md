---
title: 5x5 Risk Assessment Matrix: Worked Example for HSE
slug: 5x5-risk-assessment-matrix-example
date: 2026-12-18
description: How a 5x5 risk assessment matrix works: scales, scoring bands, a worked example with controls and residual risk, common mistakes and a short FAQ.
hook: A risk score is only as good as its scales
image: pin_5x5-risk-assessment-matrix-example.jpg
hero: hero_5x5-risk-assessment-matrix-example.jpg
product: https://payhip.com/b/nKh3L
product_name: Risk Assessment Template Excel: 5x5 HSE Risk Register (HIRA / JSA)
---
A **5x5 risk assessment matrix** scores each hazard on two scales from 1 to 5: how likely the harm is, and how severe it would be. You multiply the two numbers to get a risk rating from 1 to 25. You then compare that rating with your action bands (for example low, medium, high, extreme) to decide what must be done and how fast. The matrix does not remove judgment. It makes the judgment visible, consistent and easy to review.

This article shows the scales, a worked example with controls and residual risk, and the mistakes that make a risk register useless.

## The two scales

There is no single official 5x5 scale. ISO 45001 requires you to assess risks, but it does not prescribe a matrix. Define your own, write it down, and use it the same way everywhere. A common layout:

**Likelihood**

- 1 Rare: not expected to happen in normal operation
- 2 Unlikely: could happen, but has not happened here
- 3 Possible: could happen occasionally
- 4 Likely: expected to happen at some point
- 5 Almost certain: happens regularly

**Severity**

- 1 Negligible: first aid at most
- 2 Minor: medical treatment, short recovery
- 3 Moderate: lost-time injury or reversible health effect
- 4 Major: permanent disability or serious injury
- 5 Catastrophic: fatality or multiple serious injuries

Add a column for environmental or property damage if your register covers them. Keep the wording tied to things people can recognise, not abstract adjectives.

## Score bands and what they trigger

A typical set of bands is shown below. Treat the cut-offs as an example and set your own.

- **1-4 Low:** manage with routine controls, review at the normal interval
- **5-9 Medium:** add controls where reasonably practicable, assign an owner
- **10-16 High:** do not start or continue the task until additional controls are in place and a manager has accepted the plan
- **17-25 Extreme:** stop. Redesign the task or eliminate the hazard

The bands matter more than the numbers. A rating without a required action is decoration.

## Worked example: trench excavation near buried services

Task: digging a cable trench on a small site where drawings show buried services nearby.

- **Hazard:** contact with a live buried cable during mechanical excavation
- **Initial risk:** likelihood 4 (drawings are old, services are not marked) x severity 5 (electrocution) = **20, extreme**

Now apply the hierarchy of controls, from the most effective to the least:

1. **Elimination:** reroute the trench away from the service corridor if the design allows it
2. **Substitution:** replace the machine with hand excavation within the marked tolerance zone
3. **Engineering:** locate and mark services with a detector before digging, and use a safe-dig permit
4. **Administrative:** a briefing, a banksman, and a stop-work rule if an unmarked service appears
5. **PPE:** insulated gloves and boots as the last layer, not the main control

With locating, hand digging near services and a permit in place, likelihood drops to 2. Severity stays at 5, because if the cable is hit the outcome is still fatal. **Residual risk = 2 x 5 = 10, high.** That still needs a named owner and management acceptance. Many teams wrongly assume that any control brings the risk to "low".

A second, simpler row: manual handling of cement bags. Initial likelihood 4 x severity 2 = 8 (medium). With pallet delivery and a trolley, likelihood becomes 2, so residual risk is 2 x 2 = 4 (low).

## Columns every risk register needs

- Task or activity and location
- Hazard and who could be harmed
- Existing controls
- Initial likelihood, severity and score
- Additional controls, with the hierarchy level
- Residual likelihood, severity and score
- Action owner, due date and status
- Review date

The owner and due date are what turn an assessment into a management tool. Overdue actions are one of the most useful signals you can report. They fit well with the approach in [leading vs lagging HSE indicators](/blog/leading-vs-lagging-hse-indicators/).

## Common mistakes

- **Scoring severity by what usually happens.** Score the credible worst outcome, not the average one.
- **Letting residual severity fall.** Controls usually reduce likelihood. Severity only changes if you eliminate or substitute the hazard.
- **Relying on PPE and instructions.** If most of your controls are administrative, look higher up the hierarchy.
- **Using different scales on different sites.** Scores then cannot be compared.
- **Never reviewing.** Update the register after an incident, a change in method or equipment, and at fixed intervals. Incident data from [LTIFR and TRIR](/blog/how-to-calculate-ltifr-and-trir/) can show where your likelihood scores were too optimistic.

## Frequently asked questions

**What is a 5x5 risk matrix?**
It is a grid with five likelihood levels and five severity levels. Multiplying the two gives a score from 1 to 25, which is mapped to a risk band that sets the required action.

**What is a good residual risk score?**
There is no universal number. It depends on your own bands. Most organisations aim for medium or low after controls, and require explicit management acceptance for anything left high.

**What is the difference between HIRA and JSA?**
HIRA (hazard identification and risk assessment) covers the whole operation and sits in a register. A JSA (job safety analysis) breaks one task into steps and lists the hazards and controls for each step. A JSA often uses the same matrix.

## How the template helps

The [Risk Assessment Template (5x5 HSE Risk Register)](/templates/) puts this structure into one Excel workbook. It has editable likelihood and severity scales, automatic scoring and banding, a hierarchy-of-controls column, residual risk, and owner and due-date tracking that flags overdue actions. You can start from your own task list instead of designing the sheet from scratch.
