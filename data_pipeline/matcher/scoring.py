"""
scoring.py
-----------
Computes the final match score for each job based on extracted features.

Responsibilities:
- Apply weighted sum of features according to config
- Handle optional bonuses (e.g., remote bonus)
- Provide detailed explanations if enabled

The output is a simple dict:
{
  "score": 0.83,
  "explanation": {...}
}
"""

from typing import Dict
from .config import WEIGHTS, ENABLE_EXPLANATIONS, PRINT_FEATURES, ENABLE_REMOTE_BONUS, REMOTE_BONUS

# SCORING LOGIC

def compute_match_score(features: Dict[str, float]) -> Dict[str, float]:
    """
    Combines extracted features into a single weighted score.

    Args:
        features (dict): extracted feature values, e.g.
            {
              "skill_overlap": 0.75,
              "experience_match": 1,
              "location_match": 0,
              "keyword_density": 0.08,
              "remote_bonus": 0.1
            }

    Returns:
        dict: {
          "score": final_score (float),
          "explanation": {...}  # optional
        }
    """
    # Weighted sum of main features
    base_score = 0.0
    for feat, weight in WEIGHTS.items():
        base_score += features.get(feat, 0.0) * weight

    # Add optional auxiliary bonuses
    if ENABLE_REMOTE_BONUS:
        base_score += features.get("remote_bonus", 0.0) * REMOTE_BONUS

    # Normalize to [0, 1] range (optional, but keeps scores consistent)
    base_score = min(round(base_score, 3), 1.0)

    if PRINT_FEATURES:
        print(f"Feature breakdown: {features} → score={base_score}")

    if not ENABLE_EXPLANATIONS:
        return {"score": base_score}

    # Build human-readable explanation
    explanation = {
        "skill_overlap": f"{features.get('skill_overlap', 0):.2f} × {WEIGHTS['skill_overlap']}",
        "experience_match": f"{features.get('experience_match', 0):.2f} × {WEIGHTS['experience_match']}",
        "location_match": f"{features.get('location_match', 0):.2f} × {WEIGHTS['location_match']}",
        "keyword_density": f"{features.get('keyword_density', 0):.2f} × {WEIGHTS['keyword_density']}",
        "remote_bonus": f"+{features.get('remote_bonus', 0):.2f} × {REMOTE_BONUS}"
        }


    return {
        "score": base_score,
        "explanation": explanation
    }
