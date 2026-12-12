from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class UserPreferenceSchema(BaseModel):
    language: str = Field(default="en", pattern="^(en|hi|kn)$")
    senior_mode: bool = False
    dark_mode: bool = False
    high_contrast: bool = False
    voice_enabled: bool = False
    notifications_enabled: bool = False
    external_ai_consent: bool = False


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    language: str = Field(default="en", pattern="^(en|hi|kn)$")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    current_streak: int
    created_at: datetime
    preferences: UserPreferenceSchema

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
