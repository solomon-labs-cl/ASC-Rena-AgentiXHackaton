from datetime import datetime

from pydantic import BaseModel, Field


class SupportPresetRecord(BaseModel):
    preset_id: str
    name: str
    description: str
    base_system_prompt: str


class SupportAssistantProfileRecord(BaseModel):
    active_preset_id: str
    tone: str
    response_length: str
    extra_instructions: str
    base_system_prompt_override: str
    resolved_system_prompt: str
    presets: list[SupportPresetRecord]


class SupportAssistantProfileUpdate(BaseModel):
    active_preset_id: str
    tone: str = Field(min_length=2, max_length=80)
    response_length: str = Field(min_length=2, max_length=40)
    extra_instructions: str = Field(default="", max_length=4000)
    base_system_prompt_override: str = Field(default="", max_length=12000)


class SupportContextDocumentRecord(BaseModel):
    document_id: str
    title: str
    file_name: str
    file_type: str
    size_bytes: int
    uploaded_at: datetime
    snippet: str
    tags: list[str]
