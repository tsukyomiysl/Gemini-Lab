from fastapi import APIRouter, Depends, HTTPException
from depends.session import get_session
from depends.token import get_user
from services.files import file_servicer
from errors.errors_file import NotFoundError
import logging

files_router = APIRouter(prefix="/files", tags=["file"])
logger = logging.getLogger(__name__)

@files_router.get("/{file_id}")
async def get_file_by_id(file_id : int , session = Depends(get_session), user = Depends(get_user) ):
    try:
        file = await file_servicer.get_file(session=session,file_id=file_id,user_id=user.user_id)
        return file
    except NotFoundError:
        logger.warning("File not found, route: %s", get_file_by_id.__name__)
        raise HTTPException(status_code=404, detail="Wrong user or file data")
