# IDX Exchange NLP

Natural-language search and listing intelligence for real-estate data
(12-week NLP internship project at IDX Exchange, NLP track).

It turns free-text listing remarks and buyer queries into structured data, finds matching
homes with semantic search, writes short summaries, checks listing text for Fair Housing
problems, and serves everything through a REST API and a small web demo.

Role: NLP Engineer intern · Liqiong (Ella) Zheng

## How the parts fit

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

## What is in this repo
| Folder / file | Content |
|---|---|
| `scripts/week1` | Data loading, taxonomy of real-estate terms, sample query generation |
| `scripts/week2` | Text cleaning (HTML, unicode, units, abbreviations) |
| `scripts/week3` | Entity extraction (bedrooms, bathrooms, price, sqft) |
| `scripts/week4` | Query parser (text -> filters -> parameterized SQL) and schema validator |
| `scripts/week5` | Semantic search (sentence embeddings + FAISS), BM25 comparison, latency benchmark |
| `scripts/week6` | `SignalExtractor`: entities + amenities, condition, financing, location signals |
| `scripts/week7` | Query intent classifier (browsing / researching / high intent) |
| `scripts/week8` | Extractive listing summaries, ROUGE-L, answerability check |
| `scripts/week9` | Fair Housing compliance checker (19 rules, error / warning / info) |
| `api/` | Week 10 FastAPI service: 9 endpoints, cache, rate limit, stats |
| `demo/` | Week 11 Streamlit demo (search, analyze a listing, metrics) |
| `tests/` | pytest tests for every week |
| `reports/` | Reports and evaluation results for each week |
| `Dockerfile.api` | Runs the API in Docker (data is mounted, not copied) |

Raw data, the sample CSVs and generated outputs are **not** in the repo (`data/` is
git-ignored, except `data/schema.json`).

## Setup
Python 3.11 (conda environment recommended).

```bash
pip install -r requirements.txt
pip install -r requirements-api.txt     # API (Week 10)
pip install -r requirements-demo.txt    # web demo (Week 11)
```

Notes:
- On an Intel Mac, newer PyTorch versions are not available, so older pinned versions of
  `sentence-transformers` and `transformers` are used.
- torch 2.2.2 and faiss need NumPy 1.x, so `pyarrow` is pinned to 17.0.0 for Streamlit.

## Run
Run all commands from the project root. The scripts expect the sample data in
`data/processed/` (not included).

```bash
pytest -q                                  # all tests
pytest --cov=scripts --cov=api tests/      # tests + coverage

python scripts/week4/run_week4.py          # parse the sample queries
python scripts/week5/compare.py            # semantic search vs BM25
python scripts/week6/run_week6.py          # extract signals for sample listings
python scripts/week8/run_week8.py          # summaries for sample listings
python scripts/week9/evaluate_compliance.py  # Fair Housing checker on labeled cases
```

API and demo (two terminals):

```bash
uvicorn api.main:app                       # API at http://127.0.0.1:8000 (docs at /docs)
streamlit run demo/app.py                  # web demo, open the URL it prints
```

Docker (API only):

```bash
docker build -f Dockerfile.api -t idx-nlp-api .
docker run -p 8000:8000 -v "$(pwd)/data:/app/data" idx-nlp-api
```

## Results (details in `reports/`)
- **Week 4:** the rule-based query parser handled 89 of 91 sample queries correctly after
  fixes. It was tuned on the same 91 queries, so this is an optimistic number.
  Queries become parameterized SQL (no string concatenation); SQL-injection tests included.
- **Week 5:** semantic search over 1,000 listings. FAISS search takes under 1 ms for 10,000
  vectors, but encoding a query takes about 160 ms on a laptop CPU (target 100 ms, not met).
  Precision@5 on 50 hand-judged pairs was 0.30 under a strict rule (a lower bound).
  Semantic search is weak on numbers ("three car garage") and exact terms ("granite").
- **Week 6:** structured fields agree with the database 87% (bedrooms), 70% (bathrooms) and
  39% (price) of the time; the 90% target was not met, and many mismatches are convention
  differences. Accuracy of the free-text signals was not measured.
- **Week 7:** TF-IDF + logistic regression intent classifier on 205 labeled queries.
  Accuracy 0.85 on a 41-query test set, 0.81 +/- 0.04 in 5-fold cross-validation.
  Predictions below 0.5 confidence are returned as uncertain.
- **Week 8:** extractive summaries for 1,000 listings: mean 37 words, max 57; 1,000/1,000
  include the price. ROUGE-L against hand-written references is not finished yet.
- **Week 9:** 19 Fair Housing rules. 100% precision and recall on 46 labeled cases (written
  by me, so optimistic). On 1,000 real listings: 0 errors, 28 warnings, 43 info notes after
  fixing false alarms on legal 55+ communities.
- **Week 10:** FastAPI service with 9 endpoints. The same search took about 12 s the first
  time (model loading) and 0.0035 s from the cache.
- **Week 11:** Streamlit demo that uses Weeks 4, 5, 7, 8 and 9 through the API.
- **Tests:** 299 tests pass. Coverage of the library code in `scripts/` and `api/` is 94% (run scripts such as `run_week4.py` are not counted).
- Full write-up: `reports/final_report.md`.

## Known limitations
- Only a 1,000-listing sample was used; the full database table was not processed.
- City names for validation come from the sample, so some valid cities are missing.
- Amenity filters match words, so "pool size lot" or "community pool" count as a pool.
- Evaluation sets are small and were labeled by one person.
- The API cache is in memory (lost on restart); there is no login or API key.
