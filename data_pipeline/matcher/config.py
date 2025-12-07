"""
config.py
----------
Central configuration file for the Matcher module.

Contains:
- Feature weights for rule-based scoring
- Toggle flags for optional scoring components
- Text preprocessing parameters
"""

# 🧮 FEATURE WEIGHTS
# ------------------
# These weights define how much each feature contributes to the final score.
# The sum doesn’t need to equal 1, but they should maintain relative importance.

WEIGHTS = {
    "skill_overlap": 0.6,        # main signal – shared skills between resume & job
    "experience_match": 0.2,     # whether candidate meets/ exceeds job requirement
    "location_match": 0.15,        # remote or same city bonus
    "keyword_density": 0.05      # light signal for keyword frequency
}

# REMOTE JOB PREFERENCE
# ------------------------
REMOTE_BONUS = 0.4  # how much to boost remote jobs (0.1 = small, 0.25 = medium, 0.4 = strong)

#  OPTIONAL FEATURE FLAGS
# -------------------------
ENABLE_KEYWORD_DENSITY = True    # include keyword density metric as auxiliary info
ENABLE_REMOTE_BONUS = True       # add small boost if job mentions "remote" or "home office"
ENABLE_EXPLANATIONS = True       # whether to store per-feature breakdown in output

# 🧠 TEXT PREPROCESSING
# ---------------------
MIN_TOKEN_LENGTH = 2             # ignore tokens shorter than this
ALLOWED_CHARACTERS = "abcdefghijklmnopqrstuvwxyz0123456789+-_"
REMOVE_STOPWORDS = True          # remove common stopwords during tokenization

# 💾 OUTPUT SETTINGS
# ------------------
SAVE_TOP_N_RESULTS = 100          # number of top jobs to save to results_ranked.json
OUTPUT_FILE = "results_ranked.json"
LOG_FILE = "matcher.log"

# 🧪 DEBUG OPTIONS
# ----------------
PRINT_FEATURES = True           # print feature dicts per job (for debugging)
