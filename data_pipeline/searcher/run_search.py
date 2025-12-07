"""
run_search.py
--------------
Main orchestrator for the Searcher module.

Pipeline:
1. Load parsed resume (JSON file → ParsedResume object)
2. Generate smart search queries from top skills
3. Fetch raw jobs from HH.ru for each query
4. Normalize job data into CanonicalJob objects
5. Return SearchOutput (list of queries + jobs)

This is the entry point that connects all submodules.
"""

import json
import os
from typing import List
from .schemas import ParsedResume, BasicInfo, EducationEntry, TechnicalSkill, CanonicalJob, SearchOutput
from .query_generator import generate_search_queries
from .hh_client import fetch_jobs, fetch_vacancy_detail
from .result_normalizer import normalize_job
import asyncio
from .hh_client import fetch_jobs_async, fetch_vacancy_detail_async
import time



# ───────────────────────────────────────────────────────────────
# 📥 RESUME LOADING
# ───────────────────────────────────────────────────────────────

def load_parsed_resume(path: str) -> ParsedResume:
    """Loads a parsed resume JSON and converts it into a ParsedResume object."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Resume JSON not found at: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Convert nested structures to dataclasses
    basic_info = BasicInfo(**data["basic_info"])
    education = [EducationEntry(**e) for e in data["education"]]
    technical_skills = [TechnicalSkill(**s) for s in data["technical_skills"]]

    parsed_resume = ParsedResume(
        basic_info=basic_info,
        education=education,
        work_experience=data.get("work_experience", ""),
        technical_skills=technical_skills,
    )
    return parsed_resume


# ───────────────────────────────────────────────────────────────
# 🚀 MAIN PIPELINE
# ───────────────────────────────────────────────────────────────

async def run_search_pipeline_async(parsed_resume_path: str, limit_per_query: int = 5) -> SearchOutput:
    # 🔹 LOG 1: Start timer & beginning
    start_time = time.time()
    print("🔎 [Search] Starting pipeline...")

    parsed_resume = load_parsed_resume(parsed_resume_path)
    print("✅ Resume loaded successfully.")

    queries = generate_search_queries(parsed_resume)
    print(f"🧭 Generated {len(queries)} queries: {queries}")
    # 🔹 LOG 2: After generating queries
    print(f"⏱️ Time since start: {time.time() - start_time:.2f}s")

    # Step 3: Fetch all job summaries concurrently
    print("\n🚀 Fetching job summaries concurrently...")
    job_tasks = [fetch_jobs_async(q, per_page=limit_per_query) for q in queries]
    job_results = await asyncio.gather(*job_tasks)
    # 🔹 LOG 3: After fetching job summaries
    total_fetched = sum(len(r) for r in job_results)
    print(f"✅ [Stage 1] Job summaries fetched ({total_fetched} total).")
    print(f"⏱️ Elapsed: {time.time() - start_time:.2f}s")

    all_jobs = []
    seen_ids = set()

    # Flatten and deduplicate jobs across queries
    for query, raw_jobs in zip(queries, job_results):
        print(f"🔍 Processing {len(raw_jobs)} jobs from query '{query}'")
        for raw in raw_jobs:
            job_id = raw.get("id")
            if not job_id or job_id in seen_ids:
                continue
            seen_ids.add(job_id)
            all_jobs.append((query, job_id))
    # 🔹 LOG 4: After deduplication
    print(f"🧹 Deduplicated to {len(all_jobs)} unique job IDs.")

    # Step 4: Fetch vacancy details concurrently (limit concurrency to be polite)
    sem = asyncio.Semaphore(20)

    async def fetch_and_normalize(q: str, jid: str):
        async with sem:
            try:
                detail = await fetch_vacancy_detail_async(jid)
                if not detail:
                    return None
                return await normalize_job(detail, source_query=q)
            except Exception as e:
                print(f"⚠️ [WARN] Failed job {jid} for query '{q}': {e}")
                return None

    detail_tasks = [fetch_and_normalize(q, jid) for q, jid in all_jobs]
    detailed_jobs = await asyncio.gather(*detail_tasks)
    # 🔹 LOG 5: After fetching all detailed jobs
    print(f"✅ [Stage 2] Detailed job data fetched for {len(detailed_jobs)} items.")
    print(f"⏱️ Elapsed: {time.time() - start_time:.2f}s")

    normalized_jobs = [j for j in detailed_jobs if j is not None]
    # 🔹 LOG 6: Final summary
    elapsed = time.time() - start_time
    print(f"\n✅ Finished search: {len(normalized_jobs)} total jobs normalized.")
    print(f"⏱️ Total pipeline time: {elapsed:.2f}s")
    print(f"⚙️ Avg per job: {elapsed / max(1, len(normalized_jobs)):.2f}s")

    return SearchOutput(queries=queries, jobs=normalized_jobs)



def run_search_pipeline(parsed_resume_path: str, limit_per_query: int = 5) -> SearchOutput:
    """Synchronous wrapper for backward compatibility"""
    return asyncio.run(run_search_pipeline_async(parsed_resume_path, limit_per_query))


# ───────────────────────────────────────────────────────────────
# 🧩 OPTIONAL ENTRY POINT
# ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Example local test
    resume_path = r"F:\Projects\resume_matcher\data_pipeline\data\parsed_json\Experiment_CV_parsed.json"

    output = run_search_pipeline(resume_path, limit_per_query=3)

    print("\n📦 FINAL OUTPUT SUMMARY:")
    print(f"- Queries used: {len(output.queries)}")
    print(f"- Jobs fetched: {len(output.jobs)}")

    # Optionally save results
    results_path = os.path.join(os.path.dirname(__file__), "results_search.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump([job.__dict__ for job in output.jobs], f, ensure_ascii=False, indent=2)

    print(f"\n💾 Results saved to: {results_path}")
