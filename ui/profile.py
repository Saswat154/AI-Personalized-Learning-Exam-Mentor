"""
Student Profile Management UI.
"""
import streamlit as st
from config.constants import EDUCATION_LEVELS
from database.db import get_db_session
from database import repository as repo


def render_profile(user_id: int) -> None:
    st.markdown("## Student Profile")

    with get_db_session() as db:
        user = repo.get_user_by_id(db, user_id)
        if not user:
            st.error("User not found.")
            return
        full_name = user.full_name
        email = user.email
        uid = user.student_uid
        edu = user.profile.education_level if user.profile else EDUCATION_LEVELS[1]
        interests = user.profile.learning_interests if user.profile else ""
        bio = user.profile.bio if user.profile and user.profile.bio else ""

    st.caption(f"Student ID: `{uid}` | Email: `{email}`")

    with st.form("profile_form"):
        new_name = st.text_input("Full Name", value=full_name)
        edu_idx = EDUCATION_LEVELS.index(edu) if edu in EDUCATION_LEVELS else 0
        new_edu = st.selectbox("Education Level", EDUCATION_LEVELS, index=edu_idx)
        new_interests = st.text_input("Learning Interests", value=interests)
        new_bio = st.text_area("Bio / Study Goals", value=bio)
        save_btn = st.form_submit_button("Save Profile")

    if save_btn:
        with get_db_session() as db:
            repo.update_user_profile(db, user_id, new_name, new_edu, new_interests, new_bio)
        st.session_state["full_name"] = new_name.strip()
        st.success("Profile updated successfully!")
