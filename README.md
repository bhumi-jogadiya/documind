# DocuMind

AI-powered document Q&A workspace. Upload a PDF or TXT file and ask questions about it.

## Screenshots

| Login | Dashboard | Chat |
|---|---|---|
| ![Login](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) | ![Chat](docs/screenshots/chat.png) |

## Run the app
After starting the server with `uvicorn app.main:app --reload`, open http://127.0.0.1:8000/app/
**Status:** Under development

## Tech Stack
Python, FastAPI, MySQL, Gemini API, pypdf, HTML/CSS/JavaScript

## Features (so far)
- User signup and login with bcrypt password hashing
- JWT authentication with protected routes

## Roadmap
See ROADMAP.md

![ER Diagram](docs/er-diagram.png)

- Upload PDF and TXT documents with validation (type, size, content)
- Page-by-page text extraction with pypdf
- Per-user document access control

- Overlapping text chunking with page numbers
- Keyword retrieval using MySQL FULLTEXT search
- Unit tests for the chunking logic (run with `python -m pytest`)
- AI question answering over documents with Gemini, grounded in retrieved chunks with page references

- Persistent multi-turn chat sessions with saved history
- Document summaries generated with Gemini
- Export chat notes as Markdown or plain text

![CI](https://github.com/bhumi-jogadiya/documind/actions/workflows/ci.yml/badge.svg)

## Run the tests
Create a MySQL database whose name ends with `_test`, set `TEST_DATABASE_URL` in `.env`, then run:

```
python -m pytest -v
```

## Run with Docker
Set `SECRET_KEY` (and optionally `GEMINI_API_KEY`) in `.env`, then:

```
docker compose up --build
```

Open http://localhost:8000/app/