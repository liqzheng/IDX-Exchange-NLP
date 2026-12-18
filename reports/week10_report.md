# Week 10 Report: Real Estate NLP API (FastAPI)

## Goal
Put all my NLP parts from weeks 2-9 behind one web API, so other apps
(for example a website or the Week 11 demo) can use them with a simple HTTP call.

## What I built
| File | What it does |
|---|---|
| `api/models.py` | Request and response formats (Pydantic). Bad input gets a 422 error. |
| `api/cache.py` | `TTLCache` (answers saved for 10 min, max 1000) and `RateLimiter` (10 requests per second per IP). |
| `api/services.py` | Loads all week 2-9 tools once, and runs search (parse -> filter -> rank -> summarize). |
| `api/main.py` | The FastAPI app: 9 endpoints, rate limit, timing, logging, cache. |
| `tests/test_week10.py` | 18 tests with small fake data (BM25 mode, so no model download). |
| `Dockerfile.api`, `requirements-api.txt`, `.dockerignore` | Run the API in Docker. MLS data is not put in the image. |

## Endpoints
| Method | Path | Uses |
|---|---|---|
| GET | `/health` | Is the server up? |
| POST | `/parse-query` | Week 7 query parser -> filters + safe SQL |
| POST | `/classify-intent` | Week 4 intent model |
| POST | `/understand-query` | Week 7 parser + Week 8 answerability |
| POST | `/search` | Parser + filters + semantic ranking (Week 5) + summary (Week 8) |
| POST | `/extract-entities` | Weeks 2-3 entities, amenities, signals |
| POST | `/summarize` | Week 8 summarizer |
| POST | `/check-compliance` | Week 9 Fair Housing checker |
| GET | `/stats` | Requests, latency, cache hits, rate-limited count |

FastAPI also makes a docs page at `/docs` for free. I checked it: all 9 endpoints show up.

## Test results
- `pytest tests/test_week10.py`: **18 passed** (7.8 s).
- Tests cover: input checks (422), SQL injection stays in params, filters, no-result tips,
  cache hit, rate limit (429), stats, docs, and cache expire/evict.

## Real run (my 1,000 listings, semantic search)
**1. Strict search:** "3 bed under 700k in Irvine with a pool"
- Filters parsed right: price_max 700000, bedrooms 3, city Irvine, amenities [pool].
- 0 results. Irvine is expensive, so this is believable.
- The API gave tips: raise the price, allow fewer bedrooms, try a nearby city, or drop an amenity.

**2. Looser search:** "3 bed homes with a pool under 1.5M"
| City | Beds/Baths | Price | Score |
|---|---|---|---|
| Quartz Hill | 3 / 2 | $565,000 | 0.578 |
| Moreno Valley | 3 / 2 | $525,000 | 0.563 |
| Boulder Creek | 3 / 4 | $1,349,000 | 0.499 |
All 3 match the filters, and each one comes with a short summary.

**3. Compliance:** "Perfect for singles! Adults only." -> not compliant, 2 errors
(familial_status), each with a fix suggestion.

**4. Speed and cache**
| Request | Time |
|---|---|
| First search (loads model + listings) | about 12 s |
| Same search again (from cache) | 0.0035 s |
- `/stats` after this: cache hits 1, misses 1.
- The first start was slower (avg 24 s) because the model had to download. Later starts load it from disk.

## Problems I found
1. **"Pool size lot" is not a pool.** The Moreno Valley home says "Pool size lot",
   which means the yard is big enough to build a pool. My amenity filter only looks
   for the word "pool", so it was counted. Fix idea: a small rule for phrases like
   "pool size", "room for a pool", "no pool".
2. **Cold start is slow.** The first search takes about 12 s. Fix idea: load the model
   when the server starts, not on the first request.
3. **Cache is in memory.** It is lost on restart and not shared between servers.
   For real use I would move it to Redis.

## Not done yet
- I have not built and run the Docker image yet (`docker build -f Dockerfile.api -t nlp-api .`).
- No login or API key on the endpoints.

## Next (Week 11)
Build a small Streamlit demo that calls this API.
