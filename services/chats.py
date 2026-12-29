from repos.chats import chat_agent
from errors.errors_file import NotFoundError,UpdateRequestError
from schemas.chats import OutChat, OutMessage
from services.tools import get_messages_with_files, get_all_chat_files
from pathlib import Path
import uuid
from models.tables import Chat
import logging
logger = logging.getLogger(__name__)

class ChatServicer():
    async def create_chat(self, session, title: str | None, user_id: uuid.UUID) -> OutChat:
        try:
            async with session.begin():
                created_chat = await chat_agent.create_chat(session=session,title=title,sender_id=user_id)
            return OutChat.model_validate(created_chat)
        except Exception as error:
            raise

    async def get_one_chat(self, session, chat_id: int, user_id: uuid.UUID) -> OutChat:
        try:
            async with session.begin():
                chat = await chat_agent.get_user_chat(session=session,chat_id=chat_id,user_id=user_id)
                if not chat:
                    raise NotFoundError
                return OutChat.model_validate(chat)
        except Exception:
            raise
        
    async def update_chat_title(self,session, chat_id: int, new_title: str, user_id: uuid.UUID) -> Chat:
        try:
            async with session.begin():
                updated_chat = await chat_agent.update_chat(session=session,chat_id=chat_id, new_title=new_title, sender_id=user_id)
            if not updated_chat:
                raise UpdateRequestError
            return updated_chat
        except Exception:
            raise

    async def get_chats(self, session, user_id: uuid.UUID):
        async with session.begin():
            chats = await chat_agent.get_all_user_chats(session=session,user_id=user_id)
        if not chats:
            return []
        chats = [OutChat.model_validate(i) for  i in chats]
        return chats

    async def delete_chat(self, session , chat_id: int, sender_id: uuid.UUID) -> bool:
        try:
            async with session.begin():
                chat_files = await get_all_chat_files(session=session,chat_id=chat_id)
                chat = await chat_agent.delete_chat(session=session, chat_id=chat_id , user_id=sender_id)
            if not chat:
                raise NotFoundError
            for file in chat_files:
                Path(file.storage_path).unlink(missing_ok=True)
            return True
        except Exception:
            raise

    async def get_chat_messages(self, session , chat_id: int, sender_id: uuid.UUID) -> list[OutMessage]:
        try:
            async with session.begin():
                chat = await chat_agent.get_user_chat(session=session,user_id=sender_id,chat_id=chat_id)
            if not chat:
                raise NotFoundError
            messages = await get_messages_with_files(session=session, chat_id=chat_id)
            return messages
        except Exception:
            raise
    
chat_servicer = ChatServicer()        
