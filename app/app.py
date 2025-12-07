import streamlit as st

st.set_page_config(page_title="Resume Matcher", layout="wide")

# ---------------- Header ----------------
st.title("💼 Resume Matcher Frontend")
st.write("""
Welcome to **Resume Matcher** — your intelligent job-matching assistant.

**Use the sidebar** to navigate between pages:
- 🧾 **Dashboard:** Upload, parse, and view your resume.
- 🎯 **Match Jobs:** Find and save job opportunities ranked by relevance.
""")

st.divider()

st.markdown("""
### ⚙️ How It Works
1. Upload your resume (PDF or DOCX) on the Dashboard.
2. Click *Parse Resume* — the backend extracts skills and info.
3. Move to *Match Jobs* to find ranked job results.
4. Save interesting jobs to review later.

Make sure your backend (FastAPI) is running at **http://localhost:8000**
before starting the Streamlit app.
""")

st.info("👈 Use the sidebar to start exploring!")
