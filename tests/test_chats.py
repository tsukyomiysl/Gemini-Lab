import pytest
from errors.errors_file import LimitError
from ai_interaction.client_process import gemini_agent

@pytest.mark.asyncio
async def test_create_and_get_chat(client, auth):
    json={"title" : "потужный чат тцк 2026"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    assert new_chat.status_code == 201
    assert new_chat.json()["title"] == json["title"]
    geted_chats = await client.get(f"/chats/{new_chat.json()["chat_id"]}/messages", headers=auth)
    assert geted_chats.status_code == 200

@pytest.mark.asyncio
async def test_error_create_and_get_chat(client, auth):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    assert new_chat.status_code == 201
    assert new_chat.json()["title"] == json["title"]
    error_geted_chats = await client.get(f"/chats/2/messages", headers=auth)
    assert error_geted_chats.status_code == 404

@pytest.mark.asyncio
async def test_send_request(client, auth, mock_gemini):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_picture.jpg", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "image/jpeg"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    assert answer.status_code == 200, answer.text
    body = answer.json()
    assert body["chat_id"] == chat_id
    assert body["model_answer"]["text"] == "Ответ1"

@pytest.mark.asyncio
async def test_limit_error_request(client , auth , limit_error):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_picture.jpg", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "image/jpeg"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    assert answer.status_code == 429, answer.text

@pytest.mark.asyncio
async def test_empty_request(client , auth):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=None,data=None, headers=auth)
    assert answer.status_code == 422, answer.text

@pytest.mark.asyncio
async def test_unknown_user_request(client , auth):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    answer = await client.post(f"/chats/messages?chat_id={2}", files=None,data={"text":"Hello"}, headers=auth)
    assert answer.status_code == 403, answer.text


@pytest.mark.asyncio
async def test_file_error_type_request(client , auth ):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_text.txt", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "text/plain"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    assert answer.status_code == 422, answer.text

@pytest.mark.asyncio
async def test_patch_message(client, auth, mock_gemini):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_picture.jpg", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "image/jpeg"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    body = answer.json()
    assert answer.status_code == 200, answer.text
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=None,data={"text":"text2"}, headers=auth)
    patched_messages_asnwer = await client.patch(f"/chats/messages/{body["user_message_id"]}", json={"chat_id" : chat_id, "new_text" : "тцк азов сталь"}, headers=auth )
    assert patched_messages_asnwer.status_code == 200
    message_count = await client.get(f"/chats/{chat_id}/messages", headers=auth)
    assert len(message_count.json()) == 2

@pytest.mark.asyncio
async def test_empty_patch_message(client, auth, mock_gemini):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=None,data={"text":"Message1"}, headers=auth)
    assert answer.status_code == 200, answer.text
    body = answer.json()
    patched_messages_asnwer = await client.patch(f"/chats/messages/{body["user_message_id"]}", json={"chat_id" : chat_id, "new_text" : None}, headers=auth )
    assert patched_messages_asnwer.status_code == 422

@pytest.mark.asyncio
async def test_delete_chat(client , auth, mock_gemini):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=None,data={"text":"Message1"}, headers=auth)
    assert answer.status_code == 200, answer.text
    deleted_chat = await client.delete(f"/chats/{chat_id}", headers=auth)
    assert deleted_chat.status_code == 204
    gotten_chat = await client.get(f"/chats/{chat_id}", headers=auth)
    assert gotten_chat.status_code == 404


@pytest.mark.asyncio
async def test_file_getting(client, auth, mock_gemini):
    creation_user = await client.post("/users", json={"user_name" : "user1", "user_password" : "12345asdf"})
    assert creation_user.status_code == 201
    assert creation_user.json()["user_name"] == "user1"
    login_user = await client.post("/users/login", json={"user_name" : "user1", "user_password" : "12345asdf"})
    assert login_user.status_code == 200
    token = login_user.json()["access_token"]
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_picture.jpg", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "image/jpeg"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    assert answer.status_code == 200, answer.text
    user1_getting = await client.get("/files/1", headers = auth)
    assert user1_getting.status_code == 200
    user2_getting = await client.get("/files/1", headers={"Authorization" : f"Bearer {token}"})
    assert user2_getting.status_code == 404

@pytest.mark.asyncio
async def test_limit_error_rollback(client , auth , mock_gemini, monkeypatch):
    json={"title" : "new chat"}
    new_chat = await client.post("/chats", json=json, headers=auth)
    chat_id = new_chat.json()["chat_id"]
    with open("tests/test_picture.jpg", "rb") as file:
        files_data=[("files", ("test_photo", file.read(), "image/jpeg"))]
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=files_data,data={"text":"Discribe photo"}, headers=auth)
    body = answer.json()
    assert answer.status_code == 200, answer.text
    answer = await client.post(f"/chats/messages?chat_id={chat_id}", files=None,data={"text":"text2"}, headers=auth)
    async def fake_fail(messages):
        raise LimitError
    monkeypatch.setattr(gemini_agent, "send_request", fake_fail)
    fail_patched =await client.patch(f"/chats/messages/{body["user_message_id"]}", json={"chat_id" : chat_id, "new_text" : "тцк азов сталь"}, headers=auth )
    assert fail_patched.status_code == 429
    message_count = await client.get(f"/chats/{chat_id}/messages", headers=auth)
    assert len(message_count.json()) == 4
