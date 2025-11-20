import re
from io import BytesIO
from typing import List, Dict
from pathlib import Path

import pdfplumber
import spacy
from spacy.matcher import PhraseMatcher
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from .model_loader import get_sentence_model

_nlp = None

def get_nlp():
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except Exception:
            # spaCy model not available — load blank English model
            _nlp = spacy.blank("en")
    return _nlp


class ResumeProcessor:
    def __init__(self, skills_file: str = None):
        self.model = None  # Lazy-load on first use
        self.matcher = None  # Lazy-build on first use
        # determine default skills file if not provided
        if not skills_file:
            # backend/app -> backend/models/skills.txt
            base = Path(__file__).resolve().parents[1]
            default = base / "models" / "skills.txt"
            skills_file = str(default) if default.exists() else None
        self.skills = self._load_default_skills(skills_file)
        self.skill_map = {}  # Will be populated when matcher is built

    def _load_default_skills(self, skills_file: str = None) -> List[str]:
        skills = [
            "python", "java", "c++", "sql", "machine learning", "deep learning",
            "nlp", "data analysis", "pandas", "numpy", "docker", "kubernetes",
            "aws", "azure", "gcp", "tensorflow", "pytorch", "scikit-learn",
            "communication", "leadership", "project management", "react", "node.js",
        ]
        # allow external skills file
        if skills_file:
            try:
                with open(skills_file, "r", encoding="utf-8") as f:
                    custom = [l.strip() for l in f if l.strip()]
                    # keep custom skills first, then defaults, preserving order
                    skills = list(dict.fromkeys(custom + skills))
            except Exception:
                pass
        return skills

    def _build_skill_matcher(self):
        nlp = get_nlp()
        self.matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        # map lowercase skill -> canonical skill
        self.skill_map = {}
        patterns = []
        for skill in self.skills:
            # create pattern from skill text
            doc = nlp.make_doc(skill)
            patterns.append(doc)
            self.skill_map[skill.lower()] = skill
        # add as a single match ID
        self.matcher.add("SKILL", patterns)

    def reload_skills(self, skills_file: str = None):
        self.skills = self._load_default_skills(skills_file)
        self._build_skill_matcher()

    def extract_text_and_layout(self, file_obj: BytesIO) -> Dict:
        text_parts = []
        layout = []
        pages = 0
        try:
            file_obj.seek(0)
            with pdfplumber.open(file_obj) as pdf:
                pages = len(pdf.pages)
                for i, page in enumerate(pdf.pages, start=1):
                    txt = page.extract_text() or ""
                    text_parts.append(txt)
                    words = page.extract_words()
                    # capture simple layout info for words
                    for w in words:
                        layout.append({
                            "text": w.get("text"),
                            "page": i,
                            "x0": w.get("x0"),
                            "top": w.get("top"),
                            "x1": w.get("x1"),
                            "bottom": w.get("bottom"),
                        })
        except Exception:
            # fallback: treat as plain text
            try:
                file_obj.seek(0)
                raw = file_obj.read().decode("utf-8", errors="ignore")
                text_parts = [raw]
            except Exception:
                text_parts = [""]

        full_text = "\n".join([p for p in text_parts if p])
        return {"text": full_text, "layout": layout, "pages": pages}

    def detect_skills(self, text: str) -> List[str]:
        # Lazy-build matcher on first use
        if self.matcher is None:
            self._build_skill_matcher()
        
        nlp = get_nlp()
        doc = nlp(text)
        matches = self.matcher(doc)
        found = []
        seen = set()
        for match_id, start, end in matches:
            span = doc[start:end]
            key = span.text.lower()
            canonical = self.skill_map.get(key, span.text)
            if canonical.lower() not in seen:
                seen.add(canonical.lower())
                found.append(canonical)
        return sorted(found)

    def detect_experience_years(self, text: str) -> int:
        # find patterns like '5 years' or '3+ years'
        matches = re.findall(r"(\d{1,2})(?:\+)?\s*(?:years|yrs|year)", text.lower())
        years = [int(m) for m in matches] if matches else []
        return max(years) if years else 0

    def evaluate_resume(self, file_obj: BytesIO, job_description: str = "", required_skills: List[str] = None, preferred_courses: List[str] = None) -> Dict:
        required_skills = required_skills or []
        preferred_courses = preferred_courses or []
        parsed = self.extract_text_and_layout(file_obj)
        text = parsed.get("text", "")
        pages = parsed.get("pages", 0)

        # skills
        found_skills = self.detect_skills(text)
        
        # detect courses mentioned in resume
        found_courses = self.detect_courses(text, preferred_courses)
        years = self.detect_experience_years(text)

        # embeddings similarity
        similarity = 0.0
        if job_description and job_description.strip():
            try:
                if self.model is None:
                    self.model = get_sentence_model()
                emb = self.model.encode([text, job_description], convert_to_tensor=False)
                sim = cosine_similarity([emb[0]], [emb[1]])[0][0]
                # convert from [-1,1] to [0,1]
                similarity = float((sim + 1.0) / 2.0)
            except Exception:
                similarity = 0.0

        # skill coverage
        req_lower = [s.lower() for s in required_skills]
        found_lower = [s.lower() for s in found_skills]
        missing = []
        skill_coverage = 0.0
        if req_lower:
            matched = [s for s in req_lower if s in found_lower]
            missing = [s for s in req_lower if s not in found_lower]
            skill_coverage = len(matched) / len(req_lower)

        # score: weighted sum (similarity & skills) with small boost for experience
        score = 0.6 * similarity + 0.4 * skill_coverage
        # experience boost
        if years >= 5:
            score = min(1.0, score + 0.05)

        # recommendations
        recommendations = []
        for s in missing:
            recommendations.append(f"Consider learning or demonstrating: {s}")
        if not missing and required_skills:
            recommendations.append("All required skills present — strengthen examples in projects/experience sections.")
        if years == 0:
            recommendations.append("Add explicit years of experience for relevant roles (e.g., '3 years') to help scoring.")

        return {
            "text": text[:10000],
            "pages": pages,
            "found_skills": found_skills,
            "missing_skills": missing,
            "found_courses": found_courses,
            "similarity": round(similarity, 4),
            "skill_coverage": round(skill_coverage, 4),
            "score": round(float(score), 4),
            "recommendations": recommendations,
        }

    def detect_courses(self, text: str, preferred_courses: List[str] = None) -> List[str]:
        """
        Detect courses and certifications mentioned in resume that match preferred courses.
        
        Args:
            text: Resume text
            preferred_courses: List of preferred course/certification names to look for
        
        Returns:
            List of matched courses found in the resume
        """
        if not preferred_courses:
            return []
        
        found = []
        text_lower = text.lower()
        
        for course in preferred_courses:
            course_lower = course.lower()
            # Check if course name appears in text (case-insensitive)
            if course_lower in text_lower:
                found.append(course)
        
        return found
