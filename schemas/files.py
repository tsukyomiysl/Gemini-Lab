from dataclasses import dataclass, field
import uuid
@dataclass
class ProcessedFile():
    file_bytes : bytes | None = None
    file_type : str | None = None
    file_name : str | None | uuid.UUID = field(default_factory=uuid.uuid4)

@dataclass
class FileToAdd():
    message_id : int 
    storage_path : str
    mime_type : str
    byte_size : int 
    original_name : str | None | uuid.UUID = field(default_factory=uuid.uuid4)