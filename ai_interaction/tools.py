from schemas.gemini import GeneratedMedia, GeminiResult, EncodeMediaResult,EncodedMedia
from errors.errors_file import EmptyResponseError
from google.genai import types
import base64
from google.genai.types import Part
from schemas.chats import OutMessage
from pathlib import Path

def parse_gemini_response(response):
    texts:list[str] = []
    media: list[GeneratedMedia] = []
    if not response.parts:
        raise EmptyResponseError
    for part in response.parts:
        if part.text is not None:
            texts.append(part.text)
        if part.inline_data is not None:
            media.append(GeneratedMedia(file_bytes=part.inline_data.data,
            file_type=part.inline_data.mime_type))
    full_text = "".join(texts).strip() or None
    if not full_text and  not media:
        raise EmptyResponseError
    return GeminiResult(text=full_text
        ,media=media, )

def encode_response_media(answer_data):
    if answer_data is not None:
        media = []
        text = answer_data.text
        for item in answer_data.media:
            mime_type = item.file_type
            data = base64.b64encode(item.file_bytes).decode("ascii")
            media.append(EncodedMedia(data=data,mime_type=mime_type))
        return EncodeMediaResult(media=media,text=text)
    else:
        raise EmptyResponseError

async def build_contents(messages : list[OutMessage]):
    contents = []
    for message in messages:
        parts = []
        if message.text:
            parts.append(Part.from_text(text=message.text))
        for file in message.files:
            file_bytes = Path(file.storage_path).read_bytes()
            parts.append(Part.from_bytes(data=file_bytes,mime_type=file.mime_type))
        contents.append(types.Content(role=message.role, parts=parts))
    return contents

