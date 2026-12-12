VALID = {"name": "Carla", "email": "Carla@Mail.com", "ngo_id": 1}


def test_liveness(client):
    for path in ("/health", "/health/live"):
        assert client.get(path).status_code == 200


def test_readiness_ok(client):
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.get_json()["checks"]["dynamodb"] == "up"


def test_readiness_when_table_missing(aws):
    from app import create_app
    from config import Config
    from repository import VolunteerRepository

    repo = VolunteerRepository("nao-existe", "us-east-1", "ngo_id-index", ping_cache_seconds=0)
    client = create_app(repository=repo, config=Config(table_name="nao-existe")).test_client()
    assert client.get("/health/ready").status_code == 503
    # liveness não depende do DynamoDB
    assert client.get("/health/live").status_code == 200


def test_register_volunteer(client):
    resp = client.post("/volunteers", json=VALID)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["email"] == "carla@mail.com"
    assert body["ngo_id"] == 1
    assert body["volunteer_id"]
    assert body["registered_at"].isdigit()


def test_register_accepts_numeric_string_ngo_id(client):
    resp = client.post("/volunteers", json={**VALID, "ngo_id": "7"})
    assert resp.status_code == 201
    assert resp.get_json()["ngo_id"] == 7


def test_duplicate_registration_is_conflict(client):
    assert client.post("/volunteers", json=VALID).status_code == 201
    resp = client.post("/volunteers", json={**VALID, "email": "CARLA@mail.com"})
    assert resp.status_code == 409
    # mesmo e-mail em outra ONG é permitido
    assert client.post("/volunteers", json={**VALID, "ngo_id": 2}).status_code == 201


def test_invalid_ngo_id_is_400_not_500(client):
    for bad in ("abc", -1, 0, True, None, 1.5, "1.5"):
        resp = client.post("/volunteers", json={**VALID, "ngo_id": bad})
        assert resp.status_code == 400, bad
        assert "ngo_id" in resp.get_json()["fields"]


def test_validation_errors(client):
    resp = client.post("/volunteers", json={"name": " ", "email": "x"})
    assert resp.status_code == 400
    assert set(resp.get_json()["fields"]) == {"name", "email", "ngo_id"}
    assert client.post("/volunteers", data="x", content_type="text/plain").status_code == 400
    assert client.post("/volunteers", json=[VALID]).status_code == 400


def test_list_by_ngo_uses_index_and_paginates(client):
    for i in range(5):
        client.post("/volunteers", json={**VALID, "email": f"v{i}@mail.com"})
    client.post("/volunteers", json={**VALID, "email": "outra@mail.com", "ngo_id": 2})

    seen = []
    token = None
    for _ in range(5):
        url = "/volunteers/1?limit=2" + (f"&page_token={token}" if token else "")
        resp = client.get(url)
        assert resp.status_code == 200
        seen += resp.get_json()
        token = resp.headers.get("X-Next-Page-Token")
        if not token:
            break
    assert len(seen) == 5
    assert {v["ngo_id"] for v in seen} == {1}
    assert all(isinstance(v["ngo_id"], int) for v in seen)


def test_list_empty_ngo(client):
    resp = client.get("/volunteers/999")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_list_invalid_params(client):
    assert client.get("/volunteers/1?limit=0").status_code == 400
    assert client.get("/volunteers/1?limit=abc").status_code == 400
    assert client.get("/volunteers/1?page_token=lixo!!").status_code == 400
    assert client.get("/volunteers/abc").status_code == 404


def test_page_token_from_other_ngo_is_rejected(client):
    for i in range(3):
        client.post("/volunteers", json={**VALID, "email": f"v{i}@mail.com"})
    token = client.get("/volunteers/1?limit=1").headers["X-Next-Page-Token"]
    assert client.get(f"/volunteers/2?page_token={token}").status_code == 400


def test_dynamodb_error_is_generic_500(client, repository, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("credenciais secretas")

    monkeypatch.setattr(repository.table, "put_item", boom)
    resp = client.post("/volunteers", json=VALID)
    assert resp.status_code == 500
    assert "secretas" not in resp.get_data(as_text=True)
