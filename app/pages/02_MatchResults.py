import streamlit as st
from utils.api_client import (
    search_and_match,
    save_job,
    unsave_job,
    list_saved_jobs,
)
import re

st.set_page_config(page_title="Resume Matcher – Job Matches", layout="wide")

# ---------------- Session Setup ----------------
if "resume_id" not in st.session_state:
    st.error("⚠️ No resume found. Please upload and parse one first.")
    st.stop()

if "parsed_resume" not in st.session_state:
    st.warning("Upload and parse your resume on the main page before matching.")
    st.stop()

if "matched_jobs" not in st.session_state:
    st.session_state.matched_jobs = []
if "total_jobs" not in st.session_state:
    st.session_state.total_jobs = 0

# ---------------- UI ----------------
st.title("🎯 Matched Job Results")
st.markdown("Use the button below to search for jobs matching your parsed resume.")

# ---------------- Run Match Button ----------------
if st.button("🔍 Run Job Match"):
    with st.spinner("Running job search and match..."):
        result = search_and_match(
            st.session_state.resume_id,
            page=1,
            page_size=100,  # ✅ show everything at once
            top_k=100
        )
        st.session_state.matched_jobs = result["items"]
        st.session_state.total_jobs = result["total"]
        st.success(f"✅ Found {result['total']} matching jobs!")

# ---------------- Display Results ----------------
if st.session_state.matched_jobs:
    st.subheader(f"Found {st.session_state.total_jobs} matching jobs")

    saved_jobs = {j["id"]: j for j in list_saved_jobs(st.session_state.resume_id)}

    for job in st.session_state.matched_jobs:
        job_id = job.get("id")
    
        # ✅ Extract ID from URL if missing
        if not job_id and job.get("url"):
            match = re.search(r'/vacancy/(\d+)', job["url"])
            if match:
                job_id = match.group(1)
    
        # ✅ Safe fallback to unique hash if still missing
        job_id = job_id or f"{job.get('title', '')}_{hash(job.get('url', ''))}"
   
        # ✅ Ensure the job dict actually contains the ID before saving
        job["id"] = job_id
    

        with st.container(border=True):
            st.markdown(f"### {job.get('title', 'Untitled Job')}")
            st.markdown(f"🏢 {job.get('company', 'Unknown Company')}")
            if job.get("url"):
                st.markdown(f"🌐 [Open Job Posting]({job['url']})")
            st.markdown(f"⭐ Match Score: **{job.get('score', 0):.2f}**")

            cols = st.columns([1, 1, 5])
            with cols[0]:
                if job_id in saved_jobs:
                    # ✅ Unique key includes title to avoid Streamlit widget clashes
                    if st.button("❌ Unsave", key=f"unsave_{job_id}_{job.get('title', '')}"):
                        unsave_job(job_id, st.session_state.resume_id)
                        # 🔁 Refresh saved jobs right after action
                        saved_jobs = {j["id"]: j for j in list_saved_jobs(st.session_state.resume_id)}
                        st.rerun()
                else:
                    if st.button("💾 Save", key=f"save_{job_id}_{job.get('title', '')}"):
                        save_job(st.session_state.resume_id, job)
                        # 🔁 Refresh saved jobs right after action
                        saved_jobs = {j["id"]: j for j in list_saved_jobs(st.session_state.resume_id)}
                        st.rerun()
                
else:
    st.info("No matches yet. Press 'Run Job Match' to start.")
