# Week 7 Report: Search Query Intent

## Goal
Find out what kind of buyer wrote a search query:
- **browsing**: just looking
- **researching**: wants facts about an area
- **high_intent_inquiry**: ready to buy

## Data
- 205 queries: 91 from Week 1 and 114 new ones.
- The three groups are about the same size: 68, 68, and 69.
- I wrote the new queries with AI help and checked the labels myself.

## Labeling rules
| Intent | Rule |
|---|---|
| browsing | Only a place, a home type, or one feature. No price, no time. |
| researching | Asks about the area: schools, taxes, HOA, prices, trends, safety. |
| high intent | Has a price limit, or words like "open house", "pre-approved", "this weekend". |

Some queries were hard to label. Example: "3 bed homes in Irvine" has details but no price,
so I labeled it browsing.

## Method
- TF-IDF turns each query into numbers. Rare, useful words like "pre-approved" get a higher score.
- Logistic regression learns which words go with which intent.
- The model also gives a confidence. If it is below 0.5, the answer is "uncertain".
- I fixed a bug in the template: it used the wrong order of labels.

## Results
| Test | Score |
|---|---|
| Test set (41 queries) | **0.85** accuracy (goal: 0.80) |
| 5-fold cross-validation | **0.81 ± 0.04** |
| Uncertain on the test set | 2 of 41 |

The test set is small, so the cross-validation score is more reliable.

- "researching" is the easiest: the model got all 13 right.
- Most mistakes are between "browsing" and "high intent".

### Confidence threshold
| Threshold | Uncertain | Right on the rest |
|---|---|---|
| 0.4 | 2% | 83% |
| 0.5 | 14% | 87% |
| 0.6 | 29% | 91% |

A higher threshold gives fewer answers, but more of them are right. I chose 0.5.

## What the model learned
- browsing: "homes in", "houses", "condos"
- high intent: "under", "open", "ready", "approved"
- researching: "how", "best", "average", "schools"

These words match my rules. No city names are on the list, so the model did not learn
"this city = this intent".

## Working with Week 4
One query now gives both the filters and the intent:

| Query | Intent |
|---|---|
| homes in Irvine | browsing (0.92) |
| best school districts in Irvine | researching (0.87) |
| move-in ready 3 bed under 900k in Irvine | high intent (0.98) |

## Mistakes
1. "condos for sale **this week** in Irvine" -> browsing. The model did not see enough time words.
2. "seller financing homes in Fresno" -> browsing. No price, so it looked like browsing.
3. "just looking around Chula Vista" -> researching. Short, casual queries are rare in my data.

## Limitations
- The model only reads the words. It can't see what the buyer does, like saving homes.
- One person labeled all the data, so the labels may be biased.
- 205 queries is a small dataset.

## Next steps
- Add simple signals from the Week 4 parser, like "has a price" or "has a time word".
- Label more short, casual queries.