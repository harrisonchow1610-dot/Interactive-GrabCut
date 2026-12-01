from datetime import datetime

from pydantic import BaseModel


class SessionInfo(BaseModel):
    session_id: str
    filename: str
    width: int
    height: int
    format: str
    file_size: int

    status: str
    initialized: bool
    mask_version: int

    created_at: datetime
    updated_at: datetime


class SessionResponse(BaseModel):
    success: bool = True
    data: SessionInfo


class DeleteSessionResponse(BaseModel):
    success: bool = True
    message: str
