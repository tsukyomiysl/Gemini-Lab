from fastapi import APIRouter, Depends, HTTPException
from schemas.users import UserCreate, OutUser, UserLogin
from depends.session import get_session
from depends.token import get_user
from services.users import user_servicer
from errors.errors_file import UniqueFieldError,AuthorizationError,NotFoundError
import logging

users_router = APIRouter(prefix="/users", tags=["users"])

logger = logging.getLogger(__name__)

@users_router.post("", response_model=OutUser, status_code=201)
async def register_user(user_data : UserCreate, session = Depends(get_session)):
    try:
        created_user = await user_servicer.user_registration(session, user_data)
        return created_user
    except UniqueFieldError:
        logger.warning("Username already exists, route: %s", register_user.__name__)
        raise HTTPException(status_code=409, detail="User already exists")
@users_router.post("/login")
async def login_user(user_data : UserLogin, session = Depends(get_session)):
    try:
        access_token = await user_servicer.login_user(user_name=user_data.user_name, password=user_data.user_password, session=session)
    except AuthorizationError:
        logger.warning("Login error, route: %s", login_user.__name__)
        raise HTTPException(status_code=401,detail="Authorization error")
    return {"access_token":access_token}

@users_router.get("")
async def get_current_user_info(session = Depends(get_session), user = Depends(get_user)):
    try:
        profile = await user_servicer.get_user_profile(user.user_id, session)
        return profile
    except NotFoundError:
        logger.warning("User not found, route: %s", get_current_user_info.__name__)
        raise HTTPException(status_code=404, detail="User not found")