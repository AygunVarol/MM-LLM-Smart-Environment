
from fastapi import APIRouter, UploadFile, File, Form
from typing import List, Optional
from ..services.ollama_client import chat
from ..utils.images import files_to_base64
from ..services.kg_store import KGStore

router = APIRouter()
kg = KGStore()

@router.post("/chat")
async def chat_endpoint(message: str = Form(...), images: Optional[List[UploadFile]] = File(None)):
    images_b64 = await files_to_base64(images) if images else None
    system = {
        "role": "system",
        "content": "You are a helpful local assistant. If images are provided, analyze them. Keep responses concise unless details are requested.\n\nRelevant KG facts (if any):\n" + kg.short_context_for(message)
    }
    user = {"role": "user", "content": message}
    try:
        result = chat([system, user], images=images_b64)
        return {"content": result.get("content") or "No content returned.", "raw": result.get("raw")}
    except Exception as e:
        if images_b64:
            return {"content":"The configured model might not support images. Try a vision-capable model (e.g., 'llava').","error":str(e)}
        return {"content":"Error contacting the local model.","error":str(e)}
