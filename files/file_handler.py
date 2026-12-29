from files.settings import f_settings
from fastapi import UploadFile
from errors.errors_file import FileSizeError,FileTypeError
from schemas.files import ProcessedFile
class FileHandler():
    def check_type(self, files : list[UploadFile] | None ):
        if files is None:
            return None
        else:
            for file in files:
                if file is not None:
                    if file.content_type not in f_settings.ALLOWED_TYPES:
                        raise FileTypeError
            return True
                    
    async def check_size(self, files : list[UploadFile] | None):
        if files is None:
            return None
        read_files: list[ProcessedFile] = []
        total_size = 0
        for file in files: 
            buffer = bytearray()
            while chunk := await file.read(f_settings.CHUNK_SIZE):
                total_size += len(chunk)
                if total_size > f_settings.ALLOWED_SIZE:
                    raise FileSizeError
                buffer.extend(chunk)
            read_files.append(ProcessedFile(file_bytes=bytes(buffer), file_type=file.content_type, file_name=file.filename))
        return read_files
