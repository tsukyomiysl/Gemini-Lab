from schemas.users import UserCreate
from repos.users import user_agent
from errors.errors_file import UniqueFieldError,AuthorizationError,NotFoundError
from schemas.users import OutUser
import uuid
from security.tokens import create_access_token


class UserServicer():
    async def user_registration(self,session, user : UserCreate) -> OutUser:
        try:
            async with session.begin():
                created_user = await user_agent.add_user(user.user_name, user.user_password, session)
            user_out = OutUser.model_validate(created_user)
            return user_out
        except UniqueFieldError:
            raise

    async def get_user_profile(self, user_id : uuid.UUID, session) -> OutUser :
        user = await user_agent.get_user_by_id(user_id, session)
        if not user:
            raise NotFoundError
        user_out = OutUser.model_validate(user)
        return user_out

    async def login_user(self, user_name : str, password : str, session) -> str:
        try:
            user = await user_agent.user_login(user_name, password, session)
            access_token = create_access_token(user.user_id)
            return access_token
        except AuthorizationError:
            raise

    async def update_request_count(self, session, user_id : uuid.UUID):
        try:
            async with session.begin():
                new_count = await user_agent.update_request_count(session=session,user_id=user_id)
            if not new_count:
                raise NotFoundError
            return new_count
        except Exception:
            raise
    
user_servicer = UserServicer()


