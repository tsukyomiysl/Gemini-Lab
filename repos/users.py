from security.hash import hash_password
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from models.tables import User
from errors.errors_file import UniqueFieldError,AuthorizationError
from security.hash import verify_password
import uuid

class UserAgent():
    async def add_user(self, user_name : str, user_password : str, session) :
        try:
            password_hash = hash_password(user_password)
            query = insert(User).values(user_name=user_name, user_password=password_hash).returning(User)
            result = await session.execute(query)
            user = result.scalar_one_or_none()
            return user
        except IntegrityError as error:
            if "unique" in str(error.orig):
                raise UniqueFieldError
            else:
                raise

    async def get_user_by_id(self, user_id: uuid.UUID, session):
        query = select(User).where(User.user_id == user_id)
        result = await session.execute(query)
        user = result.scalar_one_or_none()
        return user

    async def user_login(self, user_name : str , password : str, session):
        query = select(User).where(User.user_name == user_name)
        result = await session.execute(query)
        user = result.scalar_one_or_none()
        if not user or not verify_password(plain_password=password, current_password_hash=user.user_password):
            raise AuthorizationError
        return user
    
    async def update_request_count(self, user_id : uuid.UUID, session):
        query = update(User).values(requests_count=User.requests_count + 1).where(User.user_id == user_id).returning(User.requests_count)
        result = await session.execute(query)
        return result.scalar_one_or_none()

user_agent = UserAgent()
