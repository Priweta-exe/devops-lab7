def test_list_users(client):
    url = "/api/v1/users/"
    assert client.get(url).json() == []
    users = []
    for name in ("Ivan", "Petr"):
        data = {"name": name, "age": 25, "male": True}
        response = client.post(url, json=data)
        assert response.status_code == 201
        users.append({"id": response.json(), **data})

    response = client.get(url)
    assert response.status_code == 200
    assert sorted(response.json(), key=lambda user: user["id"]) == users
