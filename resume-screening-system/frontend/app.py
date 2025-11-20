import streamlit as st
import requests
import json
from urllib.parse import urlparse

# Configuration with security validation
BACKEND_URL = st.secrets.get("backend_url", "http://localhost:8000")

# Validate backend URL (security: prevent SSRF attacks)
def validate_backend_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ["http", "https"]:
            return False
        if not parsed.netloc:
            return False
        return True
    except:
        return False

if not validate_backend_url(BACKEND_URL):
    st.error("Invalid backend URL configuration")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Resume Screening",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for enhanced styling
st.markdown("""
<style>
    .skill-badge {
        display: inline-block;
        background: #e0e0e0;
        padding: 6px 14px;
        border-radius: 20px;
        margin: 4px;
        font-size: 0.9em;
    }
    .skill-found {
        background: #4caf50 !important;
        color: white !important;
    }
    .skill-missing {
        background: #ff9800 !important;
        color: white !important;
    }
    .rec-box {
        background: #f0f7ff;
        border-left: 4px solid #2196f3;
        padding: 12px;
        margin: 8px 0;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.title("📄 Resume Screening System")
st.markdown("*AI-powered resume evaluation with job-fit scoring*")

# Sidebar
with st.sidebar:
    st.markdown("### 📋 How to Use")
    st.markdown("""
    1. Upload a resume (PDF, TXT, DOCX)
    2. Paste job description (optional)
    3. Enter required skills (optional)
    4. Click Evaluate
    """)
    st.divider()
    st.markdown("### 🔒 Security Features")
    st.markdown("✓ Secure file upload\n✓ No permanent storage\n✓ Input validation\n✓ SSL/TLS support")
    st.markdown("**Status**: ✅ Ready")

st.markdown("Evaluate multiple resumes at once using AI-powered analysis.")

# Tab selection
tab1, tab2 = st.tabs(["📁 Batch Analysis", "📄 Single Resume"])

with tab1:
    st.markdown("### 📁 Analyze Multiple Resumes")
    
    # Batch form
    with st.form("batch_form", clear_on_submit=False):
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### 📤 Upload Resumes")
            uploaded_files = st.file_uploader(
                "Upload multiple files",
                type=["pdf", "txt", "docx"],
                accept_multiple_files=True,
                help="Max 25MB per file"
            )
            if uploaded_files:
                st.success(f"✓ {len(uploaded_files)} file(s) selected")
                for f in uploaded_files:
                    st.caption(f"  • {f.name} ({f.size/1024:.0f}KB)")
        
        with col2:
            st.markdown("#### 💼 Job Description")
            batch_job_desc = st.text_area(
                "Job details (optional, applies to all)",
                height=120,
                placeholder="Paste job posting..."
            )
        
        st.markdown("#### 🎯 Required Skills")
        batch_skills = st.text_input(
            "Skills (comma-separated, optional)",
            placeholder="Python, AWS, Docker"
        )
        
        st.markdown("#### 📚 Preferred Courses & Certifications")
        batch_courses = st.text_input(
            "Courses/Certifications (comma-separated, optional)",
            placeholder="AWS Solutions Architect, Google Cloud Certified, PMP",
            key="batch_courses"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            batch_submit = st.form_submit_button("⚡ Analyze All", use_container_width=True)
        with col2:
            st.form_submit_button("🔄 Clear", use_container_width=True)
    
    if batch_submit:
        if not uploaded_files:
            st.warning("⚠️ Please upload at least one resume")
        else:
            # Validate files
            invalid_files = [f for f in uploaded_files if f.size > 25 * 1024 * 1024]
            if invalid_files:
                st.error(f"❌ {len(invalid_files)} file(s) exceed 25MB limit")
            else:
                results_list = []
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for idx, uploaded_file in enumerate(uploaded_files):
                    status_text.text(f"Analyzing {idx+1}/{len(uploaded_files)}: {uploaded_file.name}")
                    
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                        data = {
                            "job_description": batch_job_desc.strip()[:5000],
                            "required_skills": batch_skills.strip()[:500],
                            "preferred_courses": batch_courses.strip()[:1000]
                        }
                        
                        response = requests.post(
                            f"{BACKEND_URL}/evaluate",
                            files=files,
                            data=data,
                            timeout=120,
                            verify=True
                        )
                        response.raise_for_status()
                        result = response.json()
                        results_list.append(result)
                        
                    except Exception as e:
                        st.warning(f"⚠️ Error processing {uploaded_file.name}: {str(e)}")
                    
                    progress_bar.progress((idx + 1) / len(uploaded_files))
                
                status_text.success(f"✅ Analyzed {len(results_list)}/{len(uploaded_files)} resumes")
                progress_bar.empty()
                
                if results_list:
                    # Summary table
                    st.divider()
                    st.markdown("### 📊 Summary")
                    
                    summary_data = {
                        "Resume": [r.get('filename', 'Unknown') for r in results_list],
                        "Job-Fit %": [f"{r.get('score', 0):.0%}" for r in results_list],
                        "Similarity %": [f"{r.get('similarity', 0):.0%}" for r in results_list],
                        "Skills Match %": [f"{r.get('skill_coverage', 0):.0%}" for r in results_list],
                        "Pages": [r.get('pages', 0) for r in results_list]
                    }
                    st.dataframe(summary_data, use_container_width=True)
                    
                    st.divider()
                    
                    # Detailed results
                    st.markdown("### 📋 Detailed Results")
                    for idx, result in enumerate(results_list, 1):
                        with st.expander(f"📄 {idx}. {result.get('filename', 'Resume')} - Score: {result.get('score', 0):.0%}"):
                            col1, col2, col3, col4 = st.columns(4)
                            col1.metric("Job-Fit", f"{result.get('score', 0):.0%}")
                            col2.metric("Similarity", f"{result.get('similarity', 0):.0%}")
                            col3.metric("Skill Match", f"{result.get('skill_coverage', 0):.0%}")
                            col4.metric("Pages", result.get('pages', 0))
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("**✅ Found Skills**")
                                for skill in result.get('found_skills', []):
                                    st.markdown(f'<span class="skill-badge skill-found">{skill}</span>', unsafe_allow_html=True)
                            
                            with col2:
                                st.markdown("**⚠️ Missing Skills**")
                                for skill in result.get('missing_skills', []):
                                    st.markdown(f'<span class="skill-badge skill-missing">{skill}</span>', unsafe_allow_html=True)
                            
                            if result.get('recommendations'):
                                st.markdown("**💡 Recommendations**")
                                for rec in result.get('recommendations', []):
                                    st.markdown(f'<div class="rec-box">{rec}</div>', unsafe_allow_html=True)
                    
                    # Batch download
                    st.divider()
                    batch_json = json.dumps(results_list, indent=2)
                    st.download_button(
                        "📥 Download All Results",
                        batch_json,
                        "batch_results.json",
                        "application/json"
                    )

with tab2:
    st.markdown("### 📄 Single Resume Analysis")
    
    with st.form("resume_form", clear_on_submit=True):
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### 📤 Resume")
            uploaded_file = st.file_uploader(
                "Upload file",
                type=["pdf", "txt", "docx"],
                help="Max 25MB"
            )
            if uploaded_file:
                st.success(f"✓ {uploaded_file.name} ({uploaded_file.size/1024:.0f}KB)")
        
        with col2:
            st.markdown("#### 💼 Job Description")
            job_description = st.text_area(
                "Job details (optional)",
                height=120,
                placeholder="Paste job posting..."
            )
        
        st.markdown("#### 🎯 Required Skills")
        required_skills = st.text_input(
            "Skills (comma-separated, optional)",
            placeholder="Python, AWS, Docker"
        )
        
        st.markdown("#### 📚 Preferred Courses & Certifications")
        preferred_courses = st.text_input(
            "Courses/Certifications (comma-separated, optional)",
            placeholder="AWS Solutions Architect, Google Cloud Certified, PMP",
            help="Preferred certifications or courses"
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            submit = st.form_submit_button("⚡ Evaluate", use_container_width=True)
        with col2:
            st.form_submit_button("🔄 Clear", use_container_width=True)
    
    if submit:
        if not uploaded_file:
            st.warning("⚠️ Please upload a resume")
        else:
            # Security: File size check
            if uploaded_file.size > 25 * 1024 * 1024:
                st.error("❌ File exceeds 25MB limit")
            else:
                with st.spinner("🔄 Analyzing..."):
                    try:
                        # Prepare request with security measures
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                        data = {
                            "job_description": job_description.strip()[:5000],
                            "required_skills": required_skills.strip()[:500],
                            "preferred_courses": preferred_courses.strip()[:1000]
                        }
                        
                        # Request with timeout and SSL verification
                        response = requests.post(
                            f"{BACKEND_URL}/evaluate",
                            files=files,
                            data=data,
                            timeout=120,
                            verify=True
                        )
                        response.raise_for_status()
                        result = response.json()
                        
                        # Results display
                        st.divider()
                        st.success("✅ Analysis Complete")
                        
                        # Score metrics
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Job-Fit Score", f"{result.get('score', 0):.0%}")
                        col2.metric("Similarity", f"{result.get('similarity', 0):.0%}")
                        col3.metric("Skill Match", f"{result.get('skill_coverage', 0):.0%}")
                        col4.metric("Pages", result.get('pages', 0))
                        
                        st.divider()
                        
                        # Skills section
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("### ✅ Found Skills")
                            found = result.get('found_skills', [])
                            if found:
                                for skill in found:
                                    st.markdown(
                                        f'<span class="skill-badge skill-found">{skill}</span>',
                                        unsafe_allow_html=True
                                    )
                            else:
                                st.info("No skills found")
                        
                        with col2:
                            st.markdown("### ⚠️ Missing Skills")
                            missing = result.get('missing_skills', [])
                            if missing:
                                for skill in missing:
                                    st.markdown(
                                        f'<span class="skill-badge skill-missing">{skill}</span>',
                                        unsafe_allow_html=True
                                    )
                            else:
                                st.success("✓ All required skills found!")
                        
                        st.divider()
                        
                        # Courses section
                        found_courses = result.get('found_courses', [])
                        if found_courses:
                            st.markdown("### 🎓 Courses/Certifications Found")
                            cols = st.columns(2)
                            for idx, course in enumerate(found_courses):
                                cols[idx % 2].success(f"✅ {course}")
                            st.divider()
                        
                        # Recommendations
                        st.markdown("### 💡 Recommendations")
                        recs = result.get('recommendations', [])
                        if recs:
                            for i, rec in enumerate(recs, 1):
                                st.markdown(
                                    f'<div class="rec-box"><b>{i}.</b> {rec}</div>',
                                    unsafe_allow_html=True
                                )
                        else:
                            st.success("✓ Excellent match!")
                        
                        st.divider()
                        
                        # Expandable sections
                        with st.expander("📝 Extracted Text"):
                            st.text_area(
                                "Resume text",
                                value=result.get('text', '')[:5000],
                                height=250,
                                disabled=True
                            )
                        
                        with st.expander("🔧 JSON Response"):
                            st.json(result)
                        
                        # Download button
                        st.divider()
                        json_data = json.dumps(result, indent=2)
                        st.download_button(
                            "📥 Download Results",
                            json_data,
                            "results.json",
                            "application/json"
                        )
                        
                    except requests.exceptions.Timeout:
                        st.error("❌ Request timeout - backend unavailable")
                    except requests.exceptions.ConnectionError:
                        st.error("❌ Cannot connect to backend")
                    except requests.exceptions.HTTPError as e:
                        st.error(f"❌ Backend error: {e.response.status_code}")
                    except json.JSONDecodeError:
                        st.error("❌ Invalid response from backend")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
