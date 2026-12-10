"""
Tests for student registration, login, password hashing, and database isolation.
"""
import pytest
from auth.security import hash_password, verify_password
from auth.authentication import register_student, login_student
from database.db import init_db, get_db_session
from database import repository as repo


@pytest.fixture
def test_db(tmp_path):
    db_url = f"sqlite:///{(tmp_path / 'test_auth.db').as_posix()}"
    init_db(db_url)
    return db_url


def test_password_hashing():
    pw = "SecurePass123"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPass1", hashed) is False


def test_register_and_login(test_db):
    res = register_student(
        full_name="Alice Student",
        email="alice@example.com",
        password="Password123",
        confirm_password="Password123",
        education_level="Undergraduate",
        learning_interests="Python, ML",
        database_url=test_db,
    )
    assert res.success is True
    assert res.student_uid.startswith("STU-")

    # Duplicate email should fail
    dup = register_student(
        full_name="Alice Two",
        email="alice@example.com",
        password="Password123",
        confirm_password="Password123",
        education_level="Undergraduate",
        learning_interests="Python",
        database_url=test_db,
    )
    assert dup.success is False

    # Valid login
    login_ok = login_student("alice@example.com", "Password123", database_url=test_db)
    assert login_ok.success is True
    assert login_ok.user_id == res.user_id

    # Invalid password
    login_bad = login_student("alice@example.com", "WrongPass99", database_url=test_db)
    assert login_bad.success is False


def test_user_data_isolation(test_db):
    u1 = register_student("User One", "u1@example.com", "Pass1234", "Pass1234", "Undergraduate", "AI", test_db)
    u2 = register_student("User Two", "u2@example.com", "Pass1234", "Pass1234", "Undergraduate", "AI", test_db)

    with get_db_session(test_db) as db:
        conv = repo.create_conversation(db, u1.user_id, "Private Chat", "Beginner Mode")
        assert repo.get_user_conversation(db, u2.user_id, conv.id) is None
        assert repo.delete_user_conversation(db, u2.user_id, conv.id) is False
