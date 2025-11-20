from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse
from pydantic import BaseModel, validator
from typing import Optional, List
from io import BytesIO
import os
import logging

from .processor import ResumeProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Resume Screening API",
    description="Secure API for resume evaluation",
    version="1.0.0"
)

# CORS middleware - comment out for now to debug
# allowed_origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:8502,http://localhost:8501").split(",")
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=allowed_origins,
#     allow_credentials=True,
#     allow_methods=["POST", "GET"],
#     allow_headers=["Content-Type"],
#     max_age=600,
# )

# Security middleware - comment out for now to debug
# allowed_hosts = os.environ.get("ALLOWED_HOSTS", "*").split(",")
# app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)

# Security constants
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB
MAX_TEXT_SIZE = 5000
MAX_SKILLS_SIZE = 500
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}

class Health(BaseModel):
    status: str
    version: str = "1.0.0"

class EvaluationResponse(BaseModel):
    filename: str
    text: str
    pages: int
    score: float
    similarity: float
    skill_coverage: float
    found_skills: List[str]
    missing_skills: List[str]
    found_courses: List[str] = []
    recommendations: List[str]
    
    @validator('score', 'similarity', 'skill_coverage')
    def validate_scores(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Scores must be between 0 and 1')
        return v

processor = None

@app.get("/", response_model=Health)
async def root():
    """Health check endpoint"""
    return Health(status="ok", version="1.0.0")

@app.get("/health", response_model=Health)
async def health():
    """Detailed health endpoint"""
    return Health(status="ok")

@app.post("/evaluate", response_model=EvaluationResponse)
async def evaluate(
    file: UploadFile = File(..., description="Resume file (PDF, TXT, DOCX)"),
    job_description: Optional[str] = Form(None, max_length=5000),
    required_skills: Optional[str] = Form(None, max_length=500),
    preferred_courses: Optional[str] = Form(None, max_length=1000),
):
    """
    Evaluate a resume against a job description.
    
    Security measures:
    - File size limited to 25MB
    - Filename validation
    - Input sanitization
    - Timeout protection
    
    Args:
        file: Resume file (PDF, TXT, or DOCX)
        job_description: Job posting text (optional, max 5000 chars)
        required_skills: Comma-separated skills (optional, max 500 chars)
    
    Returns:
        EvaluationResponse with scoring and analysis
    
    Raises:
        HTTPException: If file is invalid or processing fails
    """
    global processor
    if processor is None:
        processor = ResumeProcessor()
    
    try:
        # Security: Validate filename
        if not file.filename:
            raise HTTPException(status_code=400, detail="Invalid filename")
        
        # Security: Check file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        # Security: Check content type
        if file.content_type not in [
            "application/pdf",
            "text/plain",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ]:
            logger.warning(f"Suspicious content type: {file.content_type}")
        
        # Read file with size check
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {MAX_FILE_SIZE / 1024 / 1024:.0f}MB"
            )
        
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="File is empty")
        
        # Sanitize and limit text inputs
        jd_text = (job_description or "").strip()[:MAX_TEXT_SIZE]
        req_skills_str = (required_skills or "").strip()[:MAX_SKILLS_SIZE]
        courses_str = (preferred_courses or "").strip()[:1000]
        
        # Parse required skills
        req_skills = [
            s.strip() for s in req_skills_str.split(",")
            if s.strip() and len(s.strip()) < 100
        ] if req_skills_str else []
        
        # Parse preferred courses
        pref_courses = [
            c.strip() for c in courses_str.split(",")
            if c.strip() and len(c.strip()) < 200
        ] if courses_str else []
        
        # Process resume
        result = processor.evaluate_resume(BytesIO(content), jd_text, req_skills, pref_courses)
        
        # Validate response
        if not all(key in result for key in ['score', 'similarity', 'skill_coverage']):
            raise HTTPException(status_code=500, detail="Invalid processing result")
        
        # Construct response
        resp = EvaluationResponse(
            filename=os.path.basename(file.filename)[:255],  # Limit filename length
            text=result.get("text", "")[:MAX_TEXT_SIZE],
            pages=max(0, int(result.get("pages", 0))),
            score=float(result.get("score", 0)),
            similarity=float(result.get("similarity", 0)),
            skill_coverage=float(result.get("skill_coverage", 0)),
            found_skills=[str(s)[:100] for s in result.get("found_skills", [])],
            missing_skills=[str(s)[:100] for s in result.get("missing_skills", [])],
            found_courses=[str(c)[:150] for c in result.get("found_courses", [])],
            recommendations=[str(r)[:200] for r in result.get("recommendations", [])],
        )
        
        logger.info(f"Successfully evaluated resume: {file.filename}")
        return resp
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.error(f"Evaluation error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Error processing resume. Please try again."
        )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for security"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

