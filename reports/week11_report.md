# Week 11 Report: Streamlit Demo

## Goal
Week 10 gave us an API, but only programmers can use it (curl + JSON).
This week I built a simple web page so anyone can try the system.

## How it works
The page does no NLP itself. It sends the user's text to the Week 10 API
and shows the JSON answer as cards, tables, and colors.
So the NLP lives in one place (the API), and any front end can reuse it.

    Browser (Streamlit, port 8501)  --HTTP-->  FastAPI (port 8000)  -->  Weeks 2-9 code

## What I built
| File | What it does |
|---|---|
| `demo/app.py` | Streamlit app with 3 tabs. One helper `call_api()` handles all requests and errors (no connection, 422, 429, 503). |
| `tests/test_week11.py` | 4 tests. A fake API (patched `requests`) + Streamlit `AppTest`, so no server is needed. |
| `requirements-demo.txt` | streamlit, requests, and pinned numpy 1.26.4 / pyarrow 17.0.0. |

## The 3 tabs
| Tab | API calls | Shows |
|---|---|---|
| Search | `/understand-query`, `/search` | intent, "can we answer it", response time, parsed filters, listing cards with summary and score |
| Analyze a listing | `/summarize`, `/extract-entities`, `/check-compliance` | side by side: original text with problem phrases marked (red/yellow/blue) vs. short summary; Fair Housing table; extracted info |
| Metrics | `/stats` | requests, average response, cache hit rate, rate-limited count, requests per endpoint chart |

## Results (real data, my laptop)
**Search:** "3 bed homes with a pool under 1.5M", top 5
- Intent: high_intent_inquiry (75%). Answerable: yes. Response: 428 ms.
- Filters: price_max 1,500,000, bedrooms 3, amenities [pool].
- 5 listings found: Quartz Hill $565K (0.58), Moreno Valley $525K (0.56),
  Boulder Creek $1.349M (0.50), Visalia $380K (0.49), Murrieta $365K (0.49).
- One page now uses Weeks 4, 5, 7, and 8 together.

**Analyze a listing:** sample text with "Perfect for singles! Adults only."
- 2 errors found and marked in red.
- Extracted: 3 bed, 2 bath, 1,850 sqft, pool, granite countertops, move-in ready, seller financing.
- Summary: 22 words. The sample was already short (21 words), so the summary is not shorter.
  Real listings are often 100-200 words, where the summary helps much more.

**Metrics:** 14 requests, 0 rate-limited. (Cache speed-up was measured in Week 10:
about 12 s -> 0.0035 s for the same search.)

**Tests:** `pytest tests/test_week11.py` -> 4 passed.

## Problems I found
1. **Amenity words are not enough.** Two "pool" results are not really private pools:
   - Moreno Valley: "Pool size lot" = room to build a pool.
   - Murrieta: "access to the community clubhouse and pool" = shared pool.
   Fix idea: rules or a small classifier for "pool size", "community pool", "no pool".
2. **Version conflict.** The newest pyarrow needs NumPy 2, but torch 2.2.2 and faiss
   need NumPy 1.x. Fix: pin pyarrow 17.0.0 in `requirements-demo.txt`.
3. **Extra calls.** Each page refresh calls `/health` and `/stats`, so they get the most
   requests. This is fine for a demo, but could be cached.

## How to run

    uvicorn api.main:app            # terminal 1
    streamlit run demo/app.py       # terminal 2, then open the URL it prints

## Not done yet
- Not deployed online (would need the model and listings on a server).
- No demo video yet.

## Next (Week 12)
Final report, README update, and preparing for questions.
