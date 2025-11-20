# Backend Security Enhancements

## Overview
Backend now implements comprehensive security measures to protect against common web vulnerabilities.

## Security Features Implemented

### 1. Input Validation
- **File Size Limit**: 25MB maximum per upload
- **File Extension Validation**: Only `.pdf`, `.txt`, `.docx` allowed
- **Content Type Verification**: Checks MIME type
- **Text Length Limits**: 
  - Job description: max 5000 characters
  - Required skills: max 500 characters
  - Individual fields: max 100-200 characters
- **Empty File Check**: Rejects zero-byte files

### 2. Trusted Host Middleware
- Restricts requests to known trusted hosts
- Configurable via `ALLOWED_HOSTS` environment variable
- Defaults to `*` for development, restrict in production
- Prevents Host Header Injection attacks

### 3. CORS Configuration
- **Restricted Origins**: Limited to specific frontend origins
- **Allowed Methods**: POST and GET only (no PUT/DELETE/PATCH)
- **Allowed Headers**: Only Content-Type
- **Max Age**: 600 seconds (10 minutes)
- **Credentials**: Required for authentication
- **Configurable Origins**: Set via `ALLOWED_ORIGINS` environment variable
- **Default**: `http://localhost:8502,http://localhost:8501`

### 4. Output Validation
- All response data validated with Pydantic models
- Score ranges verified (0-1 for all metrics)
- Array lengths capped to prevent memory exhaustion
- String lengths truncated before response
- No sensitive error details leaked to client

### 5. Comprehensive Logging
- All file uploads logged with filename
- Error conditions logged for debugging
- Suspicious content types flagged
- Failed validation attempts recorded
- Error logger prevents sensitive data exposure

### 6. Exception Handling
- Global exception handler for unhandled errors
- No stack traces leaked to client
- Generic error messages for security
- Proper HTTP status codes (400, 413, 500)
- HTTPException for controlled error responses

### 7. Data Sanitization
- Filename length limited to 255 characters
- Skills list filtered and trimmed
- All input strings stripped of whitespace
- Recommendation text truncated to 200 chars
- Skill names limited to 100 characters

## Configuration

### Environment Variables

```bash
# Set allowed hosts (comma-separated)
export ALLOWED_HOSTS="localhost,example.com"

# Set allowed CORS origins (comma-separated)
export ALLOWED_ORIGINS="http://localhost:8502,https://frontend.example.com"
```

### Defaults (Development)
```
ALLOWED_HOSTS = "*"
ALLOWED_ORIGINS = "http://localhost:8502,http://localhost:8501"
```

## Usage Example

```bash
# Development (permissive)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production (restrictive)
export ALLOWED_HOSTS="example.com"
export ALLOWED_ORIGINS="https://frontend.example.com"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --ssl-keyfile key.pem --ssl-certfile cert.pem
```

## API Response Structure

All responses use consistent error format:

### Success (200)
```json
{
  "filename": "resume.pdf",
  "text": "...",
  "pages": 2,
  "score": 0.85,
  "similarity": 0.78,
  "skill_coverage": 0.92,
  "found_skills": ["Python", "FastAPI"],
  "missing_skills": ["Kubernetes"],
  "recommendations": ["Consider learning Kubernetes"]
}
```

### Error (400/413/500)
```json
{
  "detail": "Error message (no sensitive data)"
}
```

## Security Best Practices

### For Deployment
1. ✅ Enable HTTPS/SSL (use proper certificates)
2. ✅ Restrict ALLOWED_HOSTS and ALLOWED_ORIGINS
3. ✅ Set up rate limiting (e.g., 10 req/min per IP)
4. ✅ Enable API authentication/API keys
5. ✅ Set up monitoring and alerting
6. ✅ Use secret management for credentials
7. ✅ Enable request logging and audit trails
8. ✅ Implement DDoS protection (CloudFlare, AWS Shield, etc.)

### For Development
- Use the provided defaults
- Frontend and Backend should be on localhost
- Mock sensitive data for testing

## Code Changes Summary

### main.py
- Added `TrustedHostMiddleware` for host validation
- Updated CORS middleware with restrictive configuration
- Added file size and type validation
- Added input sanitization and length limits
- Added comprehensive error handling
- Added request logging
- Added Pydantic validators for response data
- Added global exception handler

### New Constants
```python
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB
MAX_TEXT_SIZE = 5000               # Job description
MAX_SKILLS_SIZE = 500              # Required skills
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}
```

## Testing Security

### Test File Size Limit
```bash
# Create a 30MB file and try to upload
dd if=/dev/zero of=large.txt bs=1M count=30

# Should return 413 Payload Too Large
```

### Test Invalid File Type
```bash
# Create a .exe file and try to upload
# Should return 400 Bad Request
```

### Test CORS
```bash
# Request from disallowed origin
curl -H "Origin: http://example.com" http://localhost:8000/evaluate
# Should fail CORS check
```

### Test Input Sanitization
```bash
# Send overly long text
curl -X POST http://localhost:8000/evaluate \
  -F "file=@resume.pdf" \
  -F "job_description=$(head -c 10000 /dev/zero | tr '\0' 'A')"
# Should truncate to 5000 chars
```

## Monitoring & Alerts

Set up monitoring for:
1. Failed file upload attempts
2. Invalid content type detections
3. Large file rejections (413 errors)
4. CORS rejections
5. Processing timeouts (>120s)
6. Unusual error rates

## Related Files
- `frontend/app.py` - Frontend security measures (URL validation, SSL verification, input limits)
- `backend/requirements.txt` - All dependencies pinned to specific versions
- `docker-compose.yml` - Container orchestration with network isolation
