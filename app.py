import streamlit as st
import pandas as pd
import numpy as np
import re
import nltk
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity
from rake_nltk import Rake  # if installed

try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

st.set_page_config(page_title='Job Prediction Dashboard', layout='wide', page_icon='📊', initial_sidebar_state='expanded')

# Initialize dark mode in session state
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = False

# Custom CSS and layout - COMPLETELY REDESIGNED SaaS DESIGN

def local_css():
    bg_color = '#111827' if st.session_state.dark_mode else '#F9FAFB'
    text_color = '#F3F4F6' if st.session_state.dark_mode else '#1F2937'
    card_bg = '#1F2937' if st.session_state.dark_mode else '#FFFFFF'
    card_border = '#374151' if st.session_state.dark_mode else '#E5E7EB'
    input_bg = '#374151' if st.session_state.dark_mode else '#FFFFFF'
    input_border = '#4B5563' if st.session_state.dark_mode else '#D1D5DB'
    
    st.markdown(f'''
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Poppins:wght@500;600;700&display=swap');

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        html, body, .stApp {{
            background-color: {bg_color};
            color: {text_color};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            transition: background-color 0.3s ease, color 0.3s ease;
        }}

        /* Streamlit overrides */
        .stTabs {{
            gap: 0 !important;
        }}

        .stTabs [data-baseweb="tab-list"] {{
            gap: 2px !important;
            border-bottom: 2px solid {input_border} !important;
            padding-bottom: 0 !important;
        }}

        .stTabs [data-baseweb="tab"] {{
            padding: 12px 20px !important;
            border-radius: 8px 8px 0 0 !important;
            background-color: transparent !important;
            border: none !important;
            color: {text_color} !important;
            font-weight: 500 !important;
            font-size: 14px !important;
            transition: all 0.2s ease !important;
        }}

        .stTabs [data-baseweb="tab"][aria-selected="true"] {{
            color: #4F46E5 !important;
            border-bottom: 3px solid #4F46E5 !important;
            background-color: transparent !important;
        }}

        .stTabs [data-baseweb="tab"]:hover {{
            color: #4F46E5 !important;
        }}

        /* Button styling */
        .stButton > button {{
            background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
            color: white !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 10px 24px !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            height: auto !important;
            box-shadow: 0 4px 15px rgba(79, 70, 229, 0.25) !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            cursor: pointer !important;
        }}

        .stButton > button:hover {{
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(79, 70, 229, 0.4) !important;
        }}

        .stButton > button:active {{
            transform: scale(0.98) !important;
        }}

        /* Input styling */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea,
        .stNumberInput > div > div > input,
        .stSelectbox > div > div > select {{
            background-color: {input_bg} !important;
            border: 1.5px solid {input_border} !important;
            border-radius: 10px !important;
            padding: 10px 14px !important;
            color: {text_color} !important;
            font-size: 14px !important;
            font-family: 'Inter', sans-serif !important;
            transition: all 0.2s ease !important;
        }}

        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus,
        .stNumberInput > div > div > input:focus,
        .stSelectbox > div > div > select:focus {{
            border: 1.5px solid #4F46E5 !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1) !important;
            outline: none !important;
            background-color: {input_bg} !important;
        }}

        .stTextInput > div > div > input::placeholder,
        .stTextArea > div > div > textarea::placeholder {{
            color: {input_border} !important;
        }}

        /* Card styling */
        .card {{
            background: {card_bg};
            border: 1px solid {card_border};
            border-radius: 14px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
            transition: all 0.3s ease;
            animation: slideInUp 0.4s ease-out;
        }}

        .card:hover {{
            box-shadow: 0 8px 32px rgba(79, 70, 229, 0.12);
            transform: translateY(-2px);
        }}

        .card h3 {{
            color: #4F46E5;
            font-size: 20px;
            font-weight: 700;
            margin-bottom: 12px;
            font-family: 'Poppins', sans-serif;
        }}

        /* Keyword chips/tags */
        .keyword-chip {{
            display: inline-block;
            margin: 6px 6px 6px 0;
            padding: 8px 14px;
            border-radius: 20px;
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.1) 0%, rgba(99, 102, 241, 0.1) 100%);
            border: 1.5px solid #4F46E5;
            color: #4F46E5;
            font-weight: 600;
            font-size: 12px;
            transition: all 0.2s ease;
            cursor: default;
        }}

        .keyword-chip:hover {{
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.15) 0%, rgba(99, 102, 241, 0.15) 100%);
            transform: scale(1.05);
        }}

        /* Metric boxes */
        .metric-box {{
            background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
            border: none;
            border-radius: 12px;
            padding: 24px;
            text-align: center;
            margin-bottom: 16px;
            color: white;
            box-shadow: 0 8px 24px rgba(79, 70, 229, 0.3);
            animation: fadeIn 0.4s ease-out;
        }}

        .metric-box.success {{
            background: linear-gradient(135deg, #10B981 0%, #059669 100%);
            box-shadow: 0 8px 24px rgba(16, 185, 129, 0.3);
        }}

        .metric-box.warning {{
            background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%);
            box-shadow: 0 8px 24px rgba(245, 158, 11, 0.3);
        }}

        .metric-box.danger {{
            background: linear-gradient(135deg, #EF4444 0%, #DC2626 100%);
            box-shadow: 0 8px 24px rgba(239, 68, 68, 0.3);
        }}

        .metric-value {{
            font-size: 32px;
            font-weight: 700;
            color: white;
            font-family: 'Poppins', sans-serif;
        }}

        .metric-label {{
            font-size: 13px;
            color: rgba(255, 255, 255, 0.85);
            margin-top: 8px;
            font-weight: 500;
        }}

        /* Job card */
        .job-card {{
            background: {card_bg};
            border: 1px solid {card_border};
            border-radius: 12px;
            padding: 18px;
            margin-bottom: 14px;
            transition: all 0.3s ease;
            animation: slideInUp 0.5s ease-out;
        }}

        .job-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 12px 32px rgba(79, 70, 229, 0.15);
            border-color: #4F46E5;
        }}

        .job-title {{
            font-size: 16px;
            font-weight: 700;
            color: #4F46E5;
            margin-bottom: 8px;
            font-family: 'Poppins', sans-serif;
        }}

        .job-company {{
            font-size: 13px;
            color: {text_color};
            font-weight: 600;
            margin-bottom: 4px;
        }}

        .job-meta {{
            font-size: 12px;
            color: rgba({text_color.lstrip('#')[0:2]}, {text_color.lstrip('#')[2:4]}, {text_color.lstrip('#')[4:6]}, 0.7);
            display: flex;
            gap: 12px;
            margin-bottom: 10px;
            flex-wrap: wrap;
        }}

        .job-match {{
            display: inline-block;
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(5, 150, 105, 0.1) 100%);
            color: #10B981;
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 12px;
            font-weight: 600;
            border: 1px solid #10B981;
        }}

        /* Footer */
        .footer {{
            margin-top: 50px;
            padding: 20px;
            color: rgba({text_color.lstrip('#')[0:2]}, {text_color.lstrip('#')[2:4]}, {text_color.lstrip('#')[4:6]}, 0.6);
            text-align: center;
            font-size: 12px;
            border-top: 1px solid {card_border};
            animation: fadeIn 0.6s ease-out;
        }}

        /* Animations */
        @keyframes slideInUp {{
            from {{
                opacity: 0;
                transform: translateY(20px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes fadeIn {{
            from {{
                opacity: 0;
            }}
            to {{
                opacity: 1;
            }}
        }}

        @keyframes pulse {{
            0%, 100% {{
                opacity: 1;
            }}
            50% {{
                opacity: 0.5;
            }}
        }}

        .loading {{
            animation: pulse 1.5s ease-in-out infinite;
        }}

        /* File uploader styling */
        .uploadedFile {{
            background: {card_bg};
            border: 1px solid #10B981;
            border-radius: 10px;
            padding: 12px;
            margin-top: 10px;
            color: #10B981;
            font-size: 12px;
        }}

        /* Drag and drop area */
        .drag-drop-area {{
            border: 2px dashed #4F46E5;
            border-radius: 12px;
            padding: 40px 20px;
            text-align: center;
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.05) 0%, rgba(99, 102, 241, 0.05) 100%);
            transition: all 0.3s ease;
            cursor: pointer;
        }}

        .drag-drop-area:hover {{
            border-color: #6366F1;
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.1) 0%, rgba(99, 102, 241, 0.1) 100%);
        }}

        .drag-drop-icon {{
            font-size: 48px;
            margin-bottom: 12px;
        }}

        /* Prediction badge */
        .prediction-badge {{
            display: inline-block;
            padding: 10px 16px;
            border-radius: 10px;
            font-weight: 700;
            font-size: 16px;
            font-family: 'Poppins', sans-serif;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        }}

        .prediction-badge.yes {{
            background: linear-gradient(135deg, #10B981 0%, #059669 100%);
            color: white;
        }}

        .prediction-badge.no {{
            background: linear-gradient(135deg, #EF4444 0%, #DC2626 100%);
            color: white;
        }}

        /* Progress bar */
        .progress-bar {{
            background: {input_border};
            border-radius: 10px;
            height: 8px;
            overflow: hidden;
            margin-top: 8px;
        }}

        .progress-fill {{
            background: linear-gradient(90deg, #4F46E5 0%, #6366F1 100%);
            height: 100%;
            border-radius: 10px;
            transition: width 0.5s ease;
        }}

        /* Responsive */
        @media (max-width: 768px) {{
            .card {{
                padding: 16px;
            }}

            .metric-box {{
                padding: 16px;
            }}

            .metric-value {{
                font-size: 24px;
            }}

            .stTabs [data-baseweb="tab"] {{
                padding: 10px 14px !important;
                font-size: 12px !important;
            }}
        }}

        /* Sidebar styling */
        .nav-item {{
            padding: 12px 16px;
            margin-bottom: 8px;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .nav-item:hover {{
            background: rgba(79, 70, 229, 0.1);
            transform: translateX(4px);
        }}

        .nav-item.active {{
            background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
            color: white;
            font-weight: 600;
        }}

        /* Streamlit alert boxes */
        .stSuccess, .stInfo, .stWarning, .stError {{
            border-radius: 10px !important;
            border: 1px solid !important;
            padding: 12px 16px !important;
            font-size: 13px !important;
        }}

        .stSuccess {{
            background-color: rgba(16, 185, 129, 0.1) !important;
            color: #10B981 !important;
            border-color: #10B981 !important;
        }}

        .stWarning {{
            background-color: rgba(245, 158, 11, 0.1) !important;
            color: #F59E0B !important;
            border-color: #F59E0B !important;
        }}

        .stError {{
            background-color: rgba(239, 68, 68, 0.1) !important;
            color: #EF4444 !important;
            border-color: #EF4444 !important;
        }}

        .stInfo {{
            background-color: rgba(79, 70, 229, 0.1) !important;
            color: #4F46E5 !important;
            border-color: #4F46E5 !important;
        }}

        /* Spinner animation */
        .spinner {{
            border: 3px solid rgba(79, 70, 229, 0.1);
            border-radius: 50%;
            border-top: 3px solid #4F46E5;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            display: inline-block;
        }}

        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
    </style>
    ''', unsafe_allow_html=True)


def render_header():
    col1, col2, col3, col4 = st.columns([3, 1, 1, 0.5])
    
    with col1:
        st.markdown('''
        <div style="padding: 20px 0;">
            <h1 style="margin: 0; font-family: 'Poppins', sans-serif; font-size: 28px; font-weight: 700; color: #4F46E5; background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">
                📊 Job Prediction Dashboard
            </h1>
            <p style="margin: 8px 0 0 0; color: #6B7280; font-size: 14px; font-weight: 500;">
                Professional AI-powered dashboard for career intelligence
            </p>
        </div>
        ''', unsafe_allow_html=True)
    
    with col4:
        if st.button(f"{'🌙' if not st.session_state.dark_mode else '☀️'}", key="dark_mode_toggle", help="Toggle Dark Mode"):
            st.session_state.dark_mode = not st.session_state.dark_mode
            st.rerun()


def render_footer():
    st.markdown(f'''
    <div class="footer">
        <div style="margin-bottom: 8px;">
            <span style="font-weight: 600;">Job Prediction Dashboard v2.0</span>
        </div>
        <p style="margin: 0; font-size: 11px;">
            © {datetime.now().year} • AI-Powered Career Intelligence Platform • Designed for Excellence
        </p>
    </div>
    ''', unsafe_allow_html=True)

# Download nltk data
nltk.download('stopwords')
nltk.download('punkt_tab')

# Load data
@st.cache_data
def load_data():
    df = pd.read_csv('jobs.csv')
    df = df.dropna(subset=['sector'])
    return df

df = load_data()

# Function for job recommendation
def recommend_jobs(df, title, location, skills, top_n=5):
    query = ' '.join([title, location, skills]).strip()
    if not query:
        return pd.DataFrame(columns=['job_title', 'organization', 'location', 'job_type', 'sector', 'match_score'])

    filtered = df.copy()
    if location and location.strip().lower() != 'any':
        filtered = filtered[filtered['location'].str.contains(location, case=False, na=False)]

    if filtered.empty:
        filtered = df.copy()

    tfidf = TfidfVectorizer(stop_words='english', max_features=7000)
    vectors = tfidf.fit_transform(filtered['job_description'].fillna(''))
    q_vector = tfidf.transform([query])
    similarities = cosine_similarity(q_vector, vectors).flatten()
    filtered = filtered.assign(similarity=similarities)
    top = filtered.sort_values(by='similarity', ascending=False).head(top_n)
    top = top.assign(match_score=(top['similarity'] * 100).round(2))
    return top[['job_title', 'organization', 'location', 'job_type', 'sector', 'match_score']]

# Function for resume matching
def match_resume(resume_text, job_desc):
    tfidf = TfidfVectorizer(stop_words='english')
    vectors = tfidf.fit_transform([resume_text, job_desc])
    similarity = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
    return similarity * 100

# Function for keyword extraction
def extract_keywords(text):
    rake = Rake()
    rake.extract_keywords_from_text(text)
    keywords = rake.get_ranked_phrases()[:10]
    return keywords

# Function for course recommendation
def recommend_courses(sector):
    courses = {
        'IT/Software Development': ['Python Programming', 'Data Science', 'Machine Learning'],
        'Medical/Health': ['Medical Terminology', 'Healthcare Management'],
        'Sales/Retail/Business Development': ['Sales Training', 'Business Development'],
        'Accounting/Finance/Insurance': ['Financial Accounting', 'Risk Management'],
        # Add more
    }
    return courses.get(sector, ['General Skills Development'])


def suggest_courses(skills):
    skill_map = {
        'python': ['Advanced Python', 'Data Science with Python', 'Python for AI'],
        'machine learning': ['Machine Learning A-Z', 'Deep Learning Specialization', 'NLP with Transformers'],
        'sql': ['SQL for Data Analysis', 'Advanced SQL Querying', 'Database Optimization'],
        'cloud': ['Cloud Fundamentals', 'AWS/Azure/GCP Essentials', 'Cloud Architecture'],
    }
    skills_lower = skills.lower() if isinstance(skills, str) else ''
    recs = []
    for key, val in skill_map.items():
        if key in skills_lower:
            recs.extend(val)
    if not recs:
        recs = ['Career Growth Mindset', 'Resume Optimization', 'Interview Skills']
    return list(dict.fromkeys(recs))[:8]


def safe_text_for_pdf(text):
    text = str(text) if text is not None else ''
    return re.sub(r'[^\x00-\x7F]+', '?', text)


def create_pdf_report(summary):
    try:
        from fpdf import FPDF
    except ImportError:
        return None

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Arial', 'B', 14)
    pdf.cell(0, 10, 'Job Prediction Dashboard Report', ln=True, align='C')
    pdf.ln(4)
    pdf.set_font('Arial', '', 11)

    pdf.cell(0, 8, 'Recommendations', ln=True)
    if not summary['job_recommendation'].empty:
        for _, row in summary['job_recommendation'].iterrows():
            line = f"{row['job_title']} | {row['organization']} | {row['location']} | Match: {row['match_score']}%"
            pdf.multi_cell(0, 6, safe_text_for_pdf(line))
    else:
        pdf.cell(0, 6, 'No recommendations found', ln=True)

    pdf.ln(4)
    pdf.cell(0, 8, 'Resume Match Score', ln=True)
    resume_score = summary.get('resume_match_score')
    pdf.cell(0, 6, safe_text_for_pdf(f"{resume_score:.2f}%" if resume_score is not None else 'N/A'), ln=True)

    pdf.ln(4)
    pdf.cell(0, 8, 'Keywords', ln=True)
    keywords = summary.get('extracted_keywords', [])
    pdf.multi_cell(0, 6, safe_text_for_pdf(', '.join(keywords) if keywords else 'N/A'))

    pdf.ln(4)
    pdf.cell(0, 8, 'Prediction', ln=True)
    prediction = summary.get('job_prediction', {})
    if prediction:
        outcome_text = 'YES' if prediction.get('outcome') else 'NO'
        pdf.cell(0, 6, safe_text_for_pdf(f"Outcome: {outcome_text} | Confidence: {prediction.get('confidence', 0.0):.2f}"), ln=True)
        if not prediction.get('outcome') and prediction.get('recommended_courses'):
            pdf.multi_cell(0, 6, safe_text_for_pdf('Recommended courses: ' + ', '.join(prediction['recommended_courses'])))
    else:
        pdf.cell(0, 6, 'No prediction run yet', ln=True)

    return pdf.output(dest='S').encode('latin-1', errors='replace')


def predict_job_outcome(job_title, skills, experience):
    skills_set = {s.strip().lower() for s in re.split('[,;\\n]', skills) if s.strip()}
    title_words = set(w.lower() for w in re.findall(r"\\b\\w+\\b", job_title))
    skill_match = len(skills_set.intersection(title_words))
    exp_score = min(max(experience / 10.0, 0), 1)
    skill_score = min(len(skills_set) / 8.0, 1)
    score = 0.4 * exp_score + 0.5 * skill_score + 0.1 * min(skill_match / 3.0, 1)
    return score >= 0.50, score

def convert_df_to_csv(df):
    return df.to_csv(index=False).encode('utf-8')

def parse_uploaded_resume(uploaded_file, fallback_text):
    text = fallback_text.strip() if fallback_text else ''
    if uploaded_file and uploaded_file.type == 'application/pdf':
        try:
            import PyPDF2
            pdf_reader = PyPDF2.PdfReader(uploaded_file)
            text = '\n'.join([p.extract_text() or '' for p in pdf_reader.pages])
        except Exception:
            pass
    elif uploaded_file and uploaded_file.type == 'text/plain':
        try:
            text = uploaded_file.getvalue().decode('utf-8', errors='ignore')
        except Exception:
            text = ''
    return text

# Streamlit app
local_css()
render_header()

def init_session_state():
    if 'job_recommendations' not in st.session_state:
        st.session_state.job_recommendations = pd.DataFrame(columns=['job_title', 'organization', 'location', 'job_type', 'sector', 'match_score'])
    if 'resume_match_score' not in st.session_state:
        st.session_state.resume_match_score = None
    if 'extracted_keywords' not in st.session_state:
        st.session_state.extracted_keywords = []
    if 'job_prediction_result' not in st.session_state:
        st.session_state.job_prediction_result = {}


init_session_state()

tab_recommend, tab_resume, tab_keywords, tab_predict, tab_summary = st.tabs([
    '💼 Job Recommendation', '📄 Resume Matching', '🔑 Keywords', '🎯 Prediction', '📊 Summary'
])

with tab_recommend:
    st.markdown('''
    <div class="card">
        <h3>💼 Job Recommendation Engine</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">
            Find the perfect job match based on your title, location, and skills
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns([4, 4, 3])
    with c1:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">💼 Desired Job Title</label>', unsafe_allow_html=True)
        rec_title = st.text_input('Job title', 'Software Engineer', label_visibility='collapsed', placeholder='e.g., Data Scientist, Product Manager')
    with c2:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">📍 Preferred Location</label>', unsafe_allow_html=True)
        rec_location = st.text_input('Location', 'Any', label_visibility='collapsed', placeholder='e.g., San Francisco, Remote')
    with c3:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">⚙️ Results Count</label>', unsafe_allow_html=True)
        rec_top_n = st.slider('Top N jobs', 3, 10, 5, label_visibility='collapsed')
    
    st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block; margin-top: 12px;">🛠️ Your Skills (comma-separated)</label>', unsafe_allow_html=True)
    rec_skills = st.text_area('Skills', 'Python, SQL, communication', label_visibility='collapsed', placeholder='e.g., Python, AWS, Machine Learning, Project Management', height=80)

    col1, col2 = st.columns([2, 8])
    with col1:
        if st.button('🔍 Find Jobs', use_container_width=True, key='rec_btn'):
            with st.spinner('⏳ Searching job listings...'):
                recommendations = recommend_jobs(df, rec_title, rec_location, rec_skills, top_n=rec_top_n)
                st.session_state.job_recommendations = recommendations
                if recommendations.empty:
                    st.warning('⚠️ No matches found. Try different keywords or location parameters.')
                else:
                    st.success(f'✅ Found {len(recommendations)} matching jobs!')
                    st.markdown('<div style="margin-top: 24px;"></div>', unsafe_allow_html=True)
                    for idx, (_, row) in enumerate(recommendations.iterrows(), 1):
                        with st.container():
                            st.markdown(f'''
                            <div class="job-card">
                                <div class="job-title">#{idx} {row['job_title']}</div>
                                <div class="job-company">🏢 {row['organization']}</div>
                                <div class="job-meta">
                                    <span>📍 {row['location']}</span>
                                    <span>•</span>
                                    <span>📋 {row['job_type']}</span>
                                    <span>•</span>
                                    <span>🏭 {row['sector']}</span>
                                </div>
                                <div class="job-match">✓ Match Score: {row['match_score']:.1f}%</div>
                            </div>
                            ''', unsafe_allow_html=True)

with tab_resume:
    st.markdown('''
    <div class="card">
        <h3>📄 Resume Matching</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">
            Compare your resume with job descriptions to get an alignment score
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">📄 Resume Upload</label>', unsafe_allow_html=True)
        st.markdown('''
        <div class="drag-drop-area">
            <div class="drag-drop-icon">📁</div>
            <div style="font-weight: 600; color: #4F46E5; margin-bottom: 4px;">Drag & drop your resume</div>
            <div style="font-size: 12px; color: #6B7280;">or click to browse</div>
            <div style="font-size: 11px; color: #9CA3AF; margin-top: 8px;">Supported: PDF, TXT</div>
        </div>
        ''', unsafe_allow_html=True)
        uploaded = st.file_uploader('Upload resume', type=['pdf', 'txt'], label_visibility='collapsed')
        st.markdown('<div style="margin-top: 12px;"><label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">Or paste resume text</label></div>', unsafe_allow_html=True)
        resume_text = st.text_area('Resume text', label_visibility='collapsed', placeholder='Paste your resume content here...', height=120)
        parsed_resume = parse_uploaded_resume(uploaded, resume_text)
        if uploaded:
            st.markdown(f'<div class="uploadedFile">✅ {uploaded.name} uploaded successfully</div>', unsafe_allow_html=True)
    
    with c2:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">💼 Job Description</label>', unsafe_allow_html=True)
        job_desc_data = st.text_area('Job description', label_visibility='collapsed', placeholder='Paste the job description here...', height=260)

    if st.button('🔄 Calculate Match Score', use_container_width=True, key='match_btn'):
        with st.spinner('⏳ Analyzing resume compatibility...'):
            if not parsed_resume.strip() or not job_desc_data.strip():
                st.error('❌ Both resume and job description are required for matching.')
            else:
                score = match_resume(parsed_resume, job_desc_data)
                st.session_state.resume_match_score = score
                
                # Determine color and category
                if score >= 75:
                    category = 'success'
                    message = '✅ Excellent Match! Your profile aligns perfectly with this role.'
                    icon = '🎉'
                elif score >= 60:
                    category = 'warning'
                    message = '⚠️ Moderate Match - Your resume covers most key areas. Consider highlighting relevant skills.'
                    icon = '📌'
                else:
                    category = 'danger'
                    message = '❌ Low Match - Consider refining your resume with additional relevant keywords and skills.'
                    icon = '💡'
                
                st.markdown(f'''
                <div class="metric-box {category}">
                    <div class="metric-value">{score:.1f}%</div>
                    <div class="metric-label">Resume Match Score</div>
                    <div style="margin-top: 12px; font-size: 13px;">{icon} {message}</div>
                </div>
                ''', unsafe_allow_html=True)

with tab_keywords:
    st.markdown('''
    <div class="card">
        <h3>🔑 Keyword Extraction</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">
            Extract important keywords and phrases from job descriptions using AI
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">📝 Job Description or Role Text</label>', unsafe_allow_html=True)
    keyboard_desc = st.text_area('Text to analyze', label_visibility='collapsed', placeholder='Paste job description, role details, or any text to extract keywords...', height=200)
    
    if st.button('⚡ Extract Keywords', use_container_width=True, key='keyword_btn'):
        with st.spinner('⏳ Extracting key phrases...'):
            kws = extract_keywords(keyboard_desc)
            st.session_state.extracted_keywords = kws
            if not kws:
                st.info('ℹ️ No significant keywords found. Try with more detailed text.')
            else:
                st.markdown('''
                <div class="card">
                    <div style="font-weight: 600; margin-bottom: 12px; color: #4F46E5;">Extracted Keywords (Top 10)</div>
                    <div>
                ''', unsafe_allow_html=True)
                badges = ''.join([f"<span class='keyword-chip'>{k}</span>" for k in kws])
                st.markdown(badges, unsafe_allow_html=True)
                st.markdown('</div></div>', unsafe_allow_html=True)

with tab_predict:
    st.markdown('''
    <div class="card">
        <h3>🎯 Job Prediction Engine</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">
            Predict your likelihood of success for a specific position
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    p1, p2, p3 = st.columns([3, 3, 3])
    with p1:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">💼 Target Job Title</label>', unsafe_allow_html=True)
        predict_title = st.text_input('Job title', 'Data Analyst', label_visibility='collapsed', placeholder='e.g., Senior Developer')
    with p2:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">📅 Years of Experience</label>', unsafe_allow_html=True)
        predict_exp = st.number_input('Experience', min_value=0, max_value=50, value=2, label_visibility='collapsed')
    with p3:
        st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block;">📋 Job Type</label>', unsafe_allow_html=True)
        predict_job_type = st.selectbox('Job type', ['Full-time', 'Part-time', 'Contract', 'Remote', 'Internship'], label_visibility='collapsed')
    
    st.markdown('<label style="font-weight: 600; font-size: 13px; margin-bottom: 4px; display: block; margin-top: 12px;">🛠️ Relevant Skills (comma-separated)</label>', unsafe_allow_html=True)
    predict_skills = st.text_area('Skills', 'Python, Excel, SQL', label_visibility='collapsed', placeholder='e.g., Python, AWS, Machine Learning...', height=100)

    if st.button('🚀 Predict Success Likelihood', use_container_width=True, key='predict_btn'):
        with st.spinner('⏳ Analyzing your profile...'):
            success, conf = predict_job_outcome(predict_title, predict_skills, predict_exp)
            rec_courses = []
            if not success:
                rec_courses = suggest_courses(predict_skills)

            st.session_state.job_prediction_result = {
                'job_title': predict_title,
                'experience': predict_exp,
                'skills': predict_skills,
                'job_type': predict_job_type,
                'outcome': success,
                'confidence': conf,
                'recommended_courses': rec_courses
            }

            # Display prediction result
            c1, c2 = st.columns([1, 2])
            with c1:
                badge_class = 'yes' if success else 'no'
                badge_text = '✅ YES' if success else '❌ NO'
                st.markdown(f'<div class="prediction-badge {badge_class}">{badge_text}</div>', unsafe_allow_html=True)
            
            with c2:
                st.markdown(f'''
                <div style="padding: 16px; background: rgba(79, 70, 229, 0.05); border-radius: 10px; border-left: 4px solid #4F46E5;">
                    <div style="font-size: 13px; color: #6B7280; margin-bottom: 4px;">Confidence Score</div>
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: {conf*100}%"></div>
                    </div>
                    <div style="margin-top: 8px; font-weight: 600; color: #4F46E5;">{conf:.1%} Match</div>
                </div>
                ''', unsafe_allow_html=True)
            
            if not success and rec_courses:
                st.markdown('''
                <div class="card" style="background: rgba(245, 158, 11, 0.05); border-color: #F59E0B;">
                    <div style="font-weight: 600; color: #F59E0B; margin-bottom: 12px;">💡 Recommended Skill Development</div>
                ''', unsafe_allow_html=True)
                for idx, course in enumerate(rec_courses, 1):
                    st.markdown(f'<div style="padding: 8px 0; border-bottom: 1px solid rgba(245, 158, 11, 0.2); font-size: 13px;"><span style="color: #F59E0B; font-weight: 600;">{idx}.</span> {course}</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown('''
                <div class="card" style="background: rgba(16, 185, 129, 0.05); border-color: #10B981;">
                    <div style="font-weight: 600; color: #10B981; margin-bottom: 8px;">🎉 Great Fit!</div>
                    <p style="margin: 0; font-size: 13px; color: #34D399;">Your profile demonstrates strong alignment with this position. Continue building on your skills and experience!</p>
                </div>
                ''', unsafe_allow_html=True)

with tab_summary:
    st.markdown('''
    <div class="card">
        <h3>📊 Summary & Report</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">
            Review all analysis results and download your comprehensive report
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    summary = {
        'job_recommendation': st.session_state.job_recommendations,
        'resume_match_score': st.session_state.resume_match_score,
        'extracted_keywords': st.session_state.extracted_keywords,
        'job_prediction': st.session_state.job_prediction_result
    }

    # Job Recommendations
    st.markdown('''
    <div class="card">
        <h3>💼 Job Recommendations</h3>
    </div>
    ''', unsafe_allow_html=True)
    if not summary['job_recommendation'].empty:
        for idx, (_, row) in enumerate(summary['job_recommendation'].iterrows(), 1):
            st.markdown(f'''
            <div class="job-card">
                <div class="job-title">#{idx} {row['job_title']}</div>
                <div class="job-company">🏢 {row['organization']}</div>
                <div class="job-meta">
                    <span>📍 {row['location']}</span>
                    <span>•</span>
                    <span>📋 {row['job_type']}</span>
                    <span>•</span>
                    <span>🏭 {row['sector']}</span>
                </div>
                <div class="job-match">✓ Match: {row['match_score']:.1f}%</div>
            </div>
            ''', unsafe_allow_html=True)
    else:
        st.info('ℹ️ No job recommendations yet. Run the Job Recommendation engine to get started.')

    # Resume Match Score
    st.markdown('''
    <div class="card">
        <h3>📄 Resume Match Score</h3>
    </div>
    ''', unsafe_allow_html=True)
    if summary['resume_match_score'] is not None:
        score = summary['resume_match_score']
        if score >= 75:
            category = 'success'
        elif score >= 60:
            category = 'warning'
        else:
            category = 'danger'
        st.markdown(f'''
        <div class="metric-box {category}">
            <div class="metric-value">{score:.1f}%</div>
            <div class="metric-label">Overall Alignment</div>
        </div>
        ''', unsafe_allow_html=True)
    else:
        st.info('ℹ️ No resume match data yet.')

    # Keywords
    st.markdown('''
    <div class="card">
        <h3>🔑 Extracted Keywords</h3>
    </div>
    ''', unsafe_allow_html=True)
    if summary['extracted_keywords']:
        badges = ''.join([f"<span class='keyword-chip'>{k}</span>" for k in summary['extracted_keywords']])
        st.markdown(badges, unsafe_allow_html=True)
    else:
        st.info('ℹ️ No keywords extracted yet.')

    # Job Prediction
    st.markdown('''
    <div class="card">
        <h3>🎯 Job Prediction Result</h3>
    </div>
    ''', unsafe_allow_html=True)
    jp = summary['job_prediction']
    if jp:
        outcome_badge = '✅ YES' if jp['outcome'] else '❌ NO'
        outcome_class = 'yes' if jp['outcome'] else 'no'
        st.markdown(f'''
        <div style="display: flex; gap: 16px; align-items: start;">
            <div class="prediction-badge {outcome_class}" style="min-width: 80px; text-align: center;">{outcome_badge}</div>
            <div style="flex: 1;">
                <div style="margin-bottom: 12px;">
                    <div style="font-size: 12px; color: #6B7280; margin-bottom: 4px;">Success Confidence</div>
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: {jp['confidence']*100}%"></div>
                    </div>
                    <div style="margin-top: 4px; font-size: 12px; font-weight: 600; color: #4F46E5;">{jp['confidence']:.1%}</div>
                </div>
                <div style="font-size: 12px; margin-top: 12px;">
                    <div><span style="font-weight: 600;">Position:</span> {jp['job_title']}</div>
                    <div><span style="font-weight: 600;">Experience:</span> {jp['experience']} years</div>
                    <div><span style="font-weight: 600;">Job Type:</span> {jp['job_type']}</div>
                </div>
            </div>
        </div>
        ''', unsafe_allow_html=True)
        
        if jp.get('recommended_courses'):
            st.markdown('''
            <div class="card" style="margin-top: 16px; background: rgba(245, 158, 11, 0.05); border-color: #F59E0B;">
                <div style="font-weight: 600; color: #F59E0B; margin-bottom: 12px;">💡 Growth Path</div>
            </div>
            ''', unsafe_allow_html=True)
            for idx, course in enumerate(jp['recommended_courses'], 1):
                st.markdown(f'<div style="padding: 8px 0; border-bottom: 1px solid rgba(245, 158, 11, 0.2); font-size: 13px;"><span style="color: #F59E0B; font-weight: 600;">{idx}.</span> {course}</div>', unsafe_allow_html=True)
    else:
        st.info('ℹ️ No prediction executed yet.')

    # Download Section
    st.markdown('''
    <div class="card" style="margin-top: 24px;">
        <h3>📥 Export Your Report</h3>
        <p style="margin: 0; color: rgba(31, 41, 55, 0.7); font-size: 13px;">Download your analysis in various formats</p>
    </div>
    ''', unsafe_allow_html=True)

    report_csv = convert_df_to_csv(pd.DataFrame({
        'Analysis Module': ['Job Recommendation', 'Resume Match', 'Keywords', 'Job Prediction'],
        'Status': [
            f"✅ {len(summary['job_recommendation'])} jobs found" if not summary['job_recommendation'].empty else '⏳ Pending',
            f"✅ {summary['resume_match_score']:.1f}%" if summary['resume_match_score'] is not None else '⏳ Pending',
            f"✅ {len(summary['extracted_keywords'])} keywords" if summary['extracted_keywords'] else '⏳ Pending',
            f"✅ {('YES' if jp['outcome'] else 'NO')}" if jp else '⏳ Pending'
        ]
    }))

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            '📊 Download CSV Report',
            report_csv,
            'job_prediction_report.csv',
            'text/csv',
            use_container_width=True
        )
    
    with c2:
        if PDF_AVAILABLE:
            pdf_bytes = create_pdf_report(summary)
            if pdf_bytes:
                st.download_button(
                    '📄 Download PDF Report',
                    pdf_bytes,
                    'job_prediction_report.pdf',
                    'application/pdf',
                    use_container_width=True
                )
        else:
            st.info('📌 Install fpdf for PDF export: `pip install fpdf`')

render_footer()