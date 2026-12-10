"""
Tests for quiz JSON validation and mocked Gemini quiz generation.
"""
import pytest
from unittest.mock import MagicMock
from ai_engine.quiz_generator import QuizGeneratorService, QuizValidationError, validate_quiz_payload


def test_validate_quiz_payload_mcq_success():
    payload = {
        "questions": [
            {
                "question": "What is 2 + 2?",
                "options": ["3", "4", "5", "6"],
                "correct_answer": "4",
                "explanation": "2 + 2 equals 4.",
            }
        ]
    }
    validated = validate_quiz_payload(payload, "Multiple-Choice Questions (MCQ)", 1)
    assert len(validated) == 1
    assert validated[0]["correct_answer"] == "4"


def test_validate_quiz_payload_rejects_malformed():
    bad_payload = {"questions": [{"question": "Incomplete?", "options": ["A", "B"]}]}
    with pytest.raises(QuizValidationError):
        validate_quiz_payload(bad_payload, "Multiple-Choice Questions (MCQ)", 1)


def test_quiz_generator_with_mock_gemini():
    mock_client = MagicMock()
    mock_client.generate_json.return_value = {
        "questions": [
            {
                "question": "Python is dynamically typed.",
                "options": ["True", "False"],
                "correct_answer": "True",
                "explanation": "Variables do not require explicit type declarations.",
            }
        ]
    }
    service = QuizGeneratorService(gemini_client=mock_client)
    questions = service.generate_quiz("CS", "Python", 1, "Easy", "True or False")
    assert len(questions) == 1
    assert questions[0]["correct_answer"] == "True"
