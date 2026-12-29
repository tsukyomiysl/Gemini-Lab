from google import genai
from google.genai.types import HttpOptions
from config import settings
from contextlib import asynccontextmanager

#gimini settings 
gemini_aclient = genai.Client(api_key=settings.GEMINI_API_KEY, http_options=HttpOptions(timeout=settings.GEMINI_EXPECTATION_SECONDS * 1000)).aio


@asynccontextmanager
async def get_gemini_client():
    yield gemini_aclient
