import pytest
from config import Config, ConfigError
from repository import InvalidPageTokenError, decode_page_token, encode_page_token, volunteer_id_for


def test_volunteer_id_is_deterministic_and_case_insensitive():
    assert volunteer_id_for(1, "A@b.com") == volunteer_id_for(1, "a@B.COM")
    assert volunteer_id_for(1, "a@b.com") != volunteer_id_for(2, "a@b.com")


def test_page_token_roundtrip():
    key = {"volunteer_id": "x", "ngo_id": 3}
    assert decode_page_token(encode_page_token(key)) == key
    assert encode_page_token(None) is None
    assert decode_page_token(None) is None


@pytest.mark.parametrize("token", ["@@@", "bnVsbA==", "eyJhIjoxfQ=="])  # inválido, null, {"a":1}
def test_invalid_page_tokens(token):
    with pytest.raises(InvalidPageTokenError):
        decode_page_token(token)


def test_config(monkeypatch):
    monkeypatch.setenv("AWS_DYNAMODB_TABLE", "T")
    monkeypatch.delenv("PORT", raising=False)
    cfg = Config.from_env()
    assert cfg.port == 8083 and cfg.ngo_index == "ngo_id-index"
    monkeypatch.setenv("PORT", "x")
    with pytest.raises(ConfigError):
        Config.from_env()
    monkeypatch.setenv("AWS_DYNAMODB_TABLE", "")
    with pytest.raises(ConfigError):
        Config.from_env()
