from fastapi import FastAPI

from app.core.config import APP_NAME, APP_VERSION

app = FastAPI(
    title=APP_NAME,
    description="AI-powered document Q&A API",
    version=APP_VERSION,
)


@app.get("/health")
def health_check():
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}