from sqlalchemy import insert, select,update, delete, join
from models.tables import Message, Files
from sqlalchemy.exc import IntegrityError


class MessageAgent():
    async def add_message(self, session, chat_id: int, role: str, text: str | None):
        try:
            query = insert(Message).values(chat_id=chat_id,role=role,text=text).returning(Message)
            result = await session.execute(query)
            message = result.scalar_one_or_none()
            return message
        except IntegrityError:
            raise 

    async def select_message(self, session , message_id , chat_id):
        query = select(Message).where(Message.message_id == message_id, Message.chat_id == chat_id)
        result = await session.execute(query)
        selected_message = result.scalar_one_or_none()
        return selected_message

    async def select_all_chat_messages(self, session, chat_id, message_id: int | None = None):
        if not message_id:
            query = select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at.asc(),Message.message_id.asc())
        else:
            query = select(Message).where(Message.message_id <= message_id, Message.chat_id == chat_id).order_by(Message.created_at.asc(), Message.message_id.asc())
        result = await session.execute(query)
        messages = result.scalars().all()
        return messages

    async def change_message(self, session, new_text: str | None, message_id: int, chat_id: int):
        query = update(Message).values(text=new_text).where(Message.message_id == message_id, Message.chat_id == chat_id, Message.role == "user").returning(Message)
        result = await session.execute(query)
        updated_message = result.scalar_one_or_none()
        return updated_message
        
    async def delete_messages(self, session, message_id: int, chat_id: int):
        target_messages = (select(Message.message_id).where(Message.message_id > message_id, Message.chat_id == chat_id))
        delete_files_smt = delete(Files).where(Files.message_id.in_(target_messages)).returning(Files.storage_path)
        result = await session.execute(delete_files_smt)
        paths = result.scalars().all()
        delete_messages = delete(Message).where(Message.message_id > message_id, Message.chat_id == chat_id)
        await session.execute(delete_messages)
        return paths

message_agent = MessageAgent()