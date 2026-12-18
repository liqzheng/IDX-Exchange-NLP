"""Week 11: Streamlit demo for the Real Estate NLP API.

Start the API first:   uvicorn api.main:app
Then run the demo:     streamlit run demo/app.py
"""
import html
import os
import time

import pandas as pd
import requests
import streamlit as st

DEFAULT_API = os.getenv("API_URL", "http://127.0.0.1:8000")

EXAMPLE_QUERIES = [
    "3 bed homes with a pool under 1.5M",
    "3 bed under 700k in Irvine with a pool",
    "2 bed condo under 600k near good schools",
]
EXAMPLE_REMARKS = ("Move-in ready 3br/2ba w/ pool, 1,850 sqft. Granite countertops and a big yard. "
                   "Perfect for singles! Adults only. Seller financing available.")


# ---------- talking to the API ----------
def call_api(method, path, payload=None):
    """Call the API. Returns (json, milliseconds), or (None, ms) after showing an error."""
    url = st.session_state.api_url.rstrip("/") + path
    start = time.perf_counter()
    try:
        if method == "GET":
            r = requests.get(url, timeout=120)
        else:
            r = requests.post(url, json=payload, timeout=120)
    except requests.exceptions.ConnectionError:
        st.error(f"Cannot reach the API at {url}. Is `uvicorn api.main:app` running?")
        return None, 0.0
    except requests.exceptions.Timeout:
        st.error("The API took too long to answer.")
        return None, 0.0
    ms = (time.perf_counter() - start) * 1000
    if r.status_code == 200:
        return r.json(), ms
    if r.status_code == 429:
        st.warning("Too many requests (rate limit). Wait a second and try again.")
    elif r.status_code == 422:
        st.warning("The API rejected the input (empty or too long).")
    elif r.status_code == 503:
        st.warning("This feature is not available on the server (model file missing).")
    else:
        st.error(f"API error {r.status_code}: {r.text[:200]}")
    return None, ms


def highlight(text, violations):
    """Wrap each flagged phrase in a colored <mark>, using the start/end positions from the API."""
    colors = {"error": "#ffb3b3", "warning": "#ffe08a", "info": "#cfe3ff"}
    parts, last = [], 0
    for v in sorted(violations, key=lambda v: v["start"]):
        if v["start"] < last:          # skip overlapping matches
            continue
        parts.append(html.escape(text[last:v["start"]]))
        color = colors.get(v["severity"], "#eeeeee")
        parts.append(f'<mark style="background:{color}" title="{html.escape(v["message"])}">'
                     f'{html.escape(text[v["start"]:v["end"]])}</mark>')
        last = v["end"]
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def money(x):
    return f"${x:,.0f}" if x is not None else "n/a"


def num(x):
    """3.0 -> '3', 2.5 -> '2.5', None -> '?'"""
    return f"{x:g}" if x is not None else "?"


# ---------- page ----------
st.set_page_config(page_title="Real Estate NLP Demo", page_icon="🏠", layout="wide")
st.session_state.setdefault("api_url", DEFAULT_API)

with st.sidebar:
    st.header("Settings")
    st.text_input("API URL", key="api_url")
    health, _ = call_api("GET", "/health")
    if health and health.get("status") == "ok":
        st.success("API is running")
    st.caption("IDX Exchange NLP internship · Liqiong (Ella) Zheng")

st.title("🏠 Real Estate NLP Demo")
st.write("Type a home search in plain English, or paste a listing description to analyze it.")

tab_search, tab_listing, tab_metrics = st.tabs(["🔍 Search", "📝 Analyze a listing", "📊 Metrics"])

# ---------- tab 1: search ----------
with tab_search:
    example = st.selectbox("Try an example", ["(type your own)"] + EXAMPLE_QUERIES)
    query = st.text_input("Search", value="" if example == "(type your own)" else example,
                          placeholder="e.g. 3 bed under 700k in Irvine with a pool")
    top_k = st.slider("How many results", 1, 20, 5)

    if st.button("Search", type="primary") and query.strip():
        with st.spinner("Searching... (the first search loads the model and can take a few seconds)"):
            understood, _ = call_api("POST", "/understand-query", {"query": query})
            found, ms = call_api("POST", "/search", {"query": query, "top_k": top_k})

        if understood:
            c1, c2, c3 = st.columns(3)
            intent = understood.get("intent") or "n/a"
            conf = understood.get("confidence")
            c1.metric("Intent", intent, f"{conf:.0%} sure" if conf is not None else None,
                      delta_color="off")
            c2.metric("Can we answer it?", "Yes" if understood["answerable"] else "Partly")
            c3.metric("Response time", f"{ms:,.0f} ms")
            if understood["not_supported"]:
                st.info("Not in our data yet: " + ", ".join(understood["not_supported"]))

        if found:
            st.markdown("**What I understood:**")
            st.json(found["filters"], expanded=True)
            if found["count"] == 0:
                st.warning(found["message"])
            else:
                st.success(found["message"])
            for hit in found["results"]:
                with st.container(border=True):
                    left, right = st.columns([3, 1])
                    left.markdown(f"### {money(hit['price'])} · {hit['city'] or 'Unknown city'}")
                    left.write(hit["summary"])
                    right.metric("Match score", f"{hit['score']:.2f}")
                    right.caption(f"{num(hit['beds'])} bed · {num(hit['baths'])} bath")
                    right.caption(f"ID {hit['listing_id']}")

# ---------- tab 2: analyze one listing ----------
with tab_listing:
    remarks = st.text_area("Listing description", value=EXAMPLE_REMARKS, height=120)
    c1, c2, c3, c4 = st.columns(4)
    city = c1.text_input("City", "Irvine")
    beds = c2.number_input("Beds", 0, 20, 3)
    baths = c3.number_input("Baths", 0.0, 20.0, 2.0, step=0.5)
    price = c4.number_input("Price ($)", 0, 50_000_000, 899_000, step=10_000)

    if st.button("Analyze", type="primary") and remarks.strip():
        listing = {"remarks": remarks, "city": city or None, "beds": beds, "baths": baths,
                   "price": price}
        with st.spinner("Analyzing..."):
            summary, _ = call_api("POST", "/summarize", listing)
            extracted, _ = call_api("POST", "/extract-entities", {"text": remarks})
            compliance, _ = call_api("POST", "/check-compliance", {"text": remarks})

        # side by side: original (with problems marked) vs short summary
        left, right = st.columns(2)
        with left:
            st.subheader("Original")
            violations = compliance["violations"] if compliance else []
            st.markdown(highlight(remarks, violations), unsafe_allow_html=True)
            st.caption(f"{len(remarks.split())} words · red = error, yellow = warning, blue = info")
        with right:
            st.subheader("Summary")
            if summary:
                st.write(summary["summary"])
                st.caption(f"{len(summary['summary'].split())} words")

        if compliance:
            st.subheader("Fair Housing check")
            counts = compliance["counts"]
            if compliance["compliant"] and not compliance["needs_review"]:
                st.success("No problems found.")
            elif compliance["compliant"]:
                st.warning(f"{counts.get('warning', 0)} warning(s): a person should review this.")
            else:
                st.error(f"{counts.get('error', 0)} error(s): this text should be changed.")
            if violations:
                st.dataframe(
                    [{"Severity": v["severity"], "Phrase": v["phrase"], "Category": v["category"],
                      "Why": v["message"], "Suggestion": v["suggestion"]} for v in violations],
                    hide_index=True)

        if extracted:
            st.subheader("Extracted information")
            e1, e2 = st.columns(2)
            e1.markdown("**Numbers**")
            e1.json(extracted["entities"])
            e2.markdown("**Features**")
            e2.write({"Amenities": extracted["amenities"],
                      "Condition": extracted["condition_keywords"],
                      "Financing": extracted["financing_terms"],
                      "Location": extracted["location_features"]})

# ---------- tab 3: API metrics ----------
with tab_metrics:
    st.write("Live numbers from the API's `/stats` endpoint.")
    if st.button("Refresh"):
        pass   # any click reruns the page, which reloads the stats below
    stats, _ = call_api("GET", "/stats")
    if stats:
        cache = stats["cache"]
        lookups = cache["hits"] + cache["misses"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Requests", stats["requests"])
        m2.metric("Avg response", f"{stats['avg_latency_ms']:,.0f} ms")
        m3.metric("Cache hit rate", f"{cache['hits'] / lookups:.0%}" if lookups else "n/a")
        m4.metric("Rate limited", stats["rate_limited"])
        if stats["by_endpoint"]:
            st.markdown("**Requests per endpoint**")
            st.bar_chart(pd.Series(stats["by_endpoint"], name="requests"))
        st.caption(f"Server up for {stats['uptime_seconds']} s. "
                   "Tip: run the same search twice and watch the cache hit rate go up.")
