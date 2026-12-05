import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import MAX_FILE_SIZE_MB, UPLOAD_DIR

ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


def validate_and_save_file(file: UploadFile) -> tuple[str, str]:
    """Validate an uploaded file and save it to disk.

    Returns (original_filename, saved_path).
    """
    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF and TXT files are allowed",
        )

    # Read one byte more than the limit, so we can tell if the file is too big
    contents = file.file.read(MAX_FILE_SIZE_BYTES + 1)

    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The file is empty",
        )

    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB",
        )

    if extension == ".pdf" and not contents.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The file is not a valid PDF",
        )

    upload_dir = Path(UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    saved_path = upload_dir / f"{uuid.uuid4().hex}{extension}"
    saved_path.write_bytes(contents)

    return original_name, str(saved_path)