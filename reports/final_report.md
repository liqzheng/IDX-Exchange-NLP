# Final Report: Natural-Language Search and Listing Intelligence for Real Estate

IDX Exchange NLP Internship (12 weeks) · Liqiong (Ella) Zheng · December 2026
Code: github.com/liqzheng/IDX-Exchange-NLP

## 1. The problem
Home buyers think in sentences: "3 bed under 700k in Irvine with a pool".
MLS databases think in columns: city, bedrooms, price, and a long free-text
"remarks" field. Most of the useful detail (pool, granite, move-in ready, seller
financing) lives only in that free text.

My goal was to build the pieces that connect the two:
1. understand what a buyer typed,
2. understand what a listing says,
3. find good matches,
4. show results in a short, safe, and fair way,
5. make all of it usable by other apps.

## 2. Data
- Three MLS tables from IDX Exchange: `rets_property`, `rets_openhouse`, `california_sold`.
- I worked mostly with a **1,000-listing sample** of active California listings.
- Raw data is not in the GitHub repo (program rule). Only code, tests, and reports are public.

## 3. The system, week by week
The project grew like a pipeline. Each week reused the earlier weeks.

    Buyer query ──> parse filters (W4) + intent (W7) + answerability (W8)
                         │
                         ▼
    Listings ──> clean (W2) ──> entities (W3) + signals (W6) ──> semantic index (W5)
                         │
                         ▼
              ranked results + summaries (W8) + Fair Housing check (W9)
                         │
                         ▼
              FastAPI service (W10) ──> Streamlit demo (W11)

**Week 1: Data and vocabulary.** Loaded the MLS tables, built a taxonomy of 224
real-estate terms (checked against the data, about 99% of terms appear in real
listings), and wrote 91 sample buyer queries with many cities and phrasings.

**Week 2: Text cleaning.** Remarks contain HTML, odd unicode, and many abbreviations
("3br/2ba", "w/", "sq ft"). I wrote a cleaner that makes the text consistent, so later
steps can match words reliably.

**Week 3: Entity extraction.** Rules that read bedrooms, bathrooms, price, and square
feet from text, including number words ("three bedroom"), fractional baths ("2.5"),
and hyphens ("3-bedroom"). I built a labeled set and did error analysis.

**Week 4: Query parser.** Turns a buyer query into filters (price, beds, baths, city,
amenities) and then into **parameterized SQL**. User text never goes into the SQL
string, so SQL injection does not work. 89 of 91 sample queries were parsed correctly.

**Week 5: Semantic search.** Sentence embeddings + FAISS. Compared with BM25 keyword
search. FAISS lookup is under 1 ms, but encoding the query takes about 160 ms on my
laptop CPU (target was 100 ms). Precision@5 was 0.30 under a strict rule.
Semantic search is weak on numbers and exact words, so filters are still needed.

**Week 6: Signal extractor.** One class that returns entities plus amenities, condition
("move-in ready"), financing ("seller financing"), and location signals. Compared with
the database columns: bedrooms agree 87%, bathrooms 70%, price 39%.

**Week 7: Intent classifier.** TF-IDF + logistic regression on 205 labeled queries:
browsing, researching, or high intent. Accuracy 0.85 on the test set and
0.81 +/- 0.04 with 5-fold cross-validation. Low-confidence answers become "uncertain".

**Week 8: Summaries and answerability.** Extractive summaries: a fixed first sentence
(beds, baths, city, price), the main highlights, and the best sentence from the remarks.
On 1,000 listings: mean 37 words, max 57. I also added an answerability check that says
when a query asks for data we do not have (for example school ratings).

**Week 9: Fair Housing compliance.** 19 rules that flag risky phrases ("adults only",
"perfect for singles", "no children") as error, warning, or info, with a suggestion.
On 46 labeled cases: 100% precision and recall. On 1,000 real listings the first version
gave 4 errors, and all 4 were false alarms in legal 55+ communities. I added a context
check for senior housing, and the result became 0 errors, 28 warnings, 43 info.

**Week 10: API.** A FastAPI service with 9 endpoints (search, parse, intent, understand,
extract, summarize, compliance, health, stats), input checks, a rate limit (10 requests
per second), an in-memory cache, logging, auto docs at `/docs`, and a Dockerfile.

**Week 11: Web demo.** A Streamlit page with 3 tabs: Search, Analyze a listing, and
Metrics. It does no NLP itself; it only calls the API.

## 4. Key results
| Area | Result | Note |
|---|---|---|
| Query parsing | 89 / 91 correct | Tuned on the same queries, so optimistic |
| Semantic search speed | < 1 ms search, ~160 ms encoding | 100 ms target not met |
| Semantic search quality | Precision@5 = 0.30 | Strict rule, 50 judged pairs |
| Entities vs database | beds 87%, baths 70%, price 39% | Many are convention differences |
| Intent classifier | 0.81 +/- 0.04 (5-fold CV) | 205 queries, one labeler |
| Summaries | mean 37 words, max 57 | ROUGE-L not finished |
| Fair Housing | 100% on 46 cases; 0 errors on 1,000 listings | Cases written by me |
| API cache | 12 s -> 0.0035 s for a repeated search | First call loads the model |
| Tests | 299 passed, 94% coverage of library code | Run scripts not counted |

## 5. Live example (from the demo)
Query: "3 bed homes with a pool under 1.5M"
- Intent: high_intent_inquiry (75%). Answerable: yes.
- Filters: price_max 1,500,000, bedrooms 3, amenities [pool].
- 5 results, for example: Quartz Hill, 3 bed / 2 bath, $565,000, score 0.58.
  "3 bed, 2 bath home in Quartz Hill listed at $565,000. Highlights: pool and
  recessed lighting. ..."

## 6. What went wrong and what I learned
1. **Testing on real data finds real bugs.** My own test cases passed 100%, but the first
   real scan of 1,000 listings found false alarms (55+ communities) and 278-word
   "summaries" (remarks with no periods). Both were fixed only because I checked real data.
2. **Keywords are not meaning.** "Pool size lot" (room for a pool) and "community pool"
   (shared pool) both count as "pool". A small classifier or more context rules would help.
3. **Rules and models work together.** Rules are exact and explainable (prices, SQL,
   compliance). Models handle fuzzy meaning (semantic search, intent). The system uses both.
4. **Honest numbers matter.** Several results are optimistic (tuned and tested on the same
   data, small sets, one labeler). I wrote this next to each number.
5. **Engineering details.** Version conflicts (NumPy 1 vs 2), caching, rate limits, and
   tests that run without downloading models were a big part of making it work.

## 7. Limitations
- Only a 1,000-listing sample was used.
- Evaluation sets are small and labeled by one person.
- City validation uses cities from the sample only.
- Week 8 ROUGE-L and human ratings are not finished.
- The API has no login, and the cache is lost on restart.
- Not deployed online; the Docker image was not tested end to end.

## 8. Future work
1. Run the pipeline on the full database and measure again.
2. Get a second person to label data, and report agreement.
3. Replace amenity keywords with context rules or a small classifier.
4. Speed up query encoding (smaller model, or cache common queries) to reach 100 ms.
5. Hybrid search: combine BM25 and semantic scores.
6. Deploy the API and demo, with an API key and a Redis cache.

## 9. How to run
See `README.md`. Short version:

    pip install -r requirements.txt -r requirements-api.txt -r requirements-demo.txt
    pytest -q
    uvicorn api.main:app            # terminal 1
    streamlit run demo/app.py       # terminal 2
