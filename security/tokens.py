import jwt
from datetime import timedelta,timezone, datetime
from config import settings
from errors.errors_file import AuthorizationError
import uuid

def create_access_token(user_id : uuid.UUID ) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.TOKEN_EXPIRE_MINUTES)
    payload = {"sub" : str(user_id),"exp" : expire }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def validate_access_token(token : str):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.InvalidTokenError:
        raise AuthorizationError
    user_sub = payload.get("sub")
    if not user_sub:
        raise AuthorizationError
    try:
        user_id = uuid.UUID(user_sub)
    except (ValueError, TypeError):
        raise AuthorizationError
    return user_id
