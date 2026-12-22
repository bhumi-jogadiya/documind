# DocuMind

![CI](https://github.com/bhumi-jogadiya/documind/actions/workflows/ci.yml/badge.svg)

**AI-powered document Q&A workspace.** Upload a PDF or TXT file, ask questions in plain language, and get answers grounded in your document, with page references.

## Screenshots

| Login | Dashboard | Chat |
|---|---|---|
| ![Login](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) | ![Chat](docs/screenshots/chat.png) |

## Features

- Signup and login with bcrypt password hashing and JWT authentication
- Upload PDF and TXT files with validation (type, size and PDF signature)
- Page-by-page text extraction with pypdf
- Overlapping text chunking that keeps page numbers
- Keyword retrieval using MySQL FULLTEXT search
- Question answering with the Gemini API, grounded in the retrieved chunks
- Source references (page number and snippet) with every answer
- Persistent multi-turn chat sessions
- Document summaries
- Export chat notes as Markdown or plain text
- Per-user data isolation: users can only access their own documents and chats
- 33 automated tests, linting and CI on every push

## How it works

```mermaid
flowchart LR
    U[User / Browser] -->|upload PDF or TXT| A[FastAPI]
    A -->|validate and extract text| P[pypdf]
    A -->|save chunks| D[(MySQL)]
    U -->|ask a question| A
    A -->|FULLTEXT search| D
    D -->|top matching chunks| A
    A -->|question + chunks only| G[Gemini API]
    G -->|grounded answer| A
    A -->|answer + page sources| U
```

1. A document is validated, its text is extracted page by page, and the text is split into overlapping chunks stored in MySQL.
2. For each question, the best matching chunks are retrieved with FULLTEXT search.
3. Only those chunks (not the whole document) are sent to Gemini, with an instruction to answer only from the provided context.
4. The answer is returned with the page numbers it came from, and saved to the chat history.

If no chunk matches, the AI is not called at all, so the app cannot make up an answer.

## Tech stack

| Technology | Why |
|---|---|
| Python, FastAPI | Typed, fast API framework with automatic docs at `/docs` |
| MySQL, SQLAlchemy, Alembic | Relational data, ORM models and versioned migrations |
| bcrypt, PyJWT | Password hashing and token-based authentication |
| pypdf | Text extraction from PDF files |
| Gemini API (google-genai) | Answer and summary generation |
| HTML, CSS, JavaScript | Lightweight frontend with no build step |
| pytest, ruff | Automated tests and linting |
| Docker, GitHub Actions | Reproducible setup and CI |

## Database design

![ER Diagram](docs/er-diagram.png)

## API overview

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/signup` | Create an account |
| POST | `/auth/login` | Log in and receive a JWT |
| GET | `/auth/me` | Current user profile |
| POST | `/documents/upload` | Upload a PDF or TXT file |
| GET | `/documents` | List my documents |
| GET | `/documents/{id}` | View a document with its extracted text |
| DELETE | `/documents/{id}` | Delete a document, its chunks and its file |
| GET | `/documents/{id}/search?q=` | Keyword search over a document's chunks |
| POST | `/documents/{id}/summary` | Generate a summary |
| POST | `/chat/sessions` | Start a chat about a document |
| GET | `/chat/sessions` | List my chat sessions |
| GET | `/chat/sessions/{id}/messages` | Read a conversation |
| POST | `/chat/sessions/{id}/ask` | Ask a question |
| GET | `/chat/sessions/{id}/export?format=md\|txt` | Download chat notes |
| GET | `/health`, `/health/db` | Health checks |

Interactive API docs: `http://127.0.0.1:8000/docs`

## Getting started

### Requirements
Python 3.12+, MySQL 8, and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### Run locally

```bash
git clone https://github.com/bhumi-jogadiya/documind.git
cd documind
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create the database and a user in MySQL:

```sql
CREATE DATABASE documind_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'documind_user'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT ALL PRIVILEGES ON documind_db.* TO 'documind_user'@'localhost';
```

Copy `.env.example` to `.env` and fill in `DATABASE_URL`, `SECRET_KEY` (generate one with `python -c "import secrets; print(secrets.token_hex(32))"`) and `GEMINI_API_KEY`. Then:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/app/

### Run with Docker

Set `SECRET_KEY` and `GEMINI_API_KEY` in `.env`, then:

```bash
docker compose up --build
```

Open http://localhost:8000/app/

### Run the tests

Create a MySQL database whose name ends with `_test`, set `TEST_DATABASE_URL` in `.env`, then:

```bash
python -m pytest -v
ruff check .
```

## Design decisions

- **Chunking with overlap** keeps prompts small and avoids cutting an answer in half at a chunk boundary.
- **Grounded prompting** restricts Gemini to the retrieved context to reduce hallucination.
- **Ownership checks** live in one function per resource, and other users get a 404, so the app doesn't reveal that a resource exists.
- **Uploaded files** are stored under random names, never the user's filename.
- **Migrations** (Alembic) record every schema change in version control.

## Known limitations and future work

- Retrieval is keyword-based, so it cannot match different words with the same meaning (for example "car" and "automobile"). Embeddings and semantic search are the next improvement.
- Scanned PDFs without selectable text are not supported (OCR is planned).
- Summaries use the first 30,000 characters of a document.
- Large uploads are processed inside the request. A background job queue would be better for big files.
- Planned: refresh tokens, rate limiting and password reset.
- Responsive UI with automatic dark mode, drag-and-drop upload, formatted answers and collapsible sources
## License

MIT

Built by Bhumi
