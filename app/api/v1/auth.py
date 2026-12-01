from fastapi import APIRouter, Depends, HTTPException
from app.services.auth_services import create_user , authenticate_user
from app.utils.tokenizor import create_access_token
from app.db.database import get_session
from app.schemas.auth_schemas import UserCreate, UserResponse, UserLogin
from psycopg.errors import UniqueViolation
router = APIRouter()

@router.post("/signup", response_model= UserResponse, status_code=201)
def create_name_user(user:UserCreate, session =  Depends(get_session)):
    try:
        return create_user(user.name, user.email, user.password,session )
    except UniqueViolation:
        raise HTTPException(
        status_code=409,
        detail="Email already registered"
    )

@router.post('/login')
def login(user: UserLogin, session = Depends(get_session)):
    authenticated_user = authenticate_user(
        user.email,
        user.password,
        session
        )

    if not authenticated_user:
         raise HTTPException(status_code=401, detail="invalid cretdentials#1")
        

    token  = create_access_token(authenticated_user['id'])

    return {
        "token": token,
        "token_type": "bearer"
    }
