VALID = {"name": "Patas Felizes", "email": "Contato@Patas.org", "cause": "Proteção Animal", "city": "Osasco"}


def test_liveness_does_not_touch_db(client, repo):
    repo.ping_error = RuntimeError("db down")
    for path in ("/health", "/health/live"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert resp.get_json()["service"] == "ngo-service"


def test_readiness(client, repo):
    assert client.get("/health/ready").status_code == 200
    repo.ping_error = RuntimeError("db down")
    resp = client.get("/health/ready")
    assert resp.status_code == 503
    assert resp.get_json()["checks"]["database"] == "down"


def test_create_ngo_normalizes_fields(client):
    resp = client.post("/ngos", json={**VALID, "name": "  Patas Felizes  "})
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["id"] == 1
    assert body["name"] == "Patas Felizes"
    assert body["email"] == "contato@patas.org"


def test_create_ngo_duplicate_email_case_insensitive(client):
    assert client.post("/ngos", json=VALID).status_code == 201
    resp = client.post("/ngos", json={**VALID, "email": "CONTATO@patas.org"})
    assert resp.status_code == 409


def test_create_ngo_rejects_non_json(client):
    resp = client.post("/ngos", data="nada", content_type="text/plain")
    assert resp.status_code == 400
    resp = client.post("/ngos", data="{quebrado", content_type="application/json")
    assert resp.status_code == 400


def test_create_ngo_validation_errors(client):
    resp = client.post("/ngos", json={"name": "", "email": "invalido", "cause": 5, "city": "x" * 101})
    assert resp.status_code == 400
    fields = resp.get_json()["fields"]
    assert set(fields) == {"name", "email", "cause", "city"}


def test_create_ngo_rejects_json_array(client):
    resp = client.post("/ngos", json=[VALID])
    assert resp.status_code == 400


def test_internal_error_is_generic(client, repo):
    repo.fail_with = RuntimeError("senha=segredo")
    resp = client.post("/ngos", json=VALID)
    assert resp.status_code == 500
    assert "segredo" not in resp.get_data(as_text=True)
    assert resp.get_json() == {"error": "Erro interno"}


def test_list_ngos_pagination(client, repo):
    for i in range(5):
        client.post("/ngos", json={**VALID, "email": f"ong{i}@x.org"})
    resp = client.get("/ngos?limit=2&offset=1")
    assert resp.status_code == 200
    assert [n["id"] for n in resp.get_json()] == [4, 3]

    client.get("/ngos")
    assert repo.last_page == (50, 0)


def test_list_ngos_invalid_pagination(client):
    for query in ("limit=0", "limit=101", "limit=abc", "offset=-1"):
        assert client.get(f"/ngos?{query}").status_code == 400, query


def test_get_ngo(client):
    client.post("/ngos", json=VALID)
    assert client.get("/ngos/1").status_code == 200
    assert client.get("/ngos/99").status_code == 404


def test_unknown_route_and_method_return_json(client):
    resp = client.get("/nao-existe")
    assert resp.status_code == 404 and "error" in resp.get_json()
    resp = client.delete("/ngos")
    assert resp.status_code == 405 and "error" in resp.get_json()


def test_payload_too_large(client):
    resp = client.post("/ngos", data="x" * (65 * 1024), content_type="application/json")
    assert resp.status_code == 413
