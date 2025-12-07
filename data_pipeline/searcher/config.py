"""
config.py
----------
Central configuration file for the Searcher module.
Keeps constants and tunable parameters shared across all submodules.
This ensures low coupling and avoids hardcoding inside logic files.
"""

# 🌐 API SETTINGS
BASE_URL = "https://api.hh.ru"
# Area 113 covers all countries, 1 = Russia, 99 = Azerbaijan
DEFAULT_AREA = 113
DEFAULT_PER_PAGE = 20
DEFAULT_TIMEOUT = 10  # seconds
MAX_PAGES = 2  # For initial prototype; can be expanded

USER_AGENT = "Mozilla/5.0 (compatible; ResumeMatcherBot/1.0; +https://github.com/resumematcher)"

# 🧭 QUERY GENERATION
TOP_N_SKILLS = 5  # How many top skills to include in search queryy

# 🌍 TRANSLATION SETTINGS
ENABLE_TRANSLATION = True
TRANSLATION_CHUNK_LIMIT = 4500  # deep-translator limit
TARGET_LANGUAGE = "en"

# ⚙️ RETRY SETTINGS
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds between retries

# 🧩 LOGGING
LOG_REQUESTS = True
LOG_FILE = "hh_searcher.log"

# 🧪 FEATURE FLAGS
ENABLE_EXPERIENCE_INFERENCE = True
ENABLE_REMOTE_KEYWORD_BOOST = True
