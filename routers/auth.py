from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.driver import Driver
from security import create_access_token, get_password_hash, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class RegisterResponse(BaseModel):
    driver_id: int
    message: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


@router.post("/register", response_model=RegisterResponse)
async def register_driver(
    payload: RegisterRequest, db: Session = Depends(get_db)
) -> RegisterResponse:
    existing_driver = db.query(Driver).filter(Driver.email == payload.email).one_or_none()
    if existing_driver:
        raise HTTPException(status_code=400, detail="Email already registered")

    driver = Driver(
        name=payload.name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
    )
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return RegisterResponse(driver_id=driver.driver_id, message="registered")


@router.post("/login", response_model=TokenResponse)
async def login_driver(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    driver = db.query(Driver).filter(Driver.email == form_data.username).one_or_none()
    if driver is None or not verify_password(form_data.password, driver.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token({"sub": str(driver.driver_id)})
    return TokenResponse(access_token=access_token, token_type="bearer")
