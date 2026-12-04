from fastapi import FastAPI

app = FastAPI(
    title="DocuMind",
    description="AI-powered document Q&A API",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}