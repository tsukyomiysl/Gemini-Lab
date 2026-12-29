from sqlalchemy import insert, select, delete, update
from sqlalchemy.exc import IntegrityError
from models.tables import Chat
import uuid
from typing import Any

class ChatAgent():
    async def create_chat(self, session, sender_id : uuid.UUID, title : str | None = None) -> Chat:
        try:
            values: dict[str, Any] = {"sender_id" : sender_id}
            if title:
                values["title"] = title
            query = insert(Chat).values(**values).returning(Chat)
            result = await session.execute(query)
            created_chat = result.scalar_one_or_none()
            return created_chat
        except IntegrityError:
            raise

    async def get_user_chat(self, session, chat_id: int , user_id: uuid.UUID) -> Chat | None:
        query = select(Chat).where(Chat.chat_id == chat_id, Chat.sender_id == user_id)
        result = await session.execute(query)
        chat = result.scalar_one_or_none()
        return chat
    
    async def get_all_user_chats(self, session, user_id: uuid.UUID) -> list:
        query = select(Chat).where(Chat.sender_id == user_id).order_by(Chat.chat_id.desc())
        result = await session.execute(query)
        chats = result.scalars().all()
        return chats

    async def delete_chat(self, session,chat_id: int, user_id: uuid.UUID) -> int | None :
        try:
            query = delete(Chat).where(Chat.sender_id == user_id, Chat.chat_id == chat_id).returning(Chat.chat_id)
            result = await session.execute(query)
            deleted_chat_id = result.scalar_one_or_none()
            return deleted_chat_id
        except IntegrityError:
            raise

    async def update_chat(self, session, chat_id : int, new_title : str, sender_id : uuid.UUID) -> Chat | None:
        try:
            query = update(Chat).values(title = new_title).where(Chat.chat_id == chat_id, Chat.sender_id == sender_id).returning(Chat)
            result = await session.execute(query)
            updated_chat = result.scalar_one_or_none()
            return updated_chat
        except IntegrityError :
            raise 

chat_agent = ChatAgent()