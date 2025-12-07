import requests
import re
from config import BASE_URL, DEFAULT_AREA
from deep_translator import GoogleTranslator
from langdetect import detect, LangDetectException

def clean_html(text: str) -> str:
    """Remove HTML tags from HH description."""
    if not text:
        return "No description available."
    return re.sub("<.*?>", "", text).strip()

def is_english(text: str) -> bool:
    """Check if text is primarily English."""
    if not text or len(text.strip()) < 10:
        return True
    try:
        return detect(text) == 'en'
    except LangDetectException:
        return True

def translate_to_english(text: str) -> str:
    """Translate text to English if not already in English."""
    if not text or text == "No description available.":
        return text
    try:
        if not is_english(text):
            # deep-translator has a 5000 char limit, so chunk if needed
            if len(text) > 4500:
                chunks = [text[i:i+4500] for i in range(0, len(text), 4500)]
                translated_chunks = [GoogleTranslator(source='auto', target='en').translate(chunk) for chunk in chunks]
                return ' '.join(translated_chunks)
            return GoogleTranslator(source='auto', target='en').translate(text)
        return text
    except Exception as e:
        print(f"⚠️ Translation failed: {e}")
        return text

def search_jobs(keyword: str, area: int = DEFAULT_AREA, limit: int = 5):
    url = f"{BASE_URL}/vacancies"
    params = {
        "text": keyword,
        "area": area,
        "per_page": limit,
        "page": 0
    }
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("❌ Request failed:", e)
        return []

    return response.json().get("items", [])

def fetch_full_vacancy(vacancy_id: str) -> dict:
    """Fetch full vacancy details from HH API."""
    url = f"{BASE_URL}/vacancies/{vacancy_id}"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to get details for ID {vacancy_id}:", e)
        return {}

    return response.json()

def extract_requirements(vacancy_data: dict) -> str:
    """Extract requirements from vacancy data."""
    requirements = []
    
    # Experience
    exp = vacancy_data.get("experience", {})
    if exp:
        exp_name = translate_to_english(exp.get('name', 'Not specified'))
        requirements.append(f"Experience: {exp_name}")
    
    # Employment type
    employment = vacancy_data.get("employment", {})
    if employment:
        emp_name = translate_to_english(employment.get('name', 'Not specified'))
        requirements.append(f"Employment: {emp_name}")
    
    # Schedule
    schedule = vacancy_data.get("schedule", {})
    if schedule:
        sched_name = translate_to_english(schedule.get('name', 'Not specified'))
        requirements.append(f"Schedule: {sched_name}")
    
    # Key skills
    skills = vacancy_data.get("key_skills", [])
    if skills:
        skill_names = [s.get("name", "") for s in skills if s.get("name")]
        if skill_names:
            # Translate all skills at once for efficiency
            skills_text = ', '.join(skill_names)
            translated_skills = translate_to_english(skills_text)
            requirements.append(f"Key Skills: {translated_skills}")
    
    # Languages
    languages = vacancy_data.get("languages", [])
    if languages:
        lang_info = []
        for l in languages:
            lang_name = translate_to_english(l.get('name', ''))
            level_name = translate_to_english(l.get('level', {}).get('name', ''))
            lang_info.append(f"{lang_name} ({level_name})")
        if lang_info:
            requirements.append(f"Languages: {', '.join(lang_info)}")
    
    return "\n   ".join(requirements) if requirements else "No specific requirements listed."

def main():
    print("🔎 ResumeMatcher – Full Job Details (with Translation)")
    keyword = input("Enter a keyword to search for jobs: ")

    jobs = search_jobs(keyword)

    if not jobs:
        print("No jobs found.")
        return

    print(f"\n✅ Found {len(jobs)} jobs:\n")

    for idx, job in enumerate(jobs, start=1):
        name = job.get("name", "No title")
        company = job.get("employer", {}).get("name", "Unknown company")
        link = job.get("alternate_url", "")
        vacancy_id = job.get("id")

        # Fetch full vacancy data
        vacancy_data = fetch_full_vacancy(vacancy_id)
        
        # Get and clean description
        full_desc = clean_html(vacancy_data.get("description", ""))
        
        # Translate if not in English
        translated_desc = translate_to_english(full_desc)
        
        # Extract requirements
        requirements = extract_requirements(vacancy_data)
        
        # Translate job title if needed
        translated_name = translate_to_english(name)
        
        # Salary info
        salary = vacancy_data.get("salary")
        salary_str = "Not specified"
        if salary:
            sal_from = salary.get("from")
            sal_to = salary.get("to")
            currency = salary.get("currency", "")
            if sal_from and sal_to:
                salary_str = f"{sal_from} - {sal_to} {currency}"
            elif sal_from:
                salary_str = f"From {sal_from} {currency}"
            elif sal_to:
                salary_str = f"Up to {sal_to} {currency}"

        print(f"{idx}. {translated_name} – {company}")
        print(f"   💰 Salary: {salary_str}")
        print(f"   🔗 {link}")
        print(f"   📋 Requirements:\n   {requirements}")
        print(f"   📌 Full Description:\n{translated_desc}\n")
        print("-" * 60)

if __name__ == "__main__":
    main()