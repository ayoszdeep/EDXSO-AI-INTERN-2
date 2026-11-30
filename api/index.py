"""
FastAPI Serverless Backend for Vercel Deployment.
Provides REST API endpoints for metrics, scholarship directory, deep-dive evidence, and crawl triggers.
"""
import json
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Add project root to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.repository import ScholarshipRepository
from database.db import initialize_database
from crawler.pipeline import ScholarshipCrawlerPipeline

app = FastAPI(
    title="Scholarship Intelligence Platform API",
    description="Automated primary source verification & scholarship intelligence engine",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_repo() -> ScholarshipRepository:
    initialize_database()
    return ScholarshipRepository()


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "scholarship-intelligence-api"}


@app.get("/api/metrics")
def get_metrics():
    repo = get_repo()
    return repo.get_metrics()


@app.get("/api/scholarships")
def list_scholarships(
    search: Optional[str] = None,
    provider_type: Optional[str] = "ALL",
    verification_status: Optional[str] = "ALL",
    lifecycle_status: Optional[str] = "ALL",
    min_confidence: Optional[float] = 0.0,
    sort_by: Optional[str] = "confidence_desc",
):
    repo = get_repo()
    schs = repo.get_all_scholarships(
        search_query=search if search else None,
        provider_type=provider_type,
        verification_status=verification_status,
        lifecycle_status=lifecycle_status,
        min_confidence=min_confidence if min_confidence and min_confidence > 0 else None,
        sort_by=sort_by or "confidence_desc",
    )
    for s in schs:
        if s.get("score_breakdown") and isinstance(s["score_breakdown"], str):
            try:
                s["score_breakdown"] = json.loads(s["score_breakdown"])
            except Exception:
                pass
        if s.get("education_levels") and isinstance(s["education_levels"], str):
            try:
                s["education_levels"] = json.loads(s["education_levels"])
            except Exception:
                pass
    return schs


@app.get("/api/scholarships/{scholarship_id}")
def get_scholarship_detail(scholarship_id: int):
    repo = get_repo()
    sch = repo.get_scholarship_by_id(scholarship_id)
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found")
    
    if sch.get("score_breakdown") and isinstance(sch["score_breakdown"], str):
        try:
            sch["score_breakdown"] = json.loads(sch["score_breakdown"])
        except Exception:
            pass
    if sch.get("education_levels") and isinstance(sch["education_levels"], str):
        try:
            sch["education_levels"] = json.loads(sch["education_levels"])
        except Exception:
            pass

    evidence = repo.get_evidence_for_scholarship(scholarship_id)
    changes = repo.get_changes_for_scholarship(scholarship_id)
    
    return {
        "scholarship": sch,
        "evidence": evidence,
        "changes": changes,
    }


@app.get("/api/changes")
def get_all_changes(limit: int = 50):
    repo = get_repo()
    return repo.get_all_changes(limit=limit)


@app.post("/api/crawl")
def trigger_crawl():
    repo = get_repo()
    pipeline = ScholarshipCrawlerPipeline(repo)
    results = pipeline.run_crawler(use_search=False, verbose=False)
    return results


@app.post("/api/test-changes")
def trigger_test_changes():
    repo = get_repo()
    pipeline = ScholarshipCrawlerPipeline(repo)
    results = pipeline.replay_change_test(verbose=False)
    return results
