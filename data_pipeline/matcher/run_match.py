"""
run_match.py
-------------
Main orchestrator for the Matcher module.

Pipeline:
1. Load parsed resume (JSON)
2. Load search results (produced by run_search.py)
3. For each job, extract features & compute match score
4. Rank results and save top-N to results_ranked.json
"""

import os
import json
from typing import List
from data_pipeline.searcher.schemas import ParsedResume, BasicInfo, EducationEntry, TechnicalSkill, CanonicalJob, SearchOutput
from .feature_extractor import extract_features
from .scoring import compute_match_score
from .config import SAVE_TOP_N_RESULTS, OUTPUT_FILE


# ───────────────────────────────────────────────────────────────
# 📥 LOADING HELPERS
# ───────────────────────────────────────────────────────────────

def load_parsed_resume(path: str) -> ParsedResume:
    """Load parsed resume JSON into ParsedResume object."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    basic_info = BasicInfo(**data["basic_info"])
    education = [EducationEntry(**e) for e in data["education"]]
    technical_skills = [TechnicalSkill(**s) for s in data["technical_skills"]]

    return ParsedResume(
        basic_info=basic_info,
        education=education,
        work_experience=data.get("work_experience", ""),
        technical_skills=technical_skills
    )


def load_search_results(path: str) -> List[CanonicalJob]:
    """Load normalized jobs from results_search.json."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    jobs = [CanonicalJob(**j) for j in data]
    return jobs


# ───────────────────────────────────────────────────────────────
# 🚀 MAIN PIPELINE
# ───────────────────────────────────────────────────────────────

def run_matching_pipeline(parsed_resume_path: str, search_results_path: str):
    print("🎯 [Matcher] Starting rule-based ranking pipeline...")

    resume = load_parsed_resume(parsed_resume_path)
    jobs = load_search_results(search_results_path)
    print(f"✅ Loaded resume + {len(jobs)} jobs from search results.")

    ranked = []
    for job in jobs:
        features = extract_features(resume, job)
        score_data = compute_match_score(features)
        ranked.append({
            "title": job.title,
            "company": job.company,
            "url": job.url,
            "score": score_data["score"],
            "explanation": score_data.get("explanation", {}),
            "matched_skills": [
                s.skill for s in resume.technical_skills
                if s.skill.lower() in (job.description or "").lower()
            ]
        })

    # Sort and keep top N
    ranked_sorted = sorted(ranked, key=lambda x: x["score"], reverse=True)
    top_results = ranked_sorted[:SAVE_TOP_N_RESULTS]

    # Save output
    output_path = os.path.join(os.path.dirname(__file__), OUTPUT_FILE)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(top_results, f, ensure_ascii=False, indent=2)

    print(f"\n🏆 Top {len(top_results)} results saved to {output_path}")
    print("\n📊 Example:")
    for r in top_results[:3]:
        print(f"- {r['title']} ({r['company']}) → score: {r['score']:.2f}")

    return top_results


# ───────────────────────────────────────────────────────────────
# 🧩 ENTRY POINT
# ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    resume_path = r"F:\Projects\resume_matcher\data_pipeline\data\parsed_json\Experiment_CV_parsed.json"
    search_path = r"F:\Projects\resume_matcher\data_pipeline\searcher\results_search.json"

    run_matching_pipeline(resume_path, search_path)
