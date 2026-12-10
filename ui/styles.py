"""
Custom CSS, dark SaaS theme, and SVG Book+AI logo for AI Learning Mentor.
"""
import streamlit as st

LOGO_SVG = """
<div style="display:flex;align-items:center;gap:12px;padding:6px 0 14px 0;">
  <svg width="38" height="38" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="aiGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#7C3AED"/>
        <stop offset="100%" stop-color="#3B82F6"/>
      </linearGradient>
    </defs>
    <rect width="40" height="40" rx="10" fill="url(#aiGrad)"/>
    <path d="M10 13C10 11.8954 10.8954 11 12 11H19V29H12C10.8954 29 10 28.1046 10 27V13Z" fill="white" fill-opacity="0.92"/>
    <path d="M30 13C30 11.8954 29.1046 11 28 11H21V29H28C29.1046 29 30 28.1046 30 27V13Z" fill="white" fill-opacity="0.75"/>
    <circle cx="20" cy="17" r="2.2" fill="#7C3AED"/>
    <path d="M20 12.5V14.5M20 19.5V21.5M15.5 17H17.5M22.5 17H24.5" stroke="#7C3AED" stroke-width="1.5" stroke-linecap="round"/>
  </svg>
  <div>
    <div style="font-size:1.15rem;font-weight:700;color:#F8FAFC;line-height:1.2;">AI Learning Mentor</div>
    <div style="font-size:0.72rem;color:#94A3B8;letter-spacing:0.4px;">Personalized Exam & Study AI</div>
  </div>
</div>
"""


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        /* Global Dark Navy & Charcoal Theme */
        .stApp {
            background: linear-gradient(180deg, #0B1120 0%, #111827 100%);
            color: #F8FAFC;
        }
        /* Ensure form labels, tabs, and inputs are clearly visible */
        label, .stMarkdown, .stTextInput label, .stSelectbox label, .stTextArea label, .stNumberInput label {
            color: #E2E8F0 !important;
        }
        input, textarea, [data-baseweb="select"] > div {
            background-color: #1E293B !important;
            color: #F8FAFC !important;
            border-color: rgba(148, 163, 184, 0.3) !important;
        }
        [data-baseweb="tab"] {
            color: #CBD5E1 !important;
        }
        [data-baseweb="tab"][aria-selected="true"] {
            color: #A78BFA !important;
        }
        [data-testid="stSidebar"] {
            background-color: #0F172A;
            border-right: 1px solid #1E293B;
        }
        /* Metric & Content Cards */
        .mentor-card {
            background: rgba(30, 41, 59, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 14px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
            transition: transform 0.15s ease, border-color 0.15s ease;
        }
        .mentor-card:hover {
            border-color: rgba(124, 58, 237, 0.45);
        }
        .metric-label {
            font-size: 0.80rem;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
        }
        .metric-value {
            font-size: 1.75rem;
            font-weight: 700;
            background: linear-gradient(90deg, #A78BFA, #60A5FA);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        /* Buttons */
        .stButton > button {
            border-radius: 10px;
            font-weight: 600;
            border: 1px solid rgba(124, 58, 237, 0.4);
            background: linear-gradient(90deg, #6D28D9 0%, #2563EB 100%);
            color: #FFFFFF;
            transition: all 0.2s ease;
        }
        .stButton > button:hover {
            opacity: 0.92;
            transform: translateY(-1px);
            border-color: #A78BFA;
        }
        /* Hide default Streamlit branding */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="mentor-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
