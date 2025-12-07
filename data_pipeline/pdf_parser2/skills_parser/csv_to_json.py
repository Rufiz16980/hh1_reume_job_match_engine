# import pandas as pd
# import json
# import os

# def csv_to_json(skills_csv: str, output_json: str = None):
#     """
#     Converts the skills.csv (column-based format) into a JSON list of skills.
#     The result can then be manually edited.
#     """
#     if not os.path.exists(skills_csv):
#         raise FileNotFoundError(f"Cannot find {skills_csv}")

#     # Load CSV
#     df = pd.read_csv(skills_csv)

#     # Your extractor uses column names as skills
#     skills = list(df.columns)

#     # Make a more structured JSON (you can edit later)
#     skills_json = [{"skill": s, "synonyms": []} for s in sorted(skills)]

#     # Default output path
#     if not output_json:
#         output_json = os.path.splitext(skills_csv)[0] + ".json"

#     # Write JSON
#     with open(output_json, "w", encoding="utf-8") as f:
#         json.dump(skills_json, f, ensure_ascii=False, indent=4)

#     print(f"✅ Converted {len(skills)} skills → {output_json}")

# # Example usage
# if __name__ == "__main__":
#     import os
#     base_dir = os.path.dirname(__file__)
#     csv_path = os.path.join(base_dir, "skills.csv")
#     csv_to_json(csv_path)

