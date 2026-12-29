from sqlalchemy import select, insert, join, delete
from models.tables import Files, Message , Chat
from schemas.files import FileToAdd
from dataclasses import asdict
import uuid
class FileAgent():
    async def add_files(self, session, file_data : list[FileToAdd] ):
        files_dicts = [asdict(item) for item in file_data]
        query = insert(Files).values(files_dicts).returning(Files)
        result = await session.execute(query)
        inserted_files = result.scalars().all()
        return inserted_files

    async def select_file(self,session,file_id : int):
        query = select(Files).where(Files.file_id == file_id)
        result = await session.execute(query)
        file = result.scalar_one_or_none()
        return file
    
    async def all_files_by_message(self, session, message_id : int):
        query = select(Files).where(Files.message_id == message_id).order_by(Files.file_id.asc())
        result = await session.execute(query)
        files = result.scalars().all()
        return files

    async def all_files_by_filters(self, session, messages_ids : list[int] ):
        if not messages_ids:
            return []
        query = select(Files).where(Files.message_id.in_(messages_ids)).order_by(Files.file_id.asc())
        result = await session.execute(query)
        files = result.scalars().all()
        return files

    async def get_file(self, session, file_id: int, user_id: uuid.UUID):
        query = select(Files).join(Message,Message.message_id == Files.message_id).join(
        Chat,Chat.chat_id == Message.chat_id).where(Files.file_id == file_id, Chat.sender_id == user_id )
        result = await session.execute(query)
        file = result.scalar_one_or_none()
        return file
        

file_agent = FileAgent()

