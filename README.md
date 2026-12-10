# AI Personalized Learning & Exam Mentor

**AI Learning Mentor** is a full-featured, modular Python & Streamlit educational web application powered by the **Google Gemini API (`google-genai`)**, **LangChain**, **Sentence Transformers**, **ChromaDB**, **SQLite + SQLAlchemy**, **Scikit-learn**, and **Plotly**.

## Key Features
- **Secure Student Authentication**: Registration, login, logout, `bcrypt` password hashing, unique student IDs (`STU-...`), profile management, and strict user-level data isolation.
- **Personalized Student Dashboard**: Real-time KPIs (study sessions, documents, quizzes, accuracy, learning streak) and interactive Plotly charts computed from SQLite records.
- **AI Study Assistant**: ChatGPT-style interface with 5 explanation modes (*Beginner*, *Detailed*, *Exam Preparation*, *Interview Preparation*, *Practical Example*) and persistent conversation history.
- **PDF Document Intelligence (RAG)**: Upload PDFs, extract page-by-page text with `pypdf`, chunk with overlap, embed with `sentence-transformers/all-MiniLM-L6-v2`, store in persistent ChromaDB, and ask grounded questions with filename & page citations.
- **AI Notes Generator**: Generate structured notes from topics or uploaded PDFs and export to **TXT** or **PDF**.
- **AI Quiz Generator & Exam**: Timed quizzes (MCQ, True/False, Short-Answer) with JSON schema validation, adaptive difficulty recommendations, answer locking on submission, and explanations.
- **AI Descriptive Answer Evaluator**: Rubric-based evaluation (score out of 10, correct/missing points, incorrect concepts, model answer).
- **Adaptive Learning & Weak Topic Detection**: Scikit-learn `LinearRegression` trend analysis, configurable thresholds, and a 7-day **Personalized Study Planner** with task tracking.
- **Learning Analytics & History**: 5 Plotly visualizations and searchable quiz/evaluation history.

## Project Structure
```text
AI_Personalized_Learning_Mentor/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/          # Settings & constants
├── auth/            # Authentication & bcrypt security
├── database/        # SQLAlchemy models & user-isolated repository
├── ai_engine/       # google-genai client, prompts, assistant, notes, quiz, evaluator
├── rag/             # PDF processor, chunker, embeddings, ChromaDB, retrieval
├── learning/        # Performance analyzer, weak topic detector, adaptive quiz, planner
├── analytics/       # Real-time dashboard metrics
├── ui/              # Modular Streamlit pages & custom dark SaaS CSS
├── storage/         # Local uploads & ChromaDB persistence
└── tests/           # Pytest suite (mocked Gemini)
```

## Installation & Setup
1. **Create a virtual environment and install dependencies**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```
2. **Configure environment variables**:
   Copy `.env.example` to `.env` and set your `GEMINI_API_KEY` (from [Google AI Studio](https://aistudio.google.com/)) and `GEMINI_MODEL` (e.g., `gemini-2.5-flash`).
3. **Run the application**:
   ```bash
   streamlit run app.py
   ```

## Testing
Run the automated test suite (uses mocked Gemini responses):
```bash
pytest tests/ -v
```

## Deployment (Streamlit Community Cloud)
- Add `GEMINI_API_KEY` and `GEMINI_MODEL` to **Streamlit Secrets** (`.streamlit/secrets.toml`).
- **Persistence Note**: Local SQLite (`learning_mentor.db`) and `storage/chroma_db` are ephemeral on most cloud containers. For production multi-user deployments, configure an external SQL database via `DATABASE_URL` and a hosted vector database.
