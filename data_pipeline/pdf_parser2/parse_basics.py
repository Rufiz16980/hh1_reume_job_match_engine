import re
import logging

# ------------------------------------------------------------
# LOGGER SETUP
# ------------------------------------------------------------
logger = logging.getLogger("parse_basics")
logger.setLevel(logging.DEBUG)

# This handler will be attached by run_parser.py
# But if someone runs this file alone, we attach a fallback.
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)

# ------------------------------------------------------------
# REGEX PATTERNS
# ------------------------------------------------------------
EMAIL_REGEX = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
PHONE_REGEX = r"\+?\d[\d\-\s\(\)]{6,}"
URL_REGEX = r"https?://[^\s)]+"
NAME_REGEX = r"^[A-Z][a-zA-Z]+\s[A-Z][a-zA-Z]+.*"   # Very naive heuristic


# ------------------------------------------------------------
# MAIN FUNCTION
# ------------------------------------------------------------
def parse_basics(resume_text: str) -> dict:
    """
    Extracts basic info from whole resume:
    - name / full name
    - email
    - phone number
    - linkedin link
    - github link
    - all other links in "additional_links"
    """

    logger.info("Starting BASIC INFO extraction...")

    result = {
        "name": None,
        "email": None,
        "phone": None,
        "linkedin": None,
        "github": None,
        "address": None,
        "additional_links": []
    }

    try:
        # ------------------------------------------------------------
        # EMAIL
        # ------------------------------------------------------------
        email_match = re.search(EMAIL_REGEX, resume_text)
        if email_match:
            result["email"] = email_match.group(0)
            logger.info(f"Email found: {result['email']}")
        else:
            logger.warning("Email NOT found")

        # ------------------------------------------------------------
        # PHONE
        # ------------------------------------------------------------
        phone_match = re.search(PHONE_REGEX, resume_text)
        if phone_match:
            result["phone"] = phone_match.group(0)
            logger.info(f"Phone found: {result['phone']}")
        else:
            logger.warning("Phone NOT found")

        # ------------------------------------------------------------
        # LINKS (linkedin, github, misc)
        # ------------------------------------------------------------
        all_links = re.findall(URL_REGEX, resume_text)
        logger.info(f"Found {len(all_links)} links in resume")

        for link in all_links:
            lower = link.lower()
            if "linkedin.com" in lower:
                result["linkedin"] = link
                logger.info(f"LinkedIn found: {link}")
            elif "github.com" in lower:
                result["github"] = link
                logger.info(f"GitHub found: {link}")
            else:
                result["additional_links"].append(link)
                logger.info(f"Additional link detected: {link}")

        # ------------------------------------------------------------
        # NAME GUESSING (simple heuristic)
        # ------------------------------------------------------------
        lines = resume_text.split("\n")
        for line in lines:
            if re.match(NAME_REGEX, line.strip()):
                # Avoid capturing address-like content
                if len(line.split()) <= 6:
                    result["name"] = line.strip()
                    logger.info(f"Name candidate detected: {result['name']}")
                    break

        if not result["name"]:
            logger.warning("Name NOT detected via heuristic")

        # ------------------------------------------------------------
        # ADDRESS heuristic
        # ------------------------------------------------------------
        address_candidates = []
        for line in lines:
            if any(word in line.lower() for word in ["azerbaijan", "street", "ave", "road", "city", "baku"]):
                address_candidates.append(line.strip())

        if address_candidates:
            result["address"] = address_candidates[0]
            logger.info(f"Address candidate found: {result['address']}")
        else:
            logger.info("Address NOT detected")

    except Exception as e:
        logger.error(f"Error inside parse_basics: {e}", exc_info=True)

    logger.info("Finished BASIC INFO extraction")
    return result
