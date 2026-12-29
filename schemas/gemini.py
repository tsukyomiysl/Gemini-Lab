from dataclasses import dataclass, field
import uuid
@dataclass
class GeneratedMedia():
    file_bytes : bytes
    file_type : str
    file_name : uuid.UUID = field(default_factory=uuid.uuid4)

@dataclass
class EncodedMedia():
    data : str
    mime_type : str
    name : uuid.UUID = field(default_factory=uuid.uuid4)

@dataclass
class GeminiResult():
    text : str | None
    media : list[GeneratedMedia]
    

@dataclass
class EncodeMediaResult():
    text : str | None
    media : list[EncodedMedia]


@dataclass
class Answers():
    answer : GeminiResult
    encoded_answer : EncodeMediaResult