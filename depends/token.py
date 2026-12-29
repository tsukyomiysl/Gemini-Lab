from security.tokens import validate_access_token
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from depends.session import get_session
from security.tokens import validate_access_token
from errors.errors_file import AuthorizationError
from models.tables import User
from schemas.users import OutUser

security = HTTPBearer()

async def get_user(credentials : HTTPAuthorizationCredentials = Depends(security), session = Depends(get_session)):
    try:
        user_id = validate_access_token(credentials.credentials)
    except AuthorizationError:
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate":"Bearer"})
    
    async with session.begin():
        user = await session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate" : "Bearer"})
    return OutUser.model_validate(user)

