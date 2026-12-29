from services.tools import verify_chat_id
from repos.messages import message_agent
from models.tables import Message
from config import settings
from services.messages import message_servicer
from services.files import file_servicer


class TransmitServicer():
    async def message_assembly(self,session, chat_id , text , sender_id) -> Message:
        role = settings.ROLES["person"]
        async with session.begin():
            verified_chat_id = await verify_chat_id(session=session,chat_id=chat_id,prompt=text,sender_id=sender_id)
            created_message = await message_agent.add_message(session=session,role=role,chat_id=verified_chat_id,text=text)
        return created_message
    
    async def save_model_answer(self, session, answers, message):
        added_model_answer = await message_servicer.add_message(session=session,chat_id=message.chat_id, text=answers.answer.text,role=settings.ROLES["model"])
        added_model_files = await file_servicer.write_files(session=session,files=answers.answer.media,message_id=added_model_answer.message_id)
        return added_model_answer

transmit_servicer = TransmitServicer()