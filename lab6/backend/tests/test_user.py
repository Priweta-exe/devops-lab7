import pytest

URL = "/api/v1/users"
USER = {"name": "Ivan Ivanov", "age": 23, "male": True}


@pytest.fixture
def user_id(client):
    response = client.post(URL + "/", json=USER)
    assert response.status_code == 201
    assert type(response.json()) is int
    return response.json()


def test_get_existing_user(client, user_id):
    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json() == {"id": user_id, **USER}


def test_get_missing_user(client):
    response = client.get(f"{URL}/-1")
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_create_user(client):
    response = client.post(URL + "/", json={"name": "Petr", "age": 20})
    assert response.status_code == 201
    user_id = response.json()
    assert type(user_id) is int
    assert client.get(f"{URL}/{user_id}").json() == {
        "id": user_id, "name": "Petr", "age": 20, "male": True
    }


def test_create_without_age(client):
    response = client.post(URL + "/", json={"name": "Petr"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "age"]


def test_update_user(client, user_id):
    url = f"{URL}/{user_id}"
    changes = {"name": "Anna", "male": False}
    response = client.put(url, json=changes)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(url).json() == {"id": user_id, **USER, **changes}


def test_delete_user(client, user_id):
    response = client.delete(URL, params={"user_id": user_id})
    assert response.status_code == 204
    assert client.get(f"{URL}/{user_id}").status_code == 404
