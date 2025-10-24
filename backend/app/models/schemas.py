
from pydantic import BaseModel
from typing import List, Optional, Any

class ChatRequest(BaseModel):
    message: str

class DataAskRequest(BaseModel):
    question: str

class DataAskResponse(BaseModel):
    sql: str
    columns: List[str]
    rows: List[List[Any]]
    note: str
