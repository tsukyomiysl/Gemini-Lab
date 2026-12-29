from errors.errors_file import EmptyRequest
from services.files import file_servicer
from services.transmits import transmit_servicer
from services.chats import chat_servicer
from services.users import user_servicer
from ai_interaction.client_process import gemini_agent
from schemas.chats import AnswerModel
from services.tools import get_messages_with_files, check_values
from services.messages import message_servicer

class Supervisor():
    async def send_request_process(self, session, files, text, chat_id, user_id ):
        if not (text and text.strip()) and not files:
            raise EmptyRequest
        processed_files = await file_servicer.handle_file(files=files)
        message = await transmit_servicer.message_assembly(session=session,chat_id=chat_id,sender_id=user_id,text=text)
        saved_files = await file_servicer.write_files(session=session,files=processed_files,message_id=message.message_id)
        messages = await chat_servicer.get_chat_messages(session=session,sender_id=user_id, chat_id=message.chat_id)
        answers = await gemini_agent.send_request(messages=messages)
        await user_servicer.update_request_count(session=session,user_id=user_id)
        model_message = await transmit_servicer.save_model_answer(session=session,message=message,answers=answers)
        return AnswerModel(chat_id=model_message.chat_id, model_answer=answers.encoded_answer,user_text=text, user_message_id=message.message_id )

    async def patch_message(self, session, message_id, chat_id, user_id, new_text):
        is_valid = await check_values(session=session,message_id=message_id,chat_id=chat_id,new_text=new_text,user_id=user_id)
        messages = await get_messages_with_files(session=session,chat_id=chat_id,message_id=message_id, new_text=new_text)
        answers = await gemini_agent.send_request(messages=messages)
        await user_servicer.update_request_count(session=session,user_id=user_id)
        changed_message = await message_servicer.change_message_text(session=session,chat_id=chat_id, message_id=message_id, new_text=new_text)
        model_message = await transmit_servicer.save_model_answer(session=session,message=changed_message,answers=answers)
        return AnswerModel(chat_id=model_message.chat_id, model_answer=answers.encoded_answer,user_text=changed_message.text, user_message_id=message_id)


supervisor = Supervisor()