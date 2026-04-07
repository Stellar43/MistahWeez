import json
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services.ai_service import stream_ai_response
from database import save_conversation, get_recent_conversations

router = APIRouter()


class ChatRequest(BaseModel):
    messages: list
    save: bool = True


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    """SSE streaming chat endpoint."""
    messages = req.messages

    async def event_generator():
        full_response = ""
        try:
            async for chunk in stream_ai_response(messages):
                full_response += chunk
                data = json.dumps({"text": chunk})
                yield f"data: {data}\n\n"

            # Save to DB
            if req.save and messages:
                last_user = next(
                    (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
                )
                if isinstance(last_user, list):
                    last_user = " ".join(
                        p["text"] for p in last_user if isinstance(p, dict) and p.get("type") == "text"
                    )
                await save_conversation("web", "park_leader", last_user, full_response)

            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history")
async def get_history():
    conversations = await get_recent_conversations(50)
    return {"conversations": conversations}
