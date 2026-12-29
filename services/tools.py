from repos.chats import chat_agent
from errors.errors_file import ChatUsageError,NotFoundError,EmptyRequest
from repos.files import file_agent
from repos.messages import message_agent
from schemas.chats import OutMessage, OutFile
from models.tables import Files
import uuid

async def verify_chat_id(session, chat_id: int, sender_id: uuid.UUID,prompt: str) -> int:
    if chat_id is None:
        created_chat = await chat_agent.create_chat(session=session,sender_id=sender_id,title=(prompt or "новый чат")[:40])
        return created_chat.chat_id
    chat = await chat_agent.get_user_chat(session=session,chat_id=chat_id,user_id=sender_id)
    if not chat:
        raise ChatUsageError
    return chat_id

async def get_messages_with_files(session , chat_id: int, message_id: int | None=None, new_text: str|None = None) -> list[OutMessage]:
    async with session.begin():
        messages = await message_agent.select_all_chat_messages(session=session, chat_id=chat_id, message_id=message_id)
        message_ids = [msg.message_id for msg in messages]
        files = await file_agent.all_files_by_filters(session=session,messages_ids=message_ids)
    files_by_message = {}
    for file in files:
        files_by_message.setdefault(file.message_id, []).append(file)
    messages_with_files = []
    for msg in messages:
        msg_files = files_by_message.get(msg.message_id,[])
        messages_with_files.append(OutMessage(message_id=msg.message_id,role=msg.role, text=msg.text if msg.message_id != message_id else new_text, created_at=msg.created_at, files=[OutFile.model_validate(item) for item in msg_files]))
    return messages_with_files

async def get_all_chat_files(session ,chat_id: int) -> list[Files]:
    messages = await message_agent.select_all_chat_messages(session=session, chat_id=chat_id)
    message_ids = [msg.message_id for msg in messages]
    files = await file_agent.all_files_by_filters(session=session,messages_ids=message_ids,)
    return files

async def check_values(session, message_id, new_text, chat_id, user_id):
    async with session.begin():
        chat = await chat_agent.get_user_chat(session=session,chat_id=chat_id,user_id=user_id)
        if not chat:
            raise NotFoundError
        if chat.sender_id != user_id:
            raise ChatUsageError
        message_files = await file_agent.all_files_by_message(session=session,message_id=message_id)
        if not message_files and not (new_text and new_text.strip()):
            raise EmptyRequest
    return True
