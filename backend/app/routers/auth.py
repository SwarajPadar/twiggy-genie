
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models import User
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


router = APIRouter(prefix="/api/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")

        if not user_id:
            raise credentials_error

    except Exception:
        raise credentials_error

    user = db.query(User).filter(User.id == user_id).first()

    if not user or not user.is_active:
        raise credentials_error

    return user

def build_user_response(user: User):
    return UserResponse(
        id=user.id,
        customer_name=user.customer_name,
        email=user.email,
        city=user.city,
        delivery_address=user.delivery_address,
        delivery_lat=user.delivery_lat,
        delivery_lng=user.delivery_lng,
        dietary_preference=user.dietary_preference,
        allergens=user.allergens or [],
        default_budget=user.default_budget,
        is_active=user.is_active
    )


@router.post("/register", response_model=TokenResponse)
def register(
    request: UserRegister,
    db: Session = Depends(get_db)
):
    email = str(request.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    if request.dietary_preference:
        preference = request.dietary_preference.lower()

        if preference not in ["veg", "nonveg", "jain"]:
            raise HTTPException(
                status_code=400,
                detail="Dietary preference must be veg, nonveg, or jain"
            )
    else:
        preference = None

    user = User(
        email=email,
        password_hash=hash_password(request.password),
        customer_name=request.customer_name.strip(),
        city=request.city,
        delivery_address=request.delivery_address,
        delivery_lat=request.delivery_lat,
        delivery_lng=request.delivery_lng,
        dietary_preference=preference,
        allergens=request.allergens,
        default_budget=request.default_budget
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    token = create_access_token(user.id)

    return TokenResponse(
        access_token=token,
        user=build_user_response(user)
    )


@router.post("/login", response_model=TokenResponse)
def login(
    request: UserLogin,
    db: Session = Depends(get_db)
):
    email = str(request.email).lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account has been deactivated"
        )

    token = create_access_token(user.id)

    return TokenResponse(
        access_token=token,
        user=build_user_response(user)
    )


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return build_user_response(current_user)
