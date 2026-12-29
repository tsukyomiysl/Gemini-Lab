from repos.messages import message_agent
from sqlalchemy.exc import IntegrityError
from errors.errors_file import NotFoundError,UpdateRequestError
from models.tables import Message
from pathlib import Path

class MessageServicer():
    async def add_message(self,session, role: str, chat_id: int , text: str | None ) -> Message :
        try:
            async with session.begin():
                added_message = await message_agent.add_message(session=session,role=role,chat_id=chat_id,text=text)
                return added_message
        except IntegrityError:
            raise 

    async def change_message_text(self, session , chat_id: int, message_id: int, new_text: str | None):
        try:
            async with session.begin():
                changed_message = await message_agent.change_message(session=session,message_id=message_id,new_text=new_text,chat_id=chat_id)
                if not changed_message:
                    raise NotFoundError
                if changed_message.text != new_text:
                    raise UpdateRequestError
                deleted_files_ids = await message_agent.delete_messages(session=session,message_id=message_id, chat_id=chat_id)
            if deleted_files_ids:
                for path in deleted_files_ids:
                    Path(path).unlink(missing_ok=True)
            return changed_message
        except IntegrityError:
            raise

message_servicer = MessageServicer()