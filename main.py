from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError
from routers.users import users_router
from routers.chats import chat_router
from routers.files import files_router
from errors.errors_file import InvalidApiKeyError,EmptyResponseError,LimitError,RequestBodyError
from google.genai.errors import ServerError
import logging

app = FastAPI(title="gemini app")
app.add_middleware(CORSMiddleware,allow_origins=["http://127.0.0.1:5500","http://localhost:5500"], allow_headers=["*"],allow_methods=["*"])
logging.basicConfig(level=logging.WARNING, filename="app.log",filemode="a",format="%(asctime)s %(levelname)s %(message)s %(name)s", force=True)
logger = logging.getLogger(__name__)

@app.exception_handler(OperationalError)
async def handle_operational_error(request: Request, exc: OperationalError):
    logger.critical("Database connection error", exc_info=exc)
    return JSONResponse(status_code= 503, content={"detail" : "Server is unavailable now"})

@app.exception_handler(InvalidApiKeyError)
async def handle_api_error(request: Request, exc: InvalidApiKeyError):
    return JSONResponse(status_code=500, content={"detail" : "Invalid Gemini API connection"})

@app.exception_handler(RequestBodyError)
async def handle_request_error(request: Request, exc: RequestBodyError ):
    return JSONResponse(status_code=500, content={"detail" : "Request format error"})

@app.exception_handler(EmptyResponseError)
async def handle_response_error(request: Request, exc:EmptyResponseError ):
    return JSONResponse(status_code=502, content={"detail" : "Empty model response"})

@app.exception_handler(LimitError)
async def handle_limit_error(request: Request, exc: LimitError ):
    return JSONResponse(status_code=429, content={"detail" : "Per-minute request limit exceeded"})

@app.exception_handler(ServerError)
async def handle_server_error(request: Request, exc: ServerError ):
    logger.warning("Gemini server error: %s", exc)
    return JSONResponse(status_code=502, content={"detail" : "Google server is unavailable now"})

@app.exception_handler(TimeoutError)
async def handle_time_error(request: Request, exc: TimeoutError):
    logger.error("Gemini timeout error")
    return JSONResponse(status_code=502, content={"detail" : "The Google server did not respond within the allotted time"})


@app.get("/health")
async def health_check():
    return {"status" : "ok"}

app.include_router(users_router)
app.include_router(chat_router)
app.include_router(files_router)