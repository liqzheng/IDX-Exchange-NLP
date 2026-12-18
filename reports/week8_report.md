# Week 8 Report: Listing Summaries and Answerability

## Goal
Turn a long listing description into 2-3 sentences a buyer can read at a glance.

## How a summary is built
1. **Facts**: beds, baths, city, and price from the MLS fields. If a field is empty,
   the Week 3 extractor fills it from the text.
2. **Highlights**: the first 2 features found with the Week 1 taxonomy.
3. **Key sentence**: the best sentence from the remarks. New features add points;
   sales talk ("Welcome home!", "Call the agent") and repeated features lose points.

I chose extractive summaries (picking real sentences) because a generative model can
invent features that the listing does not have.

Example (real listing):
> 3 bed, 2 bath home in Granada Hills listed at $950,000. Highlights: open floor plan and
> garage. The lot is about 10,000 Sq Ft so there is room to add another ADU.

## Results on 1,000 listings
| Metric | Result |
|---|---|
| Summaries with a price | 1,000 / 1,000 |
| Summaries with highlights | 949 / 1,000 |
| Length | 37 words on average, 57 at most |

## Bug found and fixed
Some remarks have no periods, so the whole text was one "sentence" and a summary was 278
words long. Now sentences over 40 words are skipped; if all are too long, the first one is
cut to 25 words with "...". A test checks this.

## Evaluation (in progress)
- ROUGE-L against 30 hand-written reference summaries (10 dev, 20 test), compared with a
  "first two sentences" baseline. Goal: F1 > 0.4. Result: TODO.
- Human ratings of 20 summaries (accurate, readable, useful; 1-5). Result: TODO.

## Answerability layer
- Before the search: says when a query is not about real estate, has invalid data
  (for example a city that does not exist), or asks for something the database can't
  filter (schools, HOA, commute, crime, taxes).
- After the search: if there are no results, suggests what to change (raise the price,
  try a nearby city, drop an amenity).

## Limitations
- Highlights only come from taxonomy terms.
- Sentence splitting is simple and can fail on unusual punctuation.
- The "not supported" list is hand-made and incomplete.