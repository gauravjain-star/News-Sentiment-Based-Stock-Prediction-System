import random
from datetime import datetime, timedelta
from email.message import EmailMessage

import aiosmtplib
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from config import (
    JWT_ALGORITHM,
    JWT_EXPIRE_MINUTES,
    JWT_SECRET,
    OTP_EXPIRE_MINUTES,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USER,
)
from database import OTPRecord, User
from models.schemas import LoginRequest, OTPVerifyRequest, SignupRequest, TokenResponse

router = APIRouter(tags=["auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(pw: str) -> str:
    return pwd_ctx.hash(pw)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)


def create_jwt(data: dict) -> str:
    payload = {**data, "exp": datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def send_otp_email(to_email: str, otp: str):
    msg = EmailMessage()
    msg["From"] = SMTP_FROM or SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = "Your Stock Signal System OTP"
    msg.set_content(f"Your one-time password is: {otp}\n\nIt expires in {OTP_EXPIRE_MINUTES} minutes.")
    await aiosmtplib.send(
        msg,
        hostname=SMTP_HOST,
        port=SMTP_PORT,
        username=SMTP_USER,
        password=SMTP_PASSWORD,
        start_tls=True,
    )


async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    user = await User.find_one(User.email == email)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@router.post("/signup")
async def signup(req: SignupRequest):
    if len(req.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    existing = await User.find_one(User.email == req.email)
    if existing and existing.is_verified:
        raise HTTPException(400, "Email already registered")
    if existing:
        await existing.delete()
    await User(
        email=req.email,
        full_name=req.full_name,
        hashed_password=hash_password(req.password),
        is_verified=False,
        watchlist=["AAPL.US", "TSLA.US", "AMZN.US"],
    ).insert()
    otp = str(random.randint(100000, 999999))
    expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRE_MINUTES)
    await OTPRecord.find(OTPRecord.email == req.email).delete()
    await OTPRecord(email=req.email, otp=hash_password(otp), expires_at=expires).insert()
    try:
        await send_otp_email(req.email, otp)
    except Exception as exc:
        raise HTTPException(500, f"Failed to send OTP email: {exc}") from exc
    return {"message": "OTP sent to your email. Verify to complete signup."}


@router.post("/verify-otp")
async def verify_otp(req: OTPVerifyRequest):
    record = await OTPRecord.find_one(OTPRecord.email == req.email)
    if not record:
        raise HTTPException(400, "No OTP found for this email. Please sign up again.")
    if datetime.utcnow() > record.expires_at:
        await record.delete()
        raise HTTPException(400, "OTP expired. Please sign up again.")
    if not verify_password(req.otp, record.otp):
        raise HTTPException(400, "Incorrect OTP.")
    user = await User.find_one(User.email == req.email)
    if not user:
        raise HTTPException(400, "User not found. Please sign up again.")
    user.is_verified = True
    await user.save()
    await record.delete()
    token = create_jwt({"sub": user.email})
    return TokenResponse(
        access_token=token, user_id=str(user.id), email=user.email, full_name=user.full_name
    )


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    user = await User.find_one(User.email == req.email)
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(401, "Invalid email or password")
    if not user.is_verified:
        raise HTTPException(403, "Account not verified. Check your email for OTP.")
    user.last_login = datetime.utcnow()
    await user.save()
    token = create_jwt({"sub": user.email})
    return TokenResponse(
        access_token=token, user_id=str(user.id), email=user.email, full_name=user.full_name
    )


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "watchlist": current_user.watchlist,
        "created_at": current_user.created_at,
    }


@router.post("/resend-otp")
async def resend_otp(req: OTPVerifyRequest):
    user = await User.find_one(User.email == req.email)
    if not user:
        raise HTTPException(400, "Email not found. Please sign up first.")
    otp = str(random.randint(100000, 999999))
    expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRE_MINUTES)
    await OTPRecord.find(OTPRecord.email == req.email).delete()
    await OTPRecord(email=req.email, otp=hash_password(otp), expires_at=expires).insert()
    await send_otp_email(req.email, otp)
    return {"message": "OTP resent successfully."}
