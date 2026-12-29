from fastapi import APIRouter, Depends, HTTPException, Form,File, UploadFile
from depends.token import get_user
from depends.session import get_session
from services.chats import chat_servicer
from services.supervisor import supervisor
from errors.errors_file import (NotFoundError ,EmptyRequest, ClearMessagesError,
UpdateRequestError, FilesSaveError,FileSizeError,FileTypeError, ChatUsageError,)
from schemas.chats import AnswerModel, OutChat, CreateChat, PatchMessageModel, OutResponseMessage
from sqlalchemy.exc import IntegrityError
import logging

chat_router = APIRouter(prefix="/chats", tags=["chat"])
logger = logging.getLogger(__name__)

@chat_router.post("", response_model=OutChat, status_code=201)
async def create_new_chat(chat_setting : CreateChat, session = Depends(get_session), user = Depends(get_user)):
    try:
        created_chat = await chat_servicer.create_chat(session=session,user_id=user.user_id, title=chat_setting.title)
        return created_chat
    except Exception:
        logger.error("Unknown database error, route: %s", create_new_chat.__name__)
        raise HTTPException(status_code=500, detail="Unknown insertion error")

@chat_router.get("/{chat_id}", response_model=OutChat)
async def get_chat(chat_id: int , session = Depends(get_session), user = Depends(get_user)):
    try:
        gotten_chat = await chat_servicer.get_one_chat(session=session, user_id = user.user_id, chat_id=chat_id)
        return gotten_chat
    except NotFoundError:
        logger.warning("Chat not found, route: %s", get_chat.__name__)
        raise HTTPException(status_code=404, detail="Chat not found")

@chat_router.get("")
async def get_user_chats(session = Depends(get_session), user=Depends(get_user)):
    try:
        user_chats = await chat_servicer.get_chats(session=session,user_id=user.user_id)
        return user_chats
    except NotFoundError:
        logger.warning("No user chats found, route: %s", get_user_chats.__name__)
        raise HTTPException(status_code=404, detail="No user chats found")

@chat_router.get("/{chat_id}/messages", response_model = list[OutResponseMessage])
async def get_chat_messages(chat_id : int, session = Depends(get_session), user=Depends(get_user)):
    try:
        messages = await chat_servicer.get_chat_messages(session=session, sender_id=user.user_id, chat_id=chat_id)
        return messages
    except NotFoundError:
        logger.warning("Chat not found, route: %s", get_chat_messages.__name__)
        raise HTTPException(status_code=404, detail="Chat not found")

@chat_router.post("/messages", response_model=AnswerModel)
async def send_request(chat_id : int | None = None, text: str |  None = Form(default=None), files : list[UploadFile] | None = File(default=None), session = Depends(get_session), user= Depends(get_user)):
    try:
        answer = await supervisor.send_request_process(session=session,user_id=user.user_id, chat_id=chat_id,text=text,files=files)
        return answer
    except ChatUsageError:
        logger.warning("Chat verification error: %s, route: %s", user.user_id, send_request.__name__)
        raise HTTPException(status_code=403, detail="Wrong chat or user ID")
    except (FileTypeError,FileSizeError):
        logger.warning("Input file validation error: %s, route: %s", user.user_id, send_request.__name__)
        raise HTTPException(status_code=422, detail="File configuration error")
    except FilesSaveError:
        logger.error("File save process error, route: %s", send_request.__name__)
        raise HTTPException(status_code=500, detail="The file was not saved")
    except EmptyRequest:
        logger.warning("Empty input data: %s, route: %s", user.user_id, send_request.__name__)
        raise HTTPException(status_code=422, detail="Request cannot be empty")

@chat_router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id : int , session = Depends(get_session), user=Depends(get_user)):
    try:
        await chat_servicer.delete_chat(session=session, sender_id=user.user_id, chat_id=chat_id)
        return 
    except NotFoundError:
        logger.warning("Chat not found, route: %s", delete_chat.__name__)
        raise HTTPException(status_code=404, detail="Chat not found")
    
@chat_router.patch("/{chat_id}", response_model=OutChat)
async def change_chat_title(chat_id : int , new_title : str = Form(...) ,session = Depends(get_session), user = Depends(get_user)):
    try:
        changed_chat = await chat_servicer.update_chat_title(session=session, chat_id=chat_id,new_title=new_title, user_id=user.user_id)
        return changed_chat
    except UpdateRequestError:
        logger.warning("Wrong chat data, route: %s", change_chat_title.__name__)
        raise HTTPException(status_code=404, detail="Wrong chat data")
    
@chat_router.patch("/messages/{message_id}", response_model=AnswerModel)
async def change_chat_message(change_data: PatchMessageModel,message_id: int , session = Depends(get_session), user= Depends(get_user)):
    try:
        model_message = await supervisor.patch_message(session=session, chat_id=change_data.chat_id, new_text=change_data.new_text,message_id=message_id,user_id=user.user_id)
        return model_message
    except NotFoundError:
        logger.warning("Data not found, route: %s", change_chat_message.__name__)
        raise HTTPException(status_code=404, detail="Data not found")
    except UpdateRequestError:
        logger.error("Message was not changed, route: %s", change_chat_message.__name__)
        raise HTTPException(status_code=500, detail="Message was not changed")
    except ClearMessagesError:
        logger.error("Chat clear error, route: %s", change_chat_message.__name__)
        raise HTTPException(status_code=500, detail="The chat was not cleared")
    except IntegrityError as error:
        logger.error("Unknown DB error: %s, route: %s", error, change_chat_message.__name__)
        raise HTTPException(status_code=500, detail="Invalid database process")
    except FilesSaveError:
        logger.error("File save error, route: %s", change_chat_message.__name__)
        raise HTTPException(status_code=500, detail="The file was not saved")
    except EmptyRequest:
        logger.warning("Empty request, route: %s", change_chat_message.__name__)
        raise HTTPException(status_code=422, detail="Request cannot be empty")
    except ChatUsageError:
        logger.warning("Chat verification error: %s, route: %s", user.user_id, change_chat_message.__name__)
        raise HTTPException(status_code=403, detail="Wrong chat or user ID")

