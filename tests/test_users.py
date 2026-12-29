import pytest

@pytest.mark.asyncio
async def test_user_login(client):
    creation_user = await client.post("/users", json={"user_name" : "user1", "user_password" : "12345asdf"})
    assert creation_user.status_code == 201
    assert creation_user.json()["user_name"] == "user1"
    login_user = await client.post("/users/login", json={"user_name" : "user1", "user_password" : "12345asdf"})
    assert login_user.status_code == 200
    token = login_user.json()["access_token"]
    user_info = await client.get("/users", headers={"Authorization" : f"Bearer {token}"})
    assert user_info.json()["requests_count"] == 0

    
@pytest.mark.asyncio
async def test_wrong_login(client):
    creation_user = await client.post("/users", json={"user_name" : "user1", "user_password" : "12345asdf"})
    assert creation_user.status_code == 201
    assert creation_user.json()["user_name"] == "user1"
    login_user = await client.post("/users/login", json={"user_name" : "user1", "user_password" : "unknownpassword1234567890"})
    assert login_user.status_code == 401