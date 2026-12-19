# Writing economics and finance slides in English

Use this guide for English decks and the English half of bilingual work. It adapts the reasoning and editing practices of Super Econ Writing to a screen and an oral presentation. The guide is self-contained. Take the facts and terminology from the assigned paper.

## Build a comparison the audience can follow

Before drafting, recover the unit, outcome, exposure, date, reference group and source exhibit. Keep a single record for both languages. A change in the question can change the unit. A bank sets a credit limit, a firm draws on it, and a register records the balance. Give each action to the right subject.

- **A change in opportunities.** Following Bai and Jia, explain which option disappeared, who stood to lose more, and how the pre-existing difference can be measured. State what happened to each group over the same interval. Introduce the interaction term after the comparison is clear.
- **A persistent difference.** Following Chen, Kung and Ma, begin with the observed pattern and the time separating the two measurements. Define the historical measure and its denominator. Give a competing account a prediction that could distinguish it. Present a mechanism only when the evidence speaks to that prediction.
- **A descriptive figure.** Name the observation behind a point and the quantity encoded by its color. Explain the relevant comparison in the graph. Keep an unconditional correlation separate from a contrast holding a variable fixed. A dot for a ZIP code supports a statement about places. Individual behavior requires individual evidence.

Use the relevant move on each slide. One figure may require only the third. Historical examples, figures and conclusions stay with their own papers.

## Give each part of the slide one job

| Element | What to write |
|---|---|
| Tab | A short search term such as “Loan renewals” or “Income rank”. Keep the same terms across parallel pages. |
| Heading | In sentence case, state the finding that the exhibit supports. Use a genuine question for a puzzle or an exercise. Preserve official titles and their punctuation. |
| Lead | Supply the missing comparison, scale or time window. One or two sentences usually suffice. Let the lead advance the title. |
| Formula | First name the decision or measurement. After the equation, interpret the focal term in words, including the omitted group or baseline. |
| Figure and table | Keep the source number, units, uncertainty and denominator close to the estimate. Explain one informative contrast. Let the display carry the other values. |
| Next slide | Start with the implication that creates a need for the next test. When the sample or estimand changes, say so at that point. |

## Write for speech without weakening the claim

Use a decision maker for a choice, a record for what was counted and an estimate for a fitted contrast. In a seminar on another author's paper, use the authors' names, “the authors” or the relevant variable. Keep “I” and “we” consistent with the speaker. Use the past tense for dated events and completed estimates, the present for a figure, a rule still in force or a model implication.

Use “was higher” for a level difference, “rose” for a change and “rose by more” for a difference in changes. A causal verb requires an identification argument. State a relevant assumption beside the result it qualifies. Report a prediction as a prediction. Do not add a generic caveat to each claim.

Replace introductory filler with the fact the audience needs. Use ordinary verbs such as borrow, lend, renew, enter, file and hire. Keep the technical term when it identifies the object. Read the sentence aloud. Restore missing subjects, articles and plurals after translation. Keep related clauses together. Avoid literal translations of Chinese topic headings, strings of nouns, slogans, empty contrasts and repeated fragments.

## Worked examples

The following numbers are hypothetical. Use them only to learn the form of the argument.

- **Credit access.** “Banks approved 68% of applications from repeat borrowers and 60% from first-time borrowers.” Applications supply the denominator. A claim about all firms would require evidence on firms that never applied.
- **Pricing.** “After the rule changed, loan spreads fell by 35 basis points at exposed banks and by 15 at other banks. The decline was 20 basis points larger at exposed banks.” Name the two groups before using the regression coefficient.
- **An imprecise estimate.** “The estimated increase in investment was 1.2 percentage points. The 95% confidence interval ran from −0.4 to 2.8 points.” Keep the interval when its width changes the interpretation.
- **Model prediction.** “With linear demand and constant marginal cost, the monopolist passes half of a cost increase through to buyers.” Keep the assumptions that generate the prediction.

## Reconcile both versions

Check sign, period, population, group order, aggregation, source column, benchmark and strength of inference. A move from 4% to 5% is 1 percentage point, 100 basis points or 25% relative to 4%. An income rank moving from the 30th to the 41st percentile rises by 11 percentile points. With a natural-log regressor, a 10% increase changes the regressor by ln(1.10). For ln(1 + x), recover the starting value. Check each conversion against the original exhibit.

Use `lang` set to `en` for English controls and dates. Author all headings, prose, tabs, chart labels and alternative text in English. Use separate JSON files for separate languages. Keep the same figure, date, reference group and statistical claim. Break sentences where each language reads naturally. At the default scale, check titles, axis labels, long technical words and the last line of each paragraph. Shorten or split crowded explanations before reducing the type size.

See [English example](../examples/social-capital/lesson-en.json) and [Chinese example](../examples/social-capital/lesson.json).
