from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, HttpUrl, field_validator, ValidationInfo

class URLBase(BaseModel):
    original_url: str

    @field_validator('original_url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        # Basic length validation
        if len(v) < 10:
            raise ValueError('URL is too short')
        return v

class URLCreate(URLBase):
    alias: Optional[str] = None
    expires_at: Optional[datetime] = None

    @field_validator('alias')
    @classmethod
    def validate_alias(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                return None
            if not v.isalnum() and '-' not in v and '_' not in v:
                raise ValueError('Alias must contain only alphanumeric characters, dashes, or underscores')
            if len(v) < 3 or len(v) > 30:
                raise ValueError('Alias must be between 3 and 30 characters long')
        return v

    @field_validator('expires_at')
    @classmethod
    def validate_expiry(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None:
            if v <= datetime.utcnow():
                raise ValueError('Expiration date must be in the future')
        return v

class URLUpdate(BaseModel):
    original_url: Optional[str] = None
    expires_at: Optional[datetime] = None

    @field_validator('original_url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not v.startswith(('http://', 'https://')):
                raise ValueError('URL must start with http:// or https://')
            if len(v) < 10:
                raise ValueError('URL is too short')
        return v

    @field_validator('expires_at')
    @classmethod
    def validate_expiry(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None:
            if v <= datetime.utcnow():
                raise ValueError('Expiration date must be in the future')
        return v

class URLResponse(URLBase):
    id: int
    short_code: str
    alias: Optional[str] = None
    created_at: datetime
    expires_at: Optional[datetime] = None
    clicks: int
    owner_id: int
    short_url: str = ""

    class Config:
        from_attributes = True

class URLListResponse(BaseModel):
    urls: List[URLResponse]
    total: int
    page: int
    pages: int
