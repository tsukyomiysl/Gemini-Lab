from files.agent import handle_agent
from fastapi import UploadFile
from errors.errors_file import FileTypeError, FileSizeError,FilesSaveError,NotFoundError
from models.tables import Files
import logging
import uuid
from files.settings import f_settings
from repos.files import file_agent
from schemas.files import ProcessedFile, FileToAdd
from fastapi.responses import FileResponse 
from schemas.gemini import GeneratedMedia
from pathlib import Path

logger = logging.getLogger(__name__)

class FileServicer():
    async def handle_file(self, files : list[UploadFile] | None) -> list[ProcessedFile] | None:
        try:
            is_type_valid = handle_agent.check_type(files=files)
        except FileTypeError:
            raise
        if is_type_valid is None:
            return None
        else:
            try:
                processed_files = await handle_agent.check_size(files=files)
                return processed_files
            except FileSizeError:
                raise
            

    async def write_files(self, session, message_id: int, files: list[ProcessedFile ] | list[GeneratedMedia] | None) -> list[Files] | None:
        if not files or len(files) == 0:
            return None
        else:
            files_to_add =[]
            for file in files:
                if file is not None and file.file_bytes and file.file_type and len(file.file_bytes) > 0 :
                    ext = f_settings.EXT[file.file_type]
                    file_path = f_settings.UPLOAD_DIR / f"{uuid.uuid4()}{ext}"
                    file_path.write_bytes(file.file_bytes)
                    files_to_add.append(FileToAdd(message_id=message_id, original_name=str(file.file_name) if file.file_name else None,byte_size=len(file.file_bytes),mime_type=file.file_type,storage_path=str(file_path) ))
            if not files_to_add:
                return None
        try:
            async with session.begin():
                inserted_files = await file_agent.add_files(session=session, file_data=files_to_add)
                if not inserted_files:
                    raise FilesSaveError
        except Exception as error:
            logger.error(error)
            for file in files_to_add:
                Path(file.storage_path).unlink(missing_ok=True)
            raise
        return inserted_files

    async def get_file(self, session , file_id : int, user_id: uuid.UUID) -> FileResponse:
            file = await file_agent.get_file(session=session,file_id=file_id,user_id=user_id)
            if not file:
                raise NotFoundError
            return FileResponse(filename=file.original_name, path=file.storage_path, media_type=file.mime_type)

file_servicer = FileServicer()
