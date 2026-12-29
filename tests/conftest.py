import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from sqlalchemy.pool import NullPool
from depends.session import get_session
from base import Base
from main import app
from config import settings
from ai_interaction.client_process import gemini_agent
from schemas.gemini import Answers, GeminiResult, EncodeMediaResult
from errors.errors_file import LimitError

TEST_URL = settings.TEST_BASE_URL
test_engine = create_async_engine(TEST_URL,poolclass=NullPool)
test_session_factory = async_sessionmaker(test_engine,expire_on_commit=False)

async def get_test_session():
    async with test_session_factory() as session:
        yield session

@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as aclient:
        yield aclient

@pytest_asyncio.fixture(autouse=True)
async def repare_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    app.dependency_overrides[get_session] = get_test_session
    yield 
    app.dependency_overrides.clear()

@pytest_asyncio.fixture
async def auth(client):
    await client.post("/users", json={"user_name" : "test_user" , "user_password" : "qwerty123"})
    login = await client.post("/users/login" ,json={"user_name" : "test_user" , "user_password" : "qwerty123"} )
    token = login.json()["access_token"]
    return {"Authorization" : f"Bearer {token}"}

@pytest_asyncio.fixture
async def mock_gemini(monkeypatch):
    async def fake_send_request(messages):
        return Answers(answer=GeminiResult(text="Ответ 1", media=[]), encoded_answer=EncodeMediaResult(text="Ответ1", media=[]))

    monkeypatch.setattr(gemini_agent, "send_request", fake_send_request)

@pytest_asyncio.fixture
async def limit_error(monkeypatch):
    async def fake_limit_error(messages):
        raise LimitError
    monkeypatch.setattr(gemini_agent, "send_request", fake_limit_error)