from pydantic import BaseModel, ConfigDict, Field
import uuid
from schemas.gemini import EncodeMediaResult
from datetime import datetime

class CreateChat(BaseModel):
    title : None | str  = Field(max_length=40, default=None)

class OutChat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chat_id : int
    sender_id : uuid.UUID
    title : str | None
    created_at : datetime

class AnswerModel(BaseModel):
    chat_id : int 
    user_message_id : int
    user_text : str | None
    model_answer : EncodeMediaResult

class OutFile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    file_id: int
    original_name: str | None
    mime_type: str
    byte_size: int
    storage_path : str

class OutResponseFile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    file_id: int
    original_name: str | None
    mime_type: str
    byte_size: int

class OutMessage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: int
    role: str
    text: str | None
    created_at: datetime
    files: list[OutFile] = []

class OutResponseMessage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: int
    role: str
    text: str | None
    created_at: datetime
    files: list[OutResponseFile] = []

class PatchMessageModel(BaseModel):
    chat_id : int
    new_text : str | None = None
