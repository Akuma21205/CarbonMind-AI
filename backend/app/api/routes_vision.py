"""
routes_vision.py — Gemini Multimodal Vision Endpoint

Accepts an image upload (utility bill, fuel receipt, flight ticket)
and extracts the relevant carbon footprint value using Gemini 2.5 Flash Vision.
"""

import json
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, status
from pydantic import BaseModel
from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import User
from app.core.limiter import limiter

logger = get_logger(__name__)
router = APIRouter()

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """\
You are an expert data extractor for a carbon footprint calculator.
Analyze the provided image (a utility bill, fuel receipt, or flight ticket).
Extract the relevant numerical value and its unit.
Return ONLY a valid JSON object matching the requested schema.
Do not include markdown blocks or any other text.
"""

class VisionExtractionResult(BaseModel):
    extracted_value: float
    unit: str
    confidence: str
    type: str

@router.post("/parse-document", response_model=VisionExtractionResult)
@limiter.limit("5/minute")
async def parse_document(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """
    Upload an image of a bill or receipt to automatically extract 
    the consumption data (e.g. kWh, liters, km) for the carbon calculator.
    Limits: images only, max 10 MB.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image (JPEG, PNG, WEBP, etc.).")

    # Enforce file size before reading into memory
    image_bytes = await file.read()
    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is 10 MB.",
        )

    logger.info("Vision API called by user_id=%s | file_size=%d bytes", current_user.id, len(image_bytes))

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    prompt = (
        "Extract the exact energy consumption (e.g., kWh), fuel amount (e.g., liters), "
        "or flight distance (e.g., km) from this document. "
        "Return ONLY a JSON object with 'extracted_value' (float), 'unit' (string), "
        "'confidence' ('high' or 'low'), and 'type' ('electricity', 'fuel', 'flight', or 'unknown')."
    )

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=file.content_type),
                prompt
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
            ),
        )
        
        # Parse the JSON response
        result_dict = json.loads(response.text)
        logger.info("Vision extraction successful: %s", result_dict)
        return VisionExtractionResult(**result_dict)

    except Exception as exc:
        logger.exception("Gemini Vision extraction failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse document. Please enter the value manually."
        )
