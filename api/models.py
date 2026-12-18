"""Request and response models (Week 10). Pydantic checks every request before it reaches the code."""
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ---------- requests ----------
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500,
                       examples=["3 bed under 700k in Irvine with a pool"])


class SearchRequest(QueryRequest):
    top_k: int = Field(10, ge=1, le=50, description="Number of listings to return")


class TextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000,
                      examples=["Move-in ready 3br/2ba w/ pool, 1,850 sqft. Seller financing available."])


class ListingRequest(BaseModel):
    remarks: str = Field(..., min_length=1, max_length=10000)
    city: Optional[str] = None
    beds: Optional[float] = Field(None, ge=0, le=50)
    baths: Optional[float] = Field(None, ge=0, le=50)
    price: Optional[float] = Field(None, ge=0)


# ---------- responses ----------
class ParseResponse(BaseModel):
    query: str
    filters: Dict
    valid: bool
    errors: List[str]
    sql: str
    params: List


class IntentResponse(BaseModel):
    query: str
    intent: str
    confidence: float
    probabilities: Dict[str, float]


class UnderstandResponse(BaseModel):
    query: str
    filters: Dict
    intent: Optional[str]
    confidence: Optional[float]
    answerable: bool
    reason: str
    not_supported: List[str]


class SearchResult(BaseModel):
    listing_id: str
    city: Optional[str]
    beds: Optional[float]
    baths: Optional[float]
    price: Optional[float]
    score: float
    summary: str


class SearchResponse(BaseModel):
    query: str
    filters: Dict
    count: int
    message: str
    results: List[SearchResult]


class ExtractResponse(BaseModel):
    entities: Dict
    amenities: List[str]
    condition_keywords: List[str]
    financing_terms: List[str]
    location_features: List[str]


class SummaryResponse(BaseModel):
    summary: str


class ComplianceResponse(BaseModel):
    compliant: bool
    needs_review: bool
    counts: Dict[str, int]
    violations: List[Dict]
