from fastapi import APIRouter, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from io import BytesIO
import pytesseract

router = APIRouter(prefix="/ocr", tags=["prescription OCR"])


@router.post("/prescription/upload")
async def extract_prescription(file: UploadFile = File(...)):
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise HTTPException(415, "Upload a PNG, JPEG, or WEBP prescription image")
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(413, "Image must be 10MB or smaller")
    try:
        image = Image.open(BytesIO(raw))
        text = pytesseract.image_to_string(image)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(422, "Could not read the prescription image") from exc
    # Human review remains required: OCR must never be treated as a prescription order.
    candidates = [line.strip() for line in text.splitlines() if len(line.strip()) > 2]
    return {"raw_text": text, "medication_candidates": candidates[:30], "review_required": True}
