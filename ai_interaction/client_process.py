from ai_settings import get_gemini_client
from config import settings
from google.genai import types
from google.genai.errors import ClientError
from errors.errors_file import RequestBodyError, InvalidApiKeyError, LimitError
from ai_interaction.tools import parse_gemini_response, encode_response_media, build_contents
from schemas.gemini import Answers
import logging

logger = logging.getLogger(__name__)

class ModelTransmitter():
    async def send_request(self,messages) :
        try:
            async with get_gemini_client() as aclient:
                contents = await build_contents(messages=messages)
                model = settings.GEMINI_MODEL
                modalities = ["TEXT" ,"IMAGE"] if ("image" in model or "nano-banana" in model) else ["TEXT"]
                response = await aclient.models.generate_content(model=model, contents=contents, config=types.GenerateContentConfig(response_modalities=modalities, temperature=0.7))
                parsed_answer = parse_gemini_response(response)
                encoded_answer = encode_response_media(parsed_answer)
                return  Answers(answer=parsed_answer,encoded_answer=encoded_answer)
            
        except ClientError as error:
            if error.code == 400:
                logger.error("Gemini error code=%s model=%s: %s", error.code, model, error)
                raise RequestBodyError
            elif error.code == 401 or error.code == 403:
                logger.error("Gemini error code=%s model=%s: %s", error.code, model, error)
                raise InvalidApiKeyError
            elif error.code == 429:
                logger.warning("Gemini warning code=%s model=%s: %s", error.code, model, error)
                raise LimitError
            elif error.code == 500 or error.code == 503:
                raise 
            else:
                raise
        except TimeoutError:
            raise

gemini_agent = ModelTransmitter()