"""Newslytic – Pydantic data models for Users, Articles, and Feeds."""
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class Category(str, Enum):
    technology = "technology"
    business = "business"
    politics = "politics"
    sports = "sports"
    health = "health"
    science = "science"
    entertainment = "entertainment"
    world = "world"


class Language(str, Enum):
    en = "en"
    ta = "ta"
    hi = "hi"
    te = "te"
    kn = "kn"
    ml = "ml"
    bn = "bn"
    mr = "mr"
    gu = "gu"
    pa = "pa"
    ur = "ur"
    ar = "ar"
    fr = "fr"


class IndianState(str, Enum):
    tamil_nadu = "Tamil Nadu"
    maharashtra = "Maharashtra"
    delhi = "Delhi"
    karnataka = "Karnataka"
    kerala = "Kerala"
    andhra_pradesh = "Andhra Pradesh"
    telangana = "Telangana"
    gujarat = "Gujarat"
    rajasthan = "Rajasthan"
    uttar_pradesh = "Uttar Pradesh"
    west_bengal = "West Bengal"
    punjab = "Punjab"
    madhya_pradesh = "Madhya Pradesh"
    bihar = "Bihar"
    odisha = "Odisha"
    other = "Other"


# ── User ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    name: str
    username: str
    email: EmailStr
    password: str
    preferred_categories: List[Category] = [Category.world, Category.technology]
    preferred_language: Language = Language.en
    state: Optional[str] = None
    city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: str = "India"
    otp_ticket: Optional[str] = None


class UserUpdate(BaseModel):
    preferred_categories: Optional[List[Category]] = None
    preferred_language: Optional[Language] = None
    state: Optional[str] = None
    city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = None


class UserOut(BaseModel):
    user_id: str
    name: str
    username: Optional[str] = None
    email: EmailStr
    preferred_categories: List[Category]
    preferred_language: Language
    state: Optional[str] = None
    city: Optional[str] = None
    location_state: Optional[str] = None
    location_country: Optional[str] = "India"


# ── Article ───────────────────────────────────────────────────────────────────

class ArticleIn(BaseModel):
    title: str
    content: str
    author: Optional[str] = None
    published_date: datetime = Field(default_factory=datetime.utcnow)
    source: str
    url: str
    image_url: Optional[str] = None
    category: Optional[Category] = None
    region: Optional[str] = None  # e.g. "Tamil Nadu", "India", "World"


class ArticleOut(BaseModel):
    article_id: str
    title: str
    summary: str
    category: Category
    source: str
    url: str
    content: Optional[str] = None
    image_url: Optional[str] = None
    published_date: datetime
    audio_available: bool = False
    region: Optional[str] = "world"


# ── Feed ──────────────────────────────────────────────────────────────────────

class FeedItem(BaseModel):
    feed_id: str
    article: ArticleOut
    relevance_score: float


# ── Auth ──────────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    otp_ticket: Optional[str] = None


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    otp_code: str = Field(min_length=6, max_length=6)


class OTPVerifyResponse(BaseModel):
    verified: bool
    otp_ticket: str


class UsernameCheckResponse(BaseModel):
    available: bool


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=6)
    new_password: str = Field(min_length=6)


# ── Translation ───────────────────────────────────────────────────────────────

class TranslateRequest(BaseModel):
    article_id: str
    target_language: Language


class TranslateResponse(BaseModel):
    article_id: str
    target_language: Language
    translated_summary: str


# ── TTS ───────────────────────────────────────────────────────────────────────

class AudioRequest(BaseModel):
    article_id: str
    language: Language = Language.en


class AudioResponse(BaseModel):
    audio_id: str
    article_id: str
    audio_url: str
    language: Language
