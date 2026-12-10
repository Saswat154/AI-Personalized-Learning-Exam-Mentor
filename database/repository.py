"""
Repository layer for database operations with strict user ownership checks.
"""
import json
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session
from database.models import (
    AnswerEvaluation,
    ChatMessage,
    Conversation,
    Document,
    GeneratedNote,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    QuizResponse,
    StudyPlan,
    StudySession,
    StudyTask,
    User,
    UserProfile,
)


# ── Users & Profiles ──────────────────────────────────────────────────────────

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.strip().lower()).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(
    db: Session,
    student_uid: str,
    full_name: str,
    email: str,
    password_hash: str,
    education_level: str,
    learning_interests: str,
) -> User:
    user = User(
        student_uid=student_uid,
        full_name=full_name.strip(),
        email=email.strip().lower(),
        password_hash=password_hash,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        education_level=education_level,
        learning_interests=learning_interests.strip(),
    )
    db.add(profile)
    db.flush()
    return user


def update_user_profile(
    db: Session,
    user_id: int,
    full_name: str,
    education_level: str,
    learning_interests: str,
    bio: str = "",
) -> User | None:
    user = get_user_by_id(db, user_id)
    if not user:
        return None
    user.full_name = full_name.strip()
    if user.profile:
        user.profile.education_level = education_level
        user.profile.learning_interests = learning_interests.strip()
        user.profile.bio = bio.strip()
    db.flush()
    return user


def update_last_login(db: Session, user_id: int) -> None:
    user = get_user_by_id(db, user_id)
    if user:
        user.last_login_at = datetime.now(timezone.utc)
        db.flush()


# ── Documents ─────────────────────────────────────────────────────────────────

def get_document_by_hash(db: Session, user_id: int, file_hash: str) -> Document | None:
    return (
        db.query(Document)
        .filter(Document.user_id == user_id, Document.file_hash == file_hash)
        .first()
    )


def create_document(
    db: Session,
    user_id: int,
    filename: str,
    file_path: str,
    file_hash: str,
    file_size_bytes: int,
    page_count: int = 0,
    chunk_count: int = 0,
    is_indexed: bool = False,
) -> Document:
    doc = Document(
        user_id=user_id,
        filename=filename,
        file_path=file_path,
        file_hash=file_hash,
        file_size_bytes=file_size_bytes,
        page_count=page_count,
        chunk_count=chunk_count,
        is_indexed=is_indexed,
    )
    db.add(doc)
    db.flush()
    return doc


def list_user_documents(db: Session, user_id: int) -> list[Document]:
    return (
        db.query(Document)
        .filter(Document.user_id == user_id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )


def get_user_document(db: Session, user_id: int, document_id: int) -> Document | None:
    return (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == user_id)
        .first()
    )


def update_document_indexing(
    db: Session, user_id: int, document_id: int, page_count: int, chunk_count: int, is_indexed: bool
) -> Document | None:
    doc = get_user_document(db, user_id, document_id)
    if not doc:
        return None
    doc.page_count = page_count
    doc.chunk_count = chunk_count
    doc.is_indexed = is_indexed
    db.flush()
    return doc


def delete_user_document(db: Session, user_id: int, document_id: int) -> bool:
    doc = get_user_document(db, user_id, document_id)
    if not doc:
        return False
    db.delete(doc)
    db.flush()
    return True


# ── Conversations & Chat Messages ─────────────────────────────────────────────

def create_conversation(
    db: Session, user_id: int, title: str, mode: str, document_id: int | None = None
) -> Conversation:
    conv = Conversation(
        user_id=user_id,
        title=title[:255],
        mode=mode,
        document_id=document_id,
    )
    db.add(conv)
    db.flush()
    return conv


def list_user_conversations(db: Session, user_id: int) -> list[Conversation]:
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


def get_user_conversation(db: Session, user_id: int, conversation_id: int) -> Conversation | None:
    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )


def delete_user_conversation(db: Session, user_id: int, conversation_id: int) -> bool:
    conv = get_user_conversation(db, user_id, conversation_id)
    if not conv:
        return False
    db.delete(conv)
    db.flush()
    return True


def add_chat_message(
    db: Session,
    user_id: int,
    conversation_id: int,
    role: str,
    content: str,
    sources: list[dict[str, Any]] | None = None,
) -> ChatMessage | None:
    conv = get_user_conversation(db, user_id, conversation_id)
    if not conv:
        return None
    msg = ChatMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sources_json=json.dumps(sources) if sources else None,
    )
    conv.updated_at = datetime.now(timezone.utc)
    db.add(msg)
    db.flush()
    return msg


def get_conversation_messages(db: Session, user_id: int, conversation_id: int) -> list[ChatMessage]:
    conv = get_user_conversation(db, user_id, conversation_id)
    if not conv:
        return []
    return list(conv.messages)


# ── Quizzes & Attempts ────────────────────────────────────────────────────────

def create_quiz_with_questions(
    db: Session,
    user_id: int,
    subject: str,
    topic: str,
    difficulty: str,
    question_type: str,
    questions_data: list[dict[str, Any]],
    source_document_id: int | None = None,
) -> Quiz:
    quiz = Quiz(
        user_id=user_id,
        subject=subject,
        topic=topic,
        difficulty=difficulty,
        question_type=question_type,
        total_questions=len(questions_data),
        source_document_id=source_document_id,
    )
    db.add(quiz)
    db.flush()

    for q in questions_data:
        qq = QuizQuestion(
            quiz_id=quiz.id,
            question_text=q["question"],
            question_type=question_type,
            options_json=json.dumps(q.get("options", [])) if q.get("options") else None,
            correct_answer=str(q["correct_answer"]),
            explanation=q.get("explanation", ""),
        )
        db.add(qq)
    db.flush()
    return quiz


def save_quiz_attempt(
    db: Session,
    user_id: int,
    quiz_id: int,
    subject: str,
    topic: str,
    difficulty: str,
    total_questions: int,
    correct_answers: int,
    incorrect_answers: int,
    score: float,
    accuracy: float,
    time_taken_seconds: int,
    responses_data: list[dict[str, Any]],
) -> QuizAttempt:
    attempt = QuizAttempt(
        user_id=user_id,
        quiz_id=quiz_id,
        subject=subject,
        topic=topic,
        difficulty=difficulty,
        total_questions=total_questions,
        correct_answers=correct_answers,
        incorrect_answers=incorrect_answers,
        score=score,
        accuracy=accuracy,
        time_taken_seconds=time_taken_seconds,
    )
    db.add(attempt)
    db.flush()

    for r in responses_data:
        resp = QuizResponse(
            attempt_id=attempt.id,
            question_id=r["question_id"],
            user_answer=str(r.get("user_answer", "")),
            is_correct=bool(r.get("is_correct", False)),
        )
        db.add(resp)
    db.flush()
    return attempt


def list_user_quiz_attempts(db: Session, user_id: int) -> list[QuizAttempt]:
    return (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user_id)
        .order_by(QuizAttempt.attempted_at.desc())
        .all()
    )


# ── Answer Evaluations ────────────────────────────────────────────────────────

def save_answer_evaluation(
    db: Session,
    user_id: int,
    subject: str,
    topic: str,
    question: str,
    student_answer: str,
    score_out_of_10: float,
    feedback_dict: dict[str, Any],
    model_answer: str,
) -> AnswerEvaluation:
    ev = AnswerEvaluation(
        user_id=user_id,
        subject=subject,
        topic=topic,
        question=question,
        student_answer=student_answer,
        score_out_of_10=score_out_of_10,
        feedback_json=json.dumps(feedback_dict),
        model_answer=model_answer,
    )
    db.add(ev)
    db.flush()
    return ev


def list_user_evaluations(db: Session, user_id: int) -> list[AnswerEvaluation]:
    return (
        db.query(AnswerEvaluation)
        .filter(AnswerEvaluation.user_id == user_id)
        .order_by(AnswerEvaluation.evaluated_at.desc())
        .all()
    )


# ── Study Plans & Tasks ───────────────────────────────────────────────────────

def create_study_plan_with_tasks(
    db: Session,
    user_id: int,
    title: str,
    subjects: str,
    daily_hours: float,
    exam_date: str | None,
    goals: str,
    tasks_data: list[dict[str, Any]],
) -> StudyPlan:
    plan = StudyPlan(
        user_id=user_id,
        title=title,
        subjects=subjects,
        daily_hours=daily_hours,
        exam_date=exam_date,
        goals=goals,
    )
    db.add(plan)
    db.flush()

    for t in tasks_data:
        task = StudyTask(
            plan_id=plan.id,
            user_id=user_id,
            day_label=t.get("day", "Day 1"),
            topic=t.get("topic", "General"),
            task_description=t.get("task", ""),
            duration_minutes=int(t.get("duration_minutes", 30)),
            is_completed=False,
        )
        db.add(task)
    db.flush()
    return plan


def list_user_study_plans(db: Session, user_id: int) -> list[StudyPlan]:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user_id)
        .order_by(StudyPlan.created_at.desc())
        .all()
    )


def toggle_study_task(db: Session, user_id: int, task_id: int, is_completed: bool) -> StudyTask | None:
    task = (
        db.query(StudyTask)
        .filter(StudyTask.id == task_id, StudyTask.user_id == user_id)
        .first()
    )
    if not task:
        return None
    task.is_completed = is_completed
    db.flush()
    return task


def update_study_task(
    db: Session, user_id: int, task_id: int, task_description: str, duration_minutes: int
) -> StudyTask | None:
    task = (
        db.query(StudyTask)
        .filter(StudyTask.id == task_id, StudyTask.user_id == user_id)
        .first()
    )
    if not task:
        return None
    task.task_description = task_description
    task.duration_minutes = duration_minutes
    db.flush()
    return task


def delete_study_task(db: Session, user_id: int, task_id: int) -> bool:
    task = (
        db.query(StudyTask)
        .filter(StudyTask.id == task_id, StudyTask.user_id == user_id)
        .first()
    )
    if not task:
        return False
    db.delete(task)
    db.flush()
    return True


def add_study_task(
    db: Session, user_id: int, plan_id: int, day_label: str, topic: str, task_description: str, duration_minutes: int
) -> StudyTask | None:
    plan = db.query(StudyPlan).filter(StudyPlan.id == plan_id, StudyPlan.user_id == user_id).first()
    if not plan:
        return None
    task = StudyTask(
        plan_id=plan_id,
        user_id=user_id,
        day_label=day_label,
        topic=topic,
        task_description=task_description,
        duration_minutes=duration_minutes,
        is_completed=False,
    )
    db.add(task)
    db.flush()
    return task


# ── Study Sessions & Notes ────────────────────────────────────────────────────

def log_study_session(
    db: Session,
    user_id: int,
    activity_type: str,
    subject: str | None = None,
    topic: str | None = None,
    duration_minutes: int = 10,
) -> StudySession:
    session = StudySession(
        user_id=user_id,
        activity_type=activity_type,
        subject=subject,
        topic=topic,
        duration_minutes=duration_minutes,
    )
    db.add(session)
    db.flush()
    return session


def list_user_study_sessions(db: Session, user_id: int) -> list[StudySession]:
    return (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id)
        .order_by(StudySession.created_at.desc())
        .all()
    )


def save_generated_note(
    db: Session,
    user_id: int,
    title: str,
    note_type: str,
    style: str,
    content: str,
    sources_text: str | None = None,
) -> GeneratedNote:
    note = GeneratedNote(
        user_id=user_id,
        title=title,
        note_type=note_type,
        style=style,
        content=content,
        sources_text=sources_text,
    )
    db.add(note)
    db.flush()
    return note


def list_user_notes(db: Session, user_id: int) -> list[GeneratedNote]:
    return (
        db.query(GeneratedNote)
        .filter(GeneratedNote.user_id == user_id)
        .order_by(GeneratedNote.created_at.desc())
        .all()
    )
