import logging

from fastapi import HTTPException, status
from google import genai
from google.genai import types

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger("documind.gemini")

QA_INSTRUCTION = (
    "You are DocuMind, an assistant that answers questions about a user's document. "
    "Answer ONLY using the document context provided. "
    "If the answer is not in the context, say exactly: "
    "'I could not find this information in the document.' "
    "Use the earlier conversation only to understand follow-up questions. "
    "Do not use outside knowledge. Keep the answer clear and concise."
)

SUMMARY_INSTRUCTION = (
    "You summarize documents. Write a clear summary of the text in 5 to 7 bullet points. "
    "Use only the text provided. Do not add outside information."
)

MAX_SUMMARY_CHARS = 30000

_client = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        if not GEMINI_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="GEMINI_API_KEY is not configured",
            )
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client


def _generate(prompt: str, instruction: str) -> str:
    try:
        response = get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=instruction,
                temperature=0.2,
            ),
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Gemini request failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service is unavailable right now. Please try again.",
        )
    return (response.text or "").strip()


def generate_answer(question: str, chunks: list[dict], history: list[dict] | None = None) -> str:
    context = "\n\n".join(
        f"[Page {chunk['page_number']}]\n{chunk['chunk_text']}" for chunk in chunks
    )

    conversation = ""
    if history:
        lines = [
            f"{'User' if item['role'] == 'user' else 'Assistant'}: {item['message']}"
            for item in history
        ]
        conversation = "Earlier conversation:\n" + "\n".join(lines) + "\n\n"

    prompt = f"{conversation}Document context:\n{context}\n\nQuestion: {question}"
    return _generate(prompt, QA_INSTRUCTION) or "I could not find this information in the document."


def generate_summary(text: str) -> str:
    prompt = f"Text to summarize:\n\n{text[:MAX_SUMMARY_CHARS]}"
    return _generate(prompt, SUMMARY_INSTRUCTION) or "No summary could be generated."