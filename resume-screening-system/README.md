# Resume Screening System

An ML-powered resume screening tool that extracts text from PDFs, detects skills, compares resumes against job descriptions using Sentence-BERT embeddings, and generates job-fit scores with recommendations.

## Features

- **PDF/TXT Resume Parsing**: Extract text and layout using pdfplumber
- **Skill Detection**: spaCy PhraseMatcher-based multi-word skill matching
- **Embeddings-based Similarity**: Sentence-BERT (all-MiniLM-L6-v2) for resume-to-job-description matching
- **Job-fit Scoring**: Combined score (60% similarity + 40% skill coverage) with experience boost
- **Smart Recommendations**: Missing skills and actionable improvement suggestions
- **FastAPI Backend**: Async evaluation endpoint at `/evaluate`
- **Streamlit UI**: Upload resumes, paste job descriptions, set required skills, view results
- **Docker Compose**: One-command deployment
- **CI/CD**: GitHub Actions automated testing

## Architecture

```
backend/
  app/
    main.py           # FastAPI server + /evaluate endpoint
    processor.py      # Resume parsing, skill detection, scoring
    model_loader.py   # Sentence-BERT lazy loader
  models/
    skills.txt        # Skill vocabulary (customizable)
  tests/
    test_processor.py   # Unit tests
    test_pdf_extraction.py  # PDF parsing test with reportlab
    samples/            # Sample resumes (sample1.txt, sample2.txt)
  Dockerfile
  requirements.txt

frontend/
  app.py            # Streamlit UI
  .streamlit/
    config.toml     # Streamlit configuration
  Dockerfile
  requirements.txt

docker-compose.yml
.github/workflows/ci.yml  # GitHub Actions CI
```

## Quick Start (Docker)

```powershell
# from repository root
docker-compose up --build
```

Then access:
- Frontend: http://localhost:8501
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## Local Development (without Docker)

```powershell
# create & activate virtual env
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

# install dependencies
python -m pip install -r backend\requirements.txt
python -m pip install -r frontend\requirements.txt

# download spaCy model
python -m spacy download en_core_web_sm

# run backend (in terminal 1)
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# run frontend (in terminal 2)
streamlit run frontend\app.py --server.port 8501 --server.address 0.0.0.0
```

## Testing

```powershell
# install pytest
python -m pip install pytest

# run tests
pytest -q backend\tests
```

Tests include:
- `test_processor.py`: Unit tests for skill detection and scoring (sample1, sample2)
- `test_pdf_extraction.py`: PDF parsing test using reportlab-generated PDFs

## API Endpoint

**POST /evaluate**

Request (multipart form):
- `file`: Resume file (PDF, TXT, DOCX)
- `job_description` (optional): Job posting text
- `required_skills` (optional): Comma-separated skills

Response:
```json
{
  "filename": "resume.pdf",
  "text": "extracted text...",
  "pages": 1,
  "score": 0.75,
  "similarity": 0.82,
  "skill_coverage": 0.6,
  "found_skills": ["python", "pandas", "docker"],
  "missing_skills": ["kubernetes"],
  "recommendations": [
    "Consider learning or demonstrating: kubernetes",
    "Strengthen examples in projects/experience sections."
  ]
}
```

## Customization

### Add Custom Skills

Edit `backend/models/skills.txt` (one skill per line):
```
python
machine learning
docker
custom-skill
```

The `ResumeProcessor` will load and match these automatically using PhraseMatcher.

### Adjust Scoring Weights

In `backend/app/processor.py`, `evaluate_resume()`:
```python
score = 0.6 * similarity + 0.4 * skill_coverage  # Adjust weights
```

### Change Sentence-BERT Model

Set environment variable or edit `backend/app/model_loader.py`:
```bash
SBERT_MODEL=all-mpnet-base-v2 docker-compose up --build
```

## CI/CD

GitHub Actions runs tests automatically on push/PR to `main` or `master` branches.
See `.github/workflows/ci.yml`.

## Dependencies

- **Backend**: sentence-transformers, fastapi, uvicorn, pdfplumber, scikit-learn, spacy, reportlab
- **Frontend**: streamlit, requests
- **Testing**: pytest

## Notes

- First run downloads the Sentence-BERT model (~100MB) and spaCy model (~50MB)
- PDF extraction works best with standard PDFs; OCR-scanned PDFs are not supported
- Skill matching is case-insensitive and supports multi-word skills (e.g., "machine learning")
