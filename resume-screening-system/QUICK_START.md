# Quick Start Guide - Resume Screening System

## 🚀 System Ready for Use

Your Resume Screening System is **fully configured, secured, and ready to run**.

---

## System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  User (Browser)                     │
│           http://localhost:8502                     │
│                                                     │
│  ┌──────────────────────────────────────────────┐  │
│  │   Frontend (Streamlit)                        │  │
│  │   ✅ Modern UI with metrics & badges         │  │
│  │   ✅ Security hardened                       │  │
│  │   ✅ Professional styling                    │  │
│  └──────────────────────────────────────────────┘  │
│                      │                              │
│                      │ HTTP/HTTPS                   │
│                      ▼                              │
│  ┌──────────────────────────────────────────────┐  │
│  │   Backend (FastAPI)                          │  │
│  │   Port: 8000                                 │  │
│  │   ✅ Security middleware configured         │  │
│  │   ✅ Input/output validation                │  │
│  │   ✅ CORS restrictions active               │  │
│  └──────────────────────────────────────────────┘  │
│                      │                              │
│                      ▼                              │
│  ┌──────────────────────────────────────────────┐  │
│  │   ML Pipeline (Python)                       │  │
│  │   - PDF/Text parsing                         │  │
│  │   - Skill detection (spaCy)                  │  │
│  │   - Similarity scoring (Sentence-BERT)      │  │
│  │   - Resume evaluation                        │  │
│  └──────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

---

## Prerequisites

✅ Python 3.11 installed
✅ Virtual environment (.venv) created and activated
✅ All dependencies installed
✅ Port 8000 and 8502 available

**Verify setup:**
```powershell
# Check Python version
python --version
# Expected: Python 3.11.x

# Check virtual environment
python -m pip list
# Should show: fastapi, streamlit, sentence-transformers, spacy, etc.
```

---

## Running the System

### Option 1: Two Terminal Windows (Recommended for Development)

**Terminal 1 - Backend:**
```powershell
cd "C:\project 1\resume-screening-system\backend"
python -m uvicorn app.main:app --reload --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

**Terminal 2 - Frontend:**
```powershell
cd "C:\project 1\resume-screening-system\frontend"
streamlit run app.py --server.port 8502
```

**Expected output:**
```
  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8502
```

**Then:**
1. Open browser to http://localhost:8502
2. Upload a resume (PDF, TXT, or DOCX)
3. Optionally add job description and required skills
4. Click "Evaluate Resume"
5. View results with metrics, skill badges, and recommendations
6. Download results as JSON

---

### Option 2: Docker Compose (Production-like)

```powershell
cd "C:\project 1\resume-screening-system"
docker-compose up --build
```

**Access:**
- Frontend: http://localhost:8502
- Backend: http://localhost:8000
- Health check: http://localhost:8000/health

**Stop:**
```powershell
docker-compose down
```

---

## Using the Application

### Step 1: Upload Resume
1. Click the file uploader
2. Select a PDF, TXT, or DOCX file (max 25MB)
3. File validation occurs automatically

### Step 2: (Optional) Add Job Details
1. Paste job description (max 5000 characters)
2. List required skills (comma-separated, max 500 characters)
3. Both are optional but improve accuracy

### Step 3: Evaluate
1. Click "🔍 Evaluate Resume" button
2. Wait for processing (~5 seconds for typical resume)
3. Spinner shows while processing

### Step 4: Review Results
1. **Metrics Dashboard**: See key scores at a glance
   - Job-Fit Score (0-100%)
   - Similarity Score (0-100%)
   - Skill Match (0-100%)
   - Page Count

2. **Skill Analysis**:
   - ✅ Found Skills (green badges)
   - ❌ Missing Skills (orange badges)

3. **Recommendations**: Actionable suggestions for improvement

4. **Download**: Export results as JSON file

---

## API Endpoints (Backend)

### Health Check
```bash
GET http://localhost:8000/health

Response:
{
  "status": "ok",
  "version": "1.0.0"
}
```

### Evaluate Resume
```bash
POST http://localhost:8000/evaluate

Request:
- file: Resume file (PDF, TXT, or DOCX)
- job_description: Optional job posting text
- required_skills: Optional comma-separated skills

Response:
{
  "filename": "resume.pdf",
  "text": "Full extracted text...",
  "pages": 2,
  "score": 0.85,
  "similarity": 0.78,
  "skill_coverage": 0.92,
  "found_skills": ["Python", "FastAPI"],
  "missing_skills": ["Kubernetes"],
  "recommendations": ["Consider learning Kubernetes"]
}
```

**Example with cURL:**
```bash
curl -X POST http://localhost:8000/evaluate \
  -F "file=@resume.pdf" \
  -F "job_description=Senior Python Developer" \
  -F "required_skills=Python,FastAPI,Docker"
```

---

## Security Features

### Frontend Security ✅
- **URL Validation**: Prevents SSRF attacks
- **SSL/TLS**: Certificate verification enabled
- **Input Limits**: Prevents XSS and memory attacks
- **File Size**: 25MB maximum
- **Timeout**: 120-second protection
- **Error Handling**: No sensitive data exposed

### Backend Security ✅
- **CORS**: Restricted to localhost:8502
- **Trusted Hosts**: Host header validation
- **File Validation**: Extension whitelist, size limits
- **Input Sanitization**: All inputs validated and limited
- **Output Validation**: Pydantic models ensure data integrity
- **Logging**: All operations logged for security audit
- **Exception Handling**: Prevents information leakage

### Production Hardening ✅
```powershell
# Set environment variables for production
$env:ALLOWED_HOSTS = "yourdomain.com"
$env:ALLOWED_ORIGINS = "https://yourdomain.com"
```

---

## Testing the System

### Quick Test
```powershell
# Terminal 3: Run validation
cd "C:\project 1\resume-screening-system"
python validate_all.py
```

Expected: All tests pass ✅

### Manual Testing
1. Test with sample resume
2. Test with oversized file (should fail)
3. Test with invalid file type (should fail)
4. Test download functionality
5. Test error handling

---

## Troubleshooting

### Port Already in Use
```powershell
# Find process using port 8000
Get-NetTCPConnection -LocalPort 8000 | Select-Object OwningProcess

# Kill the process
Stop-Process -Id <PID> -Force
```

### Import Errors
```powershell
# Verify all packages installed
python -m pip list | grep -E "fastapi|streamlit|sentence-transformers"

# Reinstall if needed
python -m pip install -r requirements.txt
```

### Slow First Request
This is normal! The ML model loads on first request (~10 seconds).
Subsequent requests will be fast (model cached in memory).

### CORS Errors
Verify:
1. Backend is running on 8000
2. Frontend is running on 8502
3. ALLOWED_ORIGINS environment variable is set correctly

### PDF Parsing Issues
Supported formats:
- ✅ Standard PDF files
- ✅ Text files (.txt)
- ✅ Word documents (.docx)
- ❌ Images in PDF (use OCR pre-processing if needed)

---

## File Locations

```
C:\project 1\resume-screening-system\
├── backend/
│   └── app/main.py           (FastAPI server)
├── frontend/
│   └── app.py                (Streamlit UI)
├── docker-compose.yml        (Docker configuration)
├── BACKEND_SECURITY.md       (Security guide)
├── SECURITY_UI_COMPLETION.md (Implementation details)
├── VALIDATION_COMPLETE.md    (Validation report)
└── .streamlit/
    ├── config.toml           (Streamlit config)
    └── secrets.toml          (Backend URL)
```

---

## Performance Notes

| Operation | Time |
|-----------|------|
| File upload | <2s |
| Resume parsing | <3s |
| Similarity scoring | <1s |
| Total evaluation | ~5s |
| First request (model load) | ~10s |
| Cached requests | <5s |

---

## Configuration

### Backend Configuration
```python
# backend/app/main.py
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB
MAX_TEXT_SIZE = 5000               # Job description
MAX_SKILLS_SIZE = 500              # Skills list
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}
```

### Frontend Configuration
```python
# frontend/app.py
BACKEND_URL = "http://localhost:8000"
```

### Change Backend URL
Edit `.streamlit/secrets.toml`:
```toml
backend_url = "http://your-backend:8000"
```

---

## Deployment Options

### Development (Local)
```bash
# 2 terminals: backend + frontend
python -m uvicorn app.main:app --reload --port 8000
streamlit run app.py --server.port 8502
```

### Production (Docker)
```bash
docker-compose up --build
```

### Production (Manual)
```bash
export ALLOWED_HOSTS="yourdomain.com"
export ALLOWED_ORIGINS="https://yourdomain.com"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 \
  --ssl-keyfile cert/key.pem --ssl-certfile cert/cert.pem
```

---

## Next Steps

### Immediate
- [ ] Run the system
- [ ] Test with sample resume
- [ ] Explore all UI features
- [ ] Download results

### Short-term (Optional)
- [ ] Add database (PostgreSQL)
- [ ] Implement authentication
- [ ] Set up rate limiting
- [ ] Add monitoring (Prometheus)

### Long-term (Optional)
- [ ] Deploy to cloud (AWS, Azure, GCP)
- [ ] Scale horizontally with load balancer
- [ ] Add multi-user support
- [ ] Integrate with ATS systems

---

## Support & Documentation

### Documentation Files
- **README.md** - Project overview
- **BACKEND_SECURITY.md** - Security details
- **SECURITY_UI_COMPLETION.md** - Complete implementation
- **VALIDATION_COMPLETE.md** - Validation report
- **This file** - Quick start guide

### Testing Files
- `validate_all.py` - Comprehensive validation
- `test_backend.py` - Backend tests
- `final_validation.py` - Final checks

---

## Quick Commands Reference

```powershell
# Start backend
cd backend; python -m uvicorn app.main:app --reload --port 8000

# Start frontend
cd frontend; streamlit run app.py --server.port 8502

# Check health
curl http://localhost:8000/health

# Run tests
python validate_all.py

# View logs
# Backend: Check terminal running uvicorn
# Frontend: Check terminal running streamlit

# Stop services
# Press Ctrl+C in each terminal
```

---

## System Status

```
✅ Backend: Ready (port 8000)
✅ Frontend: Ready (port 8502)
✅ Security: Hardened
✅ UI: Modern and professional
✅ Documentation: Complete
✅ Testing: Validated
✅ Ready for: Immediate use
```

---

**Ready to start?** Run the commands above and access http://localhost:8502 🚀

*For detailed security information, see BACKEND_SECURITY.md*
*For full implementation details, see SECURITY_UI_COMPLETION.md*
*For validation results, see VALIDATION_COMPLETE.md*
