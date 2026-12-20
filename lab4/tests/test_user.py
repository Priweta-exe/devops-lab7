from fastapi.testclient import TestClient

from user_server.main import app

client = TestClient(app)

# Существующие в БД пользователи
users = [
    {
        'id': 1,
        'name': 'Ivan Ivanov',
        'email': 'i.i.ivanov@mail.com',
    },
    {
        'id': 2,
        'name': 'Petr Petrov',
        'email': 'p.p.petrov@mail.com',
    }
]

def test_get_existed_user():
    """Получение существующего пользователя"""
    response = client.get("/api/v1/user", params={'email': users[0]['email']})
    assert response.status_code == 200
    assert response.json() == users[0]

def test_get_unexisted_user():
    """Получение несуществующего пользователя"""
    response = client.get("/api/v1/user", params={'email': 'fake@mail.com'})
    assert response.status_code == 404

def test_create_user_with_valid_email():
    """Создание пользователя с уникальной почтой"""
    new_user = {
        "name": "Sergey Sergeev",
        "email": "s.sergeev@mail.com"
    }
    response = client.post("/api/v1/user", json=new_user)
    
    assert response.status_code == 201

    get_response = client.get("/api/v1/user", params={"email": new_user["email"]})
    assert get_response.status_code == 200
    assert get_response.json()["name"] == new_user["name"]

def test_create_user_with_exist_email():
    """Создание пользователя с почтой, которую использует другой пользователь"""
    duplicate_user = {
        "name": "Fake Name",
        "email": users[0]['email']
    }
    response = client.post("/api/v1/user", json=duplicate_user)
    
    assert response.status_code == 409

def test_update_user_name():
    """Изменение имени пользователя"""
    # Чтобы не сломать других пользователей, создадим временного
    temp_user = {"name": "Temp Name", "email": "temp@mail.com"}
    client.post("/api/v1/user", json=temp_user)
    
    update_data = {
        "name": "Updated Name",
        "email": "temp@mail.com"
    }
    response = client.patch("/api/v1/user", json=update_data)
    
    assert response.status_code == 200
    
    get_response = client.get("/api/v1/user", params={"email": "temp@mail.com"})
    assert get_response.json()["name"] == "Updated Name"

def test_delete_user():
    """Удаление пользователя"""
    # Создаем пользователя специально для удаления
    temp_user = {"name": "To Delete", "email": "delete_me@mail.com"}
    create_response = client.post("/api/v1/user", json=temp_user)
    
    response = client.delete("/api/v1/user", params={"email": temp_user["email"]})
    
    assert response.status_code == 204
    
    get_response = client.get("/api/v1/user", params={"email": temp_user["email"]})
    assert get_response.status_code == 404