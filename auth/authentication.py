"""
Student authentication and profile management service.
"""
from dataclasses import dataclass
from database.db import get_db_session
from database import repository as repo
from auth.security import (
    generate_student_uid,
    hash_password,
    validate_email,
    validate_full_name,
    validate_password,
    verify_password,
)


@dataclass
class AuthResult:
    success: bool
    message: str
    user_id: int | None = None
    student_uid: str | None = None
    full_name: str | None = None
    email: str | None = None


def register_student(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    education_level: str,
    learning_interests: str,
    database_url: str | None = None,
) -> AuthResult:
    """Validate inputs, hash password, and create a new student account."""
    ok, err = validate_full_name(full_name)
    if not ok:
        return AuthResult(False, err)

    ok, err = validate_email(email)
    if not ok:
        return AuthResult(False, err)

    ok, err = validate_password(password)
    if not ok:
        return AuthResult(False, err)

    if password != confirm_password:
        return AuthResult(False, "Passwords do not match.")

    with get_db_session(database_url) as db:
        existing = repo.get_user_by_email(db, email)
        if existing:
            return AuthResult(False, "An account with this email already exists.")

        pw_hash = hash_password(password)
        uid = generate_student_uid()
        user = repo.create_user(
            db=db,
            student_uid=uid,
            full_name=full_name,
            email=email,
            password_hash=pw_hash,
            education_level=education_level,
            learning_interests=learning_interests,
        )
        return AuthResult(
            success=True,
            message="Registration successful! Welcome to AI Learning Mentor.",
            user_id=user.id,
            student_uid=user.student_uid,
            full_name=user.full_name,
            email=user.email,
        )


def login_student(
    email: str,
    password: str,
    database_url: str | None = None,
) -> AuthResult:
    """Authenticate a student by email and password."""
    if not email or not password:
        return AuthResult(False, "Email and password are required.")

    with get_db_session(database_url) as db:
        user = repo.get_user_by_email(db, email)
        if not user or not verify_password(password, user.password_hash):
            return AuthResult(False, "Invalid email or password.")

        repo.update_last_login(db, user.id)
        return AuthResult(
            success=True,
            message="Login successful.",
            user_id=user.id,
            student_uid=user.student_uid,
            full_name=user.full_name,
            email=user.email,
        )
