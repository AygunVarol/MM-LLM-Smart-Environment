
import os
import requests
from typing import Any, Dict, List, Optional

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b-it-qat")

def _chat_payload(messages: List[Dict[str, Any]], images: Optional[list[str]] = None) -> Dict[str, Any]:
    if images and messages and messages[-1].get("role") == "user":
        messages[-1]["images"] = images
    return {"model": OLLAMA_MODEL, "messages": messages, "stream": False}

def chat(messages: List[Dict[str, Any]], images: Optional[list[str]] = None) -> Dict[str, Any]:
    url = f"{OLLAMA_BASE_URL}/api/chat"
    payload = _chat_payload(messages, images)
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    content = None
    if isinstance(data, dict):
        if "message" in data and isinstance(data["message"], dict):
            content = data["message"].get("content")
        elif "response" in data:
            content = data.get("response")
    return {"content": content, "raw": data}

def generate(prompt: str, images: Optional[list[str]] = None) -> Dict[str, Any]:
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
    if images:
        payload["images"] = images
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return {"content": data.get("response"), "raw": data}
