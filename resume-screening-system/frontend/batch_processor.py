import streamlit as st
import pandas as pd
import requests
import json
from urllib.parse import urlparse
import tempfile
import os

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
    page_title="Resume Batch Processor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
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
st.title("📊 Batch Resume Processor from Dataset")
st.markdown("*Load and analyze resumes from CSV dataset*")

# Sidebar
with st.sidebar:
    st.markdown("### 📋 Features")
    st.markdown("""
    ✓ Load from CSV
    ✓ Batch processing
    ✓ Category filtering
    ✓ Progress tracking
    ✓ Export results
    """)
    st.divider()
    st.markdown("**Status**: ✅ Ready")

# Main content
tab1, tab2 = st.tabs(["📂 CSV Dataset", "📁 Manual Upload"])

with tab1:
    st.markdown("### 📂 Load from Resume Dataset")
    
    csv_path = "C:\\project 1\\Dataset\\Resume\\Resume.csv"
    
    if os.path.exists(csv_path):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.success(f"✅ Dataset found: Resume.csv (~56MB)")
        
        with col2:
            if st.button("📥 Load Dataset", use_container_width=True):
                st.session_state.loading_csv = True
        
        if "loading_csv" in st.session_state and st.session_state.loading_csv:
            with st.spinner("Loading CSV... This may take a minute"):
                try:
                    df = pd.read_csv(csv_path, nrows=5000)  # Limit to 5000 for performance
                    st.session_state.csv_data = df
                    st.success(f"✅ Loaded {len(df)} resumes from dataset")
                except Exception as e:
                    st.error(f"❌ Error loading CSV: {str(e)}")
                    st.session_state.loading_csv = False
        
        if "csv_data" in st.session_state:
            df = st.session_state.csv_data
            
            st.divider()
            st.markdown("### 🎯 Select Resumes to Analyze")
            
            # Category filter
            categories = ["All"] + sorted(df["Category"].unique().tolist())
            selected_category = st.selectbox("Filter by Category", categories)
            
            if selected_category != "All":
                df_filtered = df[df["Category"] == selected_category]
            else:
                df_filtered = df
            
            # Number selector
            max_resumes = min(len(df_filtered), 100)
            num_to_analyze = st.slider(
                "Number of resumes to analyze",
                min_value=1,
                max_value=max_resumes,
                value=min(10, max_resumes),
                step=1
            )
            
            st.info(f"📊 {len(df_filtered)} resumes available in {selected_category if selected_category != 'All' else 'all categories'}")
            
            st.divider()
            
            # Job description and skills
            col1, col2 = st.columns(2)
            
            with col1:
                job_desc = st.text_area(
                    "Job Description (optional)",
                    height=100,
                    placeholder="Paste job posting..."
                )
            
            with col2:
                skills = st.text_input(
                    "Required Skills (comma-separated, optional)",
                    placeholder="Python, AWS, Docker"
                )
            
            st.divider()
            
            # Preferred courses section
            st.markdown("### 📚 Preferred Courses & Certifications")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                courses_input = st.text_area(
                    "Preferred Courses/Certifications (optional)",
                    height=80,
                    placeholder="e.g., AWS Solutions Architect, Google Cloud Certified, PMP, CISSP",
                    help="List courses, certifications, or training programs you prefer candidates to have"
                )
            
            with col2:
                st.write("")  # Spacing
                show_course_tips = st.checkbox("Show tips", value=False, key="course_tips")
                
                if show_course_tips:
                    st.info("""
                    **Tips:**
                    - One per line or comma-separated
                    - Include certification names
                    - Add course platforms (Coursera, Udacity, etc.)
                    - Industry certifications boost matching
                    """)
            
            # Parse courses
            preferred_courses = []
            if courses_input.strip():
                # Split by newline or comma
                course_list = [c.strip() for c in courses_input.replace("\n", ",").split(",") if c.strip()]
                preferred_courses = course_list[:20]  # Limit to 20 courses
                
                if preferred_courses:
                    st.markdown(f"✅ {len(preferred_courses)} course(s) selected:")
                    cols = st.columns(3)
                    for idx, course in enumerate(preferred_courses):
                        cols[idx % 3].caption(f"🎓 {course}")
            
            st.divider()
            if st.button("⚡ Analyze Selected Resumes", use_container_width=True):
                df_to_analyze = df_filtered.head(num_to_analyze)
                results_list = []
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for loop_idx, (idx, row) in enumerate(df_to_analyze.iterrows()):
                    status_text.text(f"Analyzing {loop_idx+1}/{num_to_analyze}: {row.get('Category', 'Unknown')}")
                    
                    try:
                        resume_text = row.get("Resume_str", "")
                        
                        # Create temporary text file
                        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp:
                            tmp.write(resume_text)
                            tmp_path = tmp.name
                        
                        # Read and send to backend
                        with open(tmp_path, 'rb') as f:
                            files = {"file": (f"resume_{idx}.txt", f)}
                            data = {
                                "job_description": job_desc.strip()[:5000],
                                "required_skills": skills.strip()[:500],
                                "preferred_courses": ",".join(preferred_courses)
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
                            result["category"] = row.get("Category", "Unknown")
                            result["csv_id"] = row.get("ID", "Unknown")
                            results_list.append(result)
                        
                        # Clean up
                        os.unlink(tmp_path)
                        
                    except Exception as e:
                        st.warning(f"⚠️ Error processing resume {idx}: {str(e)}")
                    
                    progress_bar.progress((loop_idx + 1) / len(df_to_analyze))
                
                progress_bar.empty()
                status_text.success(f"✅ Analyzed {len(results_list)}/{num_to_analyze} resumes")
                st.session_state.batch_results = results_list
            
            # Display results
            if "batch_results" in st.session_state and st.session_state.batch_results:
                st.divider()
                results = st.session_state.batch_results
                
                # Summary table
                st.markdown("### 📊 Results Summary")
                
                summary_data = {
                    "Category": [r.get("category", "Unknown") for r in results],
                    "Job-Fit %": [f"{r.get('score', 0):.0%}" for r in results],
                    "Similarity %": [f"{r.get('similarity', 0):.0%}" for r in results],
                    "Skills Match %": [f"{r.get('skill_coverage', 0):.0%}" for r in results],
                    "Pages": [r.get("pages", 0) for r in results]
                }
                
                st.dataframe(summary_data, use_container_width=True)
                
                # Statistics
                st.divider()
                st.markdown("### 📈 Statistics")
                
                col1, col2, col3, col4 = st.columns(4)
                avg_score = sum(r.get('score', 0) for r in results) / len(results)
                avg_sim = sum(r.get('similarity', 0) for r in results) / len(results)
                avg_skill = sum(r.get('skill_coverage', 0) for r in results) / len(results)
                
                col1.metric("Avg Job-Fit", f"{avg_score:.0%}")
                col2.metric("Avg Similarity", f"{avg_sim:.0%}")
                col3.metric("Avg Skill Match", f"{avg_skill:.0%}")
                col4.metric("Total Analyzed", len(results))
                
                # Detailed results
                st.divider()
                st.markdown("### 📋 Detailed Results")
                
                for idx, result in enumerate(results, 1):
                    with st.expander(f"#{idx} {result.get('category', 'Unknown')} - Score: {result.get('score', 0):.0%}"):
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Job-Fit", f"{result.get('score', 0):.0%}")
                        col2.metric("Similarity", f"{result.get('similarity', 0):.0%}")
                        col3.metric("Skill Match", f"{result.get('skill_coverage', 0):.0%}")
                        col4.metric("Pages", result.get("pages", 0))
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**✅ Found Skills**")
                            for skill in result.get('found_skills', [])[:5]:
                                st.markdown(f'<span class="skill-badge skill-found">{skill}</span>', unsafe_allow_html=True)
                        
                        with col2:
                            st.markdown("**⚠️ Missing Skills**")
                            for skill in result.get('missing_skills', [])[:5]:
                                st.markdown(f'<span class="skill-badge skill-missing">{skill}</span>', unsafe_allow_html=True)
                        
                        # Display found courses if any
                        found_courses = result.get('found_courses', [])
                        if found_courses:
                            st.markdown("**🎓 Courses/Certifications Found**")
                            cols = st.columns(2)
                            for idx, course in enumerate(found_courses):
                                cols[idx % 2].success(f"✅ {course}")
                
                # Download results
                st.divider()
                batch_json = json.dumps(results, indent=2)
                st.download_button(
                    "📥 Download Results (JSON)",
                    batch_json,
                    "batch_results.json",
                    "application/json"
                )
    else:
        st.error(f"❌ Dataset not found at {csv_path}")
        st.info("Place Resume.csv in: C:\\project 1\\Dataset\\Resume\\Resume.csv")

with tab2:
    st.markdown("### 📁 Manual Resume Upload")
    st.markdown("Upload files directly instead of using dataset")
    
    with st.form("manual_upload"):
        uploaded_files = st.file_uploader(
            "Upload multiple resumes",
            type=["pdf", "txt", "docx"],
            accept_multiple_files=True
        )
        
        job_desc = st.text_area("Job Description", height=100)
        skills = st.text_input("Required Skills (comma-separated)")
        
        if st.form_submit_button("⚡ Analyze", use_container_width=True):
            if uploaded_files:
                results = []
                progress_bar = st.progress(0)
                
                for idx, file in enumerate(uploaded_files):
                    try:
                        files = {"file": (file.name, file.getvalue())}
                        data = {
                            "job_description": job_desc[:5000],
                            "required_skills": skills[:500]
                        }
                        
                        response = requests.post(
                            f"{BACKEND_URL}/evaluate",
                            files=files,
                            data=data,
                            timeout=120,
                            verify=True
                        )
                        response.raise_for_status()
                        results.append(response.json())
                    except Exception as e:
                        st.warning(f"Error: {file.name} - {str(e)}")
                    
                    progress_bar.progress((idx + 1) / len(uploaded_files))
                
                if results:
                    st.success(f"✅ Analyzed {len(results)} resumes")
                    st.json(results)
