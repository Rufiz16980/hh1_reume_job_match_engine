import os
import spacy
from pathlib import Path
from . import utils


class SimpleResumeParser:
    """Minimal version of pyresparser for skills extraction only."""

    def __init__(self, pdf_path, skills_file=None):
        self.pdf_path = pdf_path
        # Prefer JSON if present, fallback to CSV
        default_dir = os.path.dirname(__file__)
        json_path = os.path.join(default_dir, "skills.json")
        csv_path = os.path.join(default_dir, "skills.csv")
        
        if skills_file:
            self.skills_file = skills_file
        elif os.path.exists(json_path):
            self.skills_file = json_path
        else:
            self.skills_file = csv_path


        # ✅ New conditional block (non-PDF support)
        path_obj = Path(pdf_path)
        if path_obj.suffix.lower() == ".pdf":
            self.text = utils.extract_text(pdf_path)
        else:
            try:
                with open(pdf_path, "r", encoding="utf-8") as f:
                    self.text = f.read()
            except Exception as e:
                raise RuntimeError(f"Failed to read non-PDF file: {e}")

        # 🔹 Rest of original logic intact
        self.nlp = spacy.load("en_core_web_md")
        self.doc = self.nlp(self.text)
        self.noun_chunks = list(self.doc.noun_chunks)

    def get_skills(self):
        return utils.extract_skills(self.doc, self.noun_chunks, self.skills_file)

    def get_extracted_data(self):
        return {"skills": self.get_skills()}
