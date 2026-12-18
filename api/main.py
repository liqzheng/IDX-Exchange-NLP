"""Real Estate NLP API (Week 10): one HTTP service for the Week 3-9 components.

Run:  uvicorn api.main:app --reload      Docs: http://127.0.0.1:8000/docs
"""
import json
import logging
import time
from collections import Counter

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .cache import RateLimiter, TTLCache
from .models import (ComplianceResponse, ExtractResponse, IntentResponse, ListingRequest,
                     ParseResponse, QueryRequest, SearchRequest, SearchResponse,
                     SummaryResponse, TextRequest, UnderstandResponse)
from .services import Services, get_services

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("api")

app = FastAPI(
    title="Real Estate NLP API",
    version="1.0.0",
    description="Query parsing, intent, search, extraction, summaries, and Fair Housing checks "
                "for MLS listings (IDX Exchange NLP internship).",
)

cache = TTLCache(ttl=600, max_size=1000)
limiter = RateLimiter(max_requests=10, window=1.0)
stats = {"started": time.time(), "requests": 0, "total_ms": 0.0, "by_path": Counter(),
         "rate_limited": 0}


# ---------- middleware: rate limit + logging + timing ----------
@app.middleware("http")
async def rate_limit_and_log(request: Request, call_next):
    client = request.client.host if request.client else "unknown"
    if not limiter.allow(client):
        stats["rate_limited"] += 1
        return JSONResponse(status_code=429,
                            content={"detail": "Rate limit exceeded: 10 requests per second"})
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    stats["requests"] += 1
    stats["total_ms"] += ms
    stats["by_path"][request.url.path] += 1
    response.headers["X-Process-Time-ms"] = f"{ms:.1f}"
    logger.info("%s %s %s %.1fms", request.method, request.url.path, response.status_code, ms)
    return response


def cached(endpoint, payload, compute):
    """Return a saved answer for the same request, or compute and save it."""
    key = endpoint + json.dumps(payload, sort_keys=True)
    value = cache.get(key)
    if value is None:
        value = compute()
        cache.set(key, value)
    return value


def need_intent_model(svc):
    if svc.intent is None:
        raise HTTPException(status_code=503,
                            detail="Intent model not found; run scripts/week7/train_eval.py first")


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/parse-query", response_model=ParseResponse)
def parse_query(req: QueryRequest, svc: Services = Depends(get_services)):
    """Week 4: question -> filters -> parameterized SQL."""
    def compute():
        filters = svc.parser.parse(req.query)
        valid, errors = svc.validator.validate_query(filters)
        sql, params = svc.parser.to_sql(filters)
        return {"query": req.query, "filters": filters, "valid": valid, "errors": errors,
                "sql": sql, "params": params}
    return cached("/parse-query", req.model_dump(), compute)


@app.post("/classify-intent", response_model=IntentResponse)
def classify_intent(req: QueryRequest, svc: Services = Depends(get_services)):
    """Week 7: browsing, researching, high_intent_inquiry, or uncertain."""
    need_intent_model(svc)

    def compute():
        intent, conf, probs = svc.classify(req.query)
        return {"query": req.query, "intent": intent, "confidence": round(conf, 3),
                "probabilities": {k: round(v, 3) for k, v in probs.items()}}
    return cached("/classify-intent", req.model_dump(), compute)


@app.post("/understand-query", response_model=UnderstandResponse)
def understand_query(req: QueryRequest, svc: Services = Depends(get_services)):
    """Weeks 4 + 7 + 8: filters, intent, and whether the query can be answered."""
    def compute():
        check = svc.answerability.check_pre_query(req.query)
        intent = conf = None
        if svc.intent is not None:
            intent, conf, _ = svc.classify(req.query)
            conf = round(conf, 3)
        return {"query": req.query, "filters": check["filters"], "intent": intent,
                "confidence": conf, "answerable": check["answerable"],
                "reason": check["reason"], "not_supported": check["not_supported"]}
    return cached("/understand-query", req.model_dump(), compute)


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest, svc: Services = Depends(get_services)):
    """Weeks 4 + 5 + 8: filter by the parsed conditions, rank by meaning, add summaries."""
    def compute():
        filters, results, message = svc.search(req.query, req.top_k)
        return {"query": req.query, "filters": filters, "count": len(results),
                "message": message, "results": results}
    return cached("/search", req.model_dump(), compute)


@app.post("/extract-entities", response_model=ExtractResponse)
def extract_entities(req: TextRequest, svc: Services = Depends(get_services)):
    """Weeks 2 + 3 + 6: beds, baths, price, square feet, amenities, condition, financing, location."""
    def compute():
        record = svc.signals.extract_signals({"remarks": req.text})
        record.pop("listing_id", None)
        return record
    return cached("/extract-entities", req.model_dump(), compute)


@app.post("/summarize", response_model=SummaryResponse)
def summarize(req: ListingRequest, svc: Services = Depends(get_services)):
    """Week 8: a 2-3 sentence summary of one listing."""
    def compute():
        listing = {"remarks": req.remarks, "L_City": req.city, "beds": req.beds,
                   "baths": req.baths, "price": req.price}
        return {"summary": svc.summarizer.summarize(listing)}
    return cached("/summarize", req.model_dump(), compute)


@app.post("/check-compliance", response_model=ComplianceResponse)
def check_compliance(req: TextRequest, svc: Services = Depends(get_services)):
    """Week 9: Fair Housing check with error / warning / info levels."""
    return cached("/check-compliance", req.model_dump(),
                  lambda: svc.compliance.check_listing(req.text))


@app.get("/stats")
def get_stats():
    """Request count, average latency, and cache hits (for the Week 11 dashboard)."""
    n = stats["requests"]
    return {
        "uptime_seconds": round(time.time() - stats["started"]),
        "requests": n,
        "avg_latency_ms": round(stats["total_ms"] / n, 1) if n else 0.0,
        "by_endpoint": dict(stats["by_path"]),
        "rate_limited": stats["rate_limited"],
        "cache": {"hits": cache.hits, "misses": cache.misses, "size": len(cache.data)},
    }
