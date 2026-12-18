# Week 9 Report: Fair Housing Compliance

## Goal
Find listing text that may show a preference for or against people in a protected class.
Rule of thumb: describe the property, not who should live there.

## What I built
- `compliance_checker.py`: 19 phrase rules in 8 categories (familial status, disability,
  race/national origin, religion, sex/marital status, age, source of income, catch words).
- Three levels:
  - **error**: must be fixed; the listing is rejected
  - **warning**: a person reviews it
  - **info**: published, with a suggestion
- Each flag has the phrase, its position, a message, and a suggested fix.
- `submission_example.py`: shows the flow (rejected / pending review / published).
- `fair_housing_guide.md`: the rules explained for the team.
- `tests/test_week9.py`: 48 tests.

## Results on labeled sentences
| Metric | Result | Goal |
|---|---|---|
| Recall (violations caught) | 25 / 25 = **100%** | 100% |
| Precision | 25 / 25 = **100%** | > 80% |

I wrote the rules and the test sentences myself, so these numbers are optimistic.


## Results on 1,000 real listings
First run:
| Level | Count | Main category |
|---|---|---|
| error | 4 | familial status ("adult community") |
| warning | 24 | age (22, e.g. "55+ community"), catch words (2) |
| info | 43 | "master bedroom" |

I reviewed every error and warning by hand:
- **All 4 errors were false alarms.** Each one was "active adult community" in a 55+
  community (Del Webb, Sun City, Laguna Woods). Qualifying senior housing may limit age,
  so these are not clear violations. Real precision on errors: 0 / 4.
- **All 24 warnings were right to send to review**: 22 senior communities, one "safe
  neighborhood", and one "exclusive community of just 119 homes".

Fix: if the text mentions 55+, 62+, senior, age-qualified, retirement, or "active adult"
(an industry term for 55+ housing), "adult community" is a warning instead of an error.

After the fix:
| Level | Count |
|---|---|
| error | 0 |
| warning | 28 |
| info | 43 |

A new test sentence checks this ("Premier 55+ active adult community with golf.").

Lesson: hand-written test sentences gave 100% precision, but real listings showed the rule
was too strict. Real data finds problems that my own tests missed.

## Design choices
- Rules, not a trained model: violations are rare, and every flag must be easy to explain.
- Phrases, not single words: "family room" and "wheelchair ramp" are not flagged.
- A place of worship as a landmark ("near the church") is info, not an error.
- California's source-of-income rule ("no Section 8") is an error, because the data is from California.

## Limitations
- A word list is never complete; new wording or typos will pass.
- Rules only see the matched phrase, not the whole context.
- One person wrote the rules and the test sentences.
- This is not legal advice; a person reviews every flag.