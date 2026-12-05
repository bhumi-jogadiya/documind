import logging

from fastapi import HTTPException, status
from google import genai
from google.genai import types

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger("documind.gemini")

SYSTEM_INSTRUCTION = (
    "You are DocuMind, an assistant that answers questions about a user's document. "
    "Answer ONLY using the context provided. "
    "If the answer is not in the context, say exactly: "
    "'I could not find this information in the document.' "
    "Do not use outside knowledge. Keep the answer clear and concise."
)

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


def generate_answer(question: str, chunks: list[dict]) -> str:
    context = "\n\n".join(
        f"[Page {chunk['page_number']}]\n{chunk['chunk_text']}" for chunk in chunks
    )
    prompt = f"Context:\n{context}\n\nQuestion: {question}"

    try:
        response = get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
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

    answer = (response.text or "").strip()
    return answer or "I could not find this information in the document."
