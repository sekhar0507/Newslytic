"""
Newslytic – user management & authentication routes.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
import re

import bcrypt
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from config import get_settings
from database import get_db
from models.article import (
    UserCreate,
    UserOut,
    UserUpdate,
    Token,
    LoginRequest,
    OTPRequest,
    OTPVerifyRequest,
    OTPVerifyResponse,
    UsernameCheckResponse,
    ChangePasswordRequest,
)
from services.otp_service import generate_otp, get_expiry, send_otp_email, generate_ticket

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/user", tags=["User"])
settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def _create_token(data: dict) -> str:
    payload = data.copy()
    payload["exp"] = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _is_valid_username(username: str) -> bool:
    return bool(re.match(r"^[a-zA-Z0-9_]{3,30}$", username))


async def _consume_verified_otp(db, email: str, otp_ticket: str | None) -> bool:
    if not otp_ticket:
        return False
    ticket = await db["verified_otp_tickets"].find_one({"ticket": otp_ticket, "email": email})
    if not ticket or ticket["expires_at"] < datetime.utcnow():
        return False
    await db["verified_otp_tickets"].delete_one({"_id": ticket["_id"]})
    return True


async def get_current_user(token: str = Depends(oauth2_scheme), db=Depends(get_db)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    user = await db["users"].find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


@router.post("/register", response_model=UserOut, status_code=201)
async def register(payload: UserCreate, db=Depends(get_db)):
    if await db["users"].find_one({"email": payload.email}):
        raise HTTPException(400, "Email already registered")
    if await db["users"].find_one({"username": payload.username}):
        raise HTTPException(400, "Username already taken")
    if not _is_valid_username(payload.username):
        raise HTTPException(400, "Username must be 3-30 chars and use only letters, numbers, underscore")
    if not await _consume_verified_otp(db, str(payload.email), payload.otp_ticket):
        raise HTTPException(400, "Valid OTP verification required")
    doc = {
        "name": payload.name,
        "username": payload.username,
        "email": payload.email,
        "password_hash": _hash_password(payload.password),
        "preferred_categories": [c.value for c in payload.preferred_categories],
        "preferred_language": payload.preferred_language.value,
        "state": payload.state or payload.location_state,
        "city": payload.city,
        "location_state": payload.location_state,
        "location_country": payload.location_country or "India",
        "created_at": datetime.utcnow(),
    }
    result = await db["users"].insert_one(doc)
    doc["user_id"] = str(result.inserted_id)
    return UserOut(**doc)


@router.post("/login", response_model=Token)
async def login(payload: LoginRequest, db=Depends(get_db)):
    user = await db["users"].find_one({"email": payload.email})
    if not user or not _verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if not await _consume_verified_otp(db, str(payload.email), payload.otp_ticket):
        raise HTTPException(400, "Valid OTP verification required")
    token = _create_token({"sub": str(user["_id"])})
    return Token(access_token=token)


@router.post("/send-otp")
async def send_otp(payload: OTPRequest, db=Depends(get_db)):
    email = str(payload.email).lower()
    now = datetime.utcnow()
    existing = await db["otp_codes"].find_one({"email": email})
    resend_count = 0
    if existing and existing.get("expires_at", now) > now:
        resend_count = existing.get("resend_count", 0)
        if resend_count >= settings.OTP_RESEND_LIMIT:
            raise HTTPException(429, "Resend limit reached. Try again later.")
    otp = generate_otp()
    expires_at = get_expiry(settings.OTP_EXPIRY_MINUTES)
    await db["otp_codes"].update_one(
        {"email": email},
        {"$set": {"otp": otp, "expires_at": expires_at, "updated_at": now}, "$inc": {"resend_count": 1}},
        upsert=True,
    )
    send_otp_email(email, otp)
    return {"message": "OTP sent", "expires_in_seconds": settings.OTP_EXPIRY_MINUTES * 60}


@router.post("/verify-otp", response_model=OTPVerifyResponse)
async def verify_otp(payload: OTPVerifyRequest, db=Depends(get_db)):
    email = str(payload.email).lower()
    record = await db["otp_codes"].find_one({"email": email})
    if not record:
        raise HTTPException(404, "OTP not found. Please request a new OTP.")
    if record["expires_at"] < datetime.utcnow():
        raise HTTPException(400, "OTP expired")
    if payload.otp_code != record["otp"]:
        raise HTTPException(400, "Invalid OTP")
    ticket = generate_ticket()
    await db["verified_otp_tickets"].insert_one(
        {"ticket": ticket, "email": email, "expires_at": get_expiry(settings.OTP_EXPIRY_MINUTES)}
    )
    await db["otp_codes"].delete_one({"_id": record["_id"]})
    return OTPVerifyResponse(verified=True, otp_ticket=ticket)


@router.get("/check-username", response_model=UsernameCheckResponse)
async def check_username(username: str, db=Depends(get_db)):
    if not _is_valid_username(username):
        return UsernameCheckResponse(available=False)
    exists = await db["users"].find_one({"username": username})
    return UsernameCheckResponse(available=not bool(exists))


@router.get("/me", response_model=UserOut)
async def me(current_user=Depends(get_current_user)):
    current_user["user_id"] = str(current_user["_id"])
    return UserOut(**current_user)


@router.post("/preferences", response_model=UserOut)
async def update_preferences(
    payload: UserUpdate,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    update: dict = {}
    if payload.preferred_categories is not None:
        update["preferred_categories"] = [c.value for c in payload.preferred_categories]
    if payload.preferred_language is not None:
        update["preferred_language"] = payload.preferred_language.value
    if payload.state is not None:
        update["state"] = payload.state
    if payload.city is not None:
        update["city"] = payload.city
    if payload.location_state is not None:
        update["location_state"] = payload.location_state
        if "state" not in update:
            update["state"] = payload.location_state
    if payload.location_country is not None:
        update["location_country"] = payload.location_country

    if update:
        await db["users"].update_one({"_id": current_user["_id"]}, {"$set": update})
        current_user.update(update)

    current_user["user_id"] = str(current_user["_id"])
    return UserOut(**current_user)


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    if not _verify_password(payload.old_password, current_user["password_hash"]):
        raise HTTPException(400, "Old password is incorrect")
    await db["users"].update_one(
        {"_id": current_user["_id"]},
        {"$set": {"password_hash": _hash_password(payload.new_password)}},
    )
    return {"message": "Password changed successfully"}
