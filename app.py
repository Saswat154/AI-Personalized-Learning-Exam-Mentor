"""
Main Streamlit entry point for AI Personalized Learning & Exam Mentor.
"""
import streamlit as st
from config.constants import EDUCATION_LEVELS
from config.settings import settings
from database.db import init_db
from auth.authentication import login_student, register_student
from ui.styles import LOGO_SVG, inject_custom_css
from ui.dashboard import render_dashboard
from ui.study_assistant import render_study_assistant
from ui.documents import render_documents
from ui.notes import render_notes
from ui.quiz import render_quiz
from ui.evaluation import render_evaluation
from ui.study_plan import render_study_plan
from ui.analytics import render_analytics
from ui.profile import render_profile

st.set_page_config(
    page_title=settings.APP_NAME,
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize database tables and inject custom dark SaaS CSS
init_db()
inject_custom_css()

# Ensure a demo student account exists for quick testing
register_student(
    full_name="Demo Student",
    email="demo@ailearning.com",
    password="DemoUser123",
    confirm_password="DemoUser123",
    education_level="Undergraduate",
    learning_interests="Python, Machine Learning, Data Science",
)


def render_auth_page() -> None:
    """Render Login and Registration tabs for unauthenticated users."""
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        st.markdown(LOGO_SVG, unsafe_allow_html=True)
        tab_login, tab_reg = st.tabs(["Login", "Create Student Account"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submit_login = st.form_submit_button("Sign In", use_container_width=True)

            if submit_login:
                res = login_student(email, password)
                if res.success:
                    st.session_state["user_id"] = res.user_id
                    st.session_state["student_uid"] = res.student_uid
                    st.session_state["full_name"] = res.full_name
                    st.session_state["email"] = res.email
                    st.rerun()
                else:
                    st.error(res.message)

            st.caption("Demo Account: `demo@ailearning.com` / `DemoUser123`")
            if st.button("One-Click Demo Login", use_container_width=True):
                res = login_student("demo@ailearning.com", "DemoUser123")
                if res.success:
                    st.session_state["user_id"] = res.user_id
                    st.session_state["student_uid"] = res.student_uid
                    st.session_state["full_name"] = res.full_name
                    st.session_state["email"] = res.email
                    st.rerun()

        with tab_reg:
            with st.form("register_form"):
                full_name = st.text_input("Full Name")
                reg_email = st.text_input("Email Address")
                reg_pw = st.text_input("Password (min 8 chars, letters + numbers)", type="password")
                reg_pw2 = st.text_input("Confirm Password", type="password")
                edu_level = st.selectbox("Education Level", EDUCATION_LEVELS)
                interests = st.text_input("Learning Interests", placeholder="e.g., Python, Machine Learning, Calculus")
                submit_reg = st.form_submit_button("Register", use_container_width=True)

            if submit_reg:
                res = register_student(full_name, reg_email, reg_pw, reg_pw2, edu_level, interests)
                if res.success:
                    st.session_state["user_id"] = res.user_id
                    st.session_state["student_uid"] = res.student_uid
                    st.session_state["full_name"] = res.full_name
                    st.session_state["email"] = res.email
                    st.success(res.message)
                    st.rerun()
                else:
                    st.error(res.message)


def main() -> None:
    user_id = st.session_state.get("user_id")
    if not user_id:
        render_auth_page()
        return

    with st.sidebar:
        st.markdown(LOGO_SVG, unsafe_allow_html=True)
        st.caption(f"Signed in as **{st.session_state.get('full_name', 'Student')}**")

        nav_pages = {
            "Dashboard": render_dashboard,
            "AI Study Assistant": render_study_assistant,
            "PDF Documents (RAG)": render_documents,
            "AI Notes Generator": render_notes,
            "AI Quiz & Exam": render_quiz,
            "Answer Evaluator": render_evaluation,
            "Study Planner & Weak Topics": render_study_plan,
            "Analytics & History": render_analytics,
            "Profile": render_profile,
        }
        choice = st.radio("Navigation", list(nav_pages.keys()), label_visibility="collapsed")

        st.markdown("---")
        if st.button("Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    nav_pages[choice](user_id)


if __name__ == "__main__":
    main()
