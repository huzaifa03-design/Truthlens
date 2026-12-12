from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, UserPreference
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserPreferenceSchema,
    UserProfileUpdateRequest,
    UserResponse,
)
from app.utils.security import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _touch_streak(user: User, db: Session) -> None:
    today = datetime.now(timezone.utc).date()
    today_str = today.isoformat()
    if user.last_activity_date == today_str:
        return
    if user.last_activity_date:
        try:
            prev = datetime.fromisoformat(user.last_activity_date).date()
            delta = (today - prev).days
            if delta == 1:
                user.current_streak = (user.current_streak or 0) + 1
            elif delta > 1:
                user.current_streak = 1
        except ValueError:
            user.current_streak = 1
    else:
        user.current_streak = 1
    user.last_activity_date = today_str
    db.commit()


def _serialize_user(user: User) -> UserResponse:
    prefs = user.preferences or UserPreference(user_id=user.id)
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        current_streak=user.current_streak,
        created_at=user.created_at,
        preferences=UserPreferenceSchema(
            language=prefs.language,
            senior_mode=prefs.senior_mode,
            dark_mode=prefs.dark_mode,
            high_contrast=prefs.high_contrast,
            voice_enabled=prefs.voice_enabled,
            notifications_enabled=prefs.notifications_enabled,
            external_ai_consent=prefs.external_ai_consent,
        ),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        hashed_password=hash_password(payload.password),
        role="user",
        current_streak=1,
        last_activity_date=datetime.now(timezone.utc).date().isoformat(),
    )
    db.add(user)
    db.flush()

    prefs = UserPreference(user_id=user.id, language=payload.language)
    db.add(prefs)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, user.role)
    return TokenResponse(access_token=token, user=_serialize_user(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive.")

    _touch_streak(user, db)
    db.refresh(user)
    token = create_access_token(user.id, user.email, user.role)
    return TokenResponse(access_token=token, user=_serialize_user(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.put("/preferences", response_model=UserResponse)
def update_preferences(
    payload: UserPreferenceSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = current_user.preferences
    if not prefs:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)

    prefs.language = payload.language
    prefs.senior_mode = payload.senior_mode
    prefs.dark_mode = payload.dark_mode
    prefs.high_contrast = payload.high_contrast
    prefs.voice_enabled = payload.voice_enabled
    prefs.notifications_enabled = payload.notifications_enabled
    prefs.external_ai_consent = payload.external_ai_consent
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.delete("/account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(current_user)
    db.commit()
    return {"message": "Your SafeNet account and associated personal records have been deleted."}
