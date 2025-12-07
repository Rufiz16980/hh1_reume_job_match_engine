# streamlit_app/pages/01_MainDashboard.py
import streamlit as st
from utils.api_client import (
    upload_resume,
    parse_resume_by_id,
    list_saved_jobs,
    delete_all_jobs,
    unsave_job,
)
import os

st.set_page_config(page_title="Resume Matcher – Dashboard", layout="wide")

# ---------------- Session Setup ----------------
if "resume_id" not in st.session_state:
    st.session_state.resume_id = None
if "parsed_resume" not in st.session_state:
    st.session_state.parsed_resume = None
if "saved_jobs" not in st.session_state:
    st.session_state.saved_jobs = []

# ---------------- Sidebar ----------------
st.sidebar.header("Navigation")
st.sidebar.write("👋 Welcome to the Resume Matcher Dashboard!")
st.sidebar.page_link("pages/02_MatchResults.py", label="Match Jobs →")

# ---------------- Main Section ----------------
st.title("📋 Resume Matcher Dashboard")

# --- Section 1: Upload & Parse Resume ---
st.header("1️⃣ Upload Your Resume")

uploaded_file = st.file_uploader("Choose your resume (.pdf or .docx)", type=["pdf", "docx"])

if uploaded_file is not None:
    temp_path = os.path.join("temp", uploaded_file.name)
    os.makedirs("temp", exist_ok=True)
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    with st.spinner("Uploading to backend..."):
        upload_resp = upload_resume(temp_path)
        st.session_state.resume_id = upload_resp["resume_id"]
        st.success(f"✅ Uploaded! Resume ID: {upload_resp['resume_id']}")

if st.session_state.resume_id:
    if st.button("🔍 Parse Resume"):
        with st.spinner("Parsing resume..."):
            parse_resp = parse_resume_by_id(st.session_state.resume_id)
            st.session_state.parsed_resume = parse_resp["parsed_resume"]
            st.success("✅ Resume parsed successfully!")

# --- Section 2: Display Parsed Resume Info ---
if st.session_state.parsed_resume:
    st.header("2️⃣ Parsed Resume Information")

    basic_info = st.session_state.parsed_resume.get("basic_info", {})
    st.subheader("Basic Info")
    name = st.text_input("Name", basic_info.get("name", ""))
    email = st.text_input("Email", basic_info.get("email", ""))
    phone = st.text_input("Phone", basic_info.get("phone", ""))
    address = st.text_input("Address", basic_info.get("address", ""))

    st.subheader("Technical Skills")
    tech_skills = st.session_state.parsed_resume.get("technical_skills", [])
    # handle case where elements are dicts ({"skill": "Python", "count": 2})
    if tech_skills and isinstance(tech_skills[0], dict):
        tech_skills = [s.get("skill", "") for s in tech_skills]
    skills = st.text_area(
        "Edit Technical Skills (comma-separated)",
        ", ".join(tech_skills)
    )
    

    st.subheader("Work Experience")
    experience = st.text_input(
        "Years of Experience", st.session_state.parsed_resume.get("work_experience", "0")
    )

    # Save edits back to session state (temporary)
    if st.button("💾 Save Changes Locally"):
        st.session_state.parsed_resume["basic_info"].update({
            "name": name,
            "email": email,
            "phone": phone,
            "address": address
        })
        st.session_state.parsed_resume["technical_skills"] = [s.strip() for s in skills.split(",") if s.strip()]
        st.session_state.parsed_resume["work_experience"] = experience
        st.success("✅ Changes saved locally!")

# --- Section 3: Saved Jobs Dashboard ---
st.header("3️⃣ Saved Jobs")

# ✅ Auto-fetch saved jobs when opening dashboard
if st.session_state.resume_id and not st.session_state.saved_jobs:
    st.session_state.saved_jobs = list_saved_jobs(st.session_state.resume_id)

if st.session_state.resume_id:
    if st.button("🔄 Refresh Saved Jobs"):
        st.session_state.saved_jobs = list_saved_jobs(st.session_state.resume_id)

    if st.session_state.saved_jobs:
        for job in st.session_state.saved_jobs:
            with st.container(border=True):
                st.markdown(f"### {job.get('title', 'Untitled Job')}")
                st.markdown(f"🏢 {job.get('company', 'Unknown Company')}")
                if job.get("url"):
                    st.markdown(f"🌐 [Open Job Posting]({job['url']})")

                col1, col2 = st.columns([5, 1])
                with col2:
                    job_id = job.get("id") or f"{job.get('title','')}_{hash(job.get('url',''))}"
                    if st.button("❌ Remove", key=f"unsave_{job_id}_{job.get('title','')}"):
                        unsave_job(job_id, st.session_state.resume_id)
                        st.session_state.saved_jobs = list_saved_jobs(st.session_state.resume_id)
                        st.rerun()                   
        if st.button("🧹 Delete All Saved Jobs"):
            delete_all_jobs(st.session_state.resume_id)
            st.session_state.saved_jobs = []
            st.success("✅ All saved jobs deleted.")
    else:
        st.info("No saved jobs yet. Try matching your resume to see results!")

