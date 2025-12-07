# streamlit_app/utils/api_client.py
import requests

BASE_URL = "http://localhost:8000"  # FastAPI backend

# ---------- Resume Upload & Parsing ----------
def upload_resume(file_path: str):
    """Upload a resume file to the backend."""
    with open(file_path, "rb") as f:
        files = {"file": (file_path, f, "application/octet-stream")}
        res = requests.post(f"{BASE_URL}/resume/upload", files=files)
    res.raise_for_status()
    return res.json()

def parse_resume_by_id(resume_id: str):
    """Parse an uploaded resume by its ID."""
    res = requests.post(f"{BASE_URL}/resume/parse/id", params={"resume_id": resume_id})
    res.raise_for_status()
    return res.json()

# ---------- Job Matching ----------
def search_and_match(resume_id: str, page: int = 1, page_size: int = 30, top_k: int = 100):
    """Run search + match pipeline for a parsed resume."""
    payload = {
        "resume_id": resume_id,
        "filters": {"page": page, "page_size": page_size, "top_k": top_k}
    }
    res = requests.post(f"{BASE_URL}/jobs/search_and_match", json=payload)
    res.raise_for_status()
    return res.json()

# ---------- Saved Jobs ----------
def list_saved_jobs(user_id: str):
    res = requests.get(f"{BASE_URL}/jobs/saved", params={"user_id": user_id})
    res.raise_for_status()
    return res.json()

def save_job(user_id: str, job_data: dict):
    """
    Save full job object for a given user.
    Example: save_job(resume_id, {"id": "128337776", "title": "...", "company": "..."})
    """
    job_id = job_data.get("id", "unknown")
    res = requests.post(
        f"{BASE_URL}/jobs/save/{job_id}",
        params={"user_id": user_id},
        json=job_data
    )
    res.raise_for_status()
    return res.json()


def unsave_job(job_id: str, user_id: str):
    res = requests.delete(f"{BASE_URL}/jobs/unsave/{job_id}", params={"user_id": user_id})
    res.raise_for_status()
    return res.json()

def delete_all_jobs(user_id: str):
    res = requests.delete(f"{BASE_URL}/jobs/delete_all", params={"user_id": user_id})
    res.raise_for_status()
    return res.json()
