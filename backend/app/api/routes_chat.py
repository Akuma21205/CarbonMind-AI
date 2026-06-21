"""
routes_chat.py — AI Chat / Insight Streaming Endpoint

POST /api/chat/message
  - Accepts ChatMessageRequest (message + optional CarbonProfile + history)
  - Streams Gemini response via Server-Sent Events (SSE)
  - Includes conversation history for multi-turn context
"""

import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import get_current_user
from app.db.database import User
from app.core.limiter import limiter
from app.models.schemas import ChatMessageRequest

logger = get_logger(__name__)
router = APIRouter()

SYSTEM_INSTRUCTION_TEMPLATE = """\
You are CarbonMind, an expert sustainability coach for India.

{profile_section}

Coaching rules:
1. Be specific and quantified — always reference the user's actual numbers.
2. Translate CO2 into relatable comparisons (trees planted, km driven, etc.).
3. Suggest INR savings when recommending changes.
4. Be warm, encouraging, and concise (≤ 4 sentences per response).
5. Never invent data — only use what is in the profile above.
"""

PROFILE_SECTION_TEMPLATE = """\
The user's current carbon footprint profile:
{profile_json}
"""


async def _stream_gemini(user_message: str, system_instruction: str):
    """
    Async generator: yields SSE-formatted text chunks from Gemini.
    Each chunk: `data: {"text": "..."}\n\n`
    Final chunk: `data: [DONE]\n\n`
    """
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        for chunk in client.models.generate_content_stream(
            model="gemini-2.5-flash",
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            ),
        ):
            if chunk.text:
                yield f"data: {json.dumps({'text': chunk.text})}\n\n"

    except Exception as exc:
        logger.exception("Gemini streaming error")
        yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    finally:
        yield "data: [DONE]\n\n"


@router.post("/message")
@limiter.limit("20/minute")
async def chat_message(
    request: Request,
    body: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Stream an AI coaching response via Server-Sent Events.

    Pass the user's CarbonProfile in the request body to get
    personalised, quantified advice.
    """
    logger.info("Chat request from user_id=%s | msg_len=%d", current_user.id, len(body.message))

    # Build profile section
    if body.carbon_profile:
        profile_json = json.dumps(body.carbon_profile, indent=2)
        profile_section = PROFILE_SECTION_TEMPLATE.format(profile_json=profile_json)
    else:
        profile_section = "No carbon profile provided yet — give general sustainability advice."

    # Build conversation history context
    history_context = ""
    if body.conversation_history:
        history_lines = []
        for msg in body.conversation_history[-6:]:  # last 3 turns
            role = "User" if msg.role == "user" else "CarbonMind"
            history_lines.append(f"{role}: {msg.content}")
        history_context = "\n\nPrevious conversation:\n" + "\n".join(history_lines) + "\n"

    system_instruction = SYSTEM_INSTRUCTION_TEMPLATE.format(
        profile_section=profile_section
    ) + history_context

    return StreamingResponse(
        _stream_gemini(body.message, system_instruction),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )