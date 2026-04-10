from __future__ import annotations

import logging
import random
import smtplib
import uuid
from datetime import datetime, timedelta
from email.message import EmailMessage

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def generate_otp() -> str:
    if not getattr(settings, "SMTP_HOST", ""):
        return "123456"
    return f"{random.randint(0, 999999):06d}"


def utcnow() -> datetime:
    return datetime.utcnow()


def get_expiry(minutes: int = 5) -> datetime:
    return utcnow() + timedelta(minutes=minutes)


def generate_ticket() -> str:
    return uuid.uuid4().hex


def send_otp_email(email: str, otp: str) -> None:
    smtp_host = getattr(settings, "SMTP_HOST", "")
    smtp_port = getattr(settings, "SMTP_PORT", 587)
    smtp_user = getattr(settings, "SMTP_USER", "")
    smtp_password = getattr(settings, "SMTP_PASSWORD", "")
    smtp_from = getattr(settings, "SMTP_FROM", smtp_user or "newslytic@example.com")

    if not smtp_host:
        logger.info("SMTP not configured, mock OTP for %s is %s", email, otp)
        return

    msg = EmailMessage()
    msg["Subject"] = "Your Newslytic OTP"
    msg["From"] = smtp_from
    msg["To"] = email
    msg.set_content(f"Your OTP is {otp}. It expires in 5 minutes.")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if smtp_user:
            smtp.login(smtp_user, smtp_password)
        smtp.send_message(msg)
