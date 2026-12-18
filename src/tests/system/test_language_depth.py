from pathlib import Path

import pytest
import yaml

from commons import i18n
from system.services import get_available_languages_info as languages

RULES = Path(__file__).resolve().parents[3] / "docs/agent/api/contracts.yaml"
LANG = yaml.safe_load(RULES.read_text())["languages"]


@pytest.mark.django_db
async def test_yaml_payload(async_client):
    response = await async_client.get(LANG["path"])
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {LANG["envelope"]}
    rows = body[LANG["envelope"]]
    assert rows
    for row in rows:
        assert {key: type(value).__name__ for key, value in row.items()} == LANG["fields"]
    blocked = LANG["unsupported"]
    result = await async_client.generic(blocked["method"], LANG["path"])
    assert (result.status_code, result["Allow"]) == (blocked["status"], blocked["allow"])


def test_cache_and_read_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(i18n, "TRANSLATION_DIRECTORY", tmp_path)
    languages.cache_clear()
    i18n.get_locales.cache_clear()
    try:
        (tmp_path / "en_US").mkdir()
        with monkeypatch.context() as scoped:
            def fail(*args):
                raise OSError("locale read failed")

            scoped.setattr(i18n.translation, "get_language_info", fail)
            with pytest.raises(OSError, match="locale read failed"):
                languages()
        assert [item.code for item in languages()] == ["en-us"]
        (tmp_path / "fr_FR").mkdir()
        i18n.get_locales.cache_clear()
        assert [item.code for item in languages()] == ["en-us"]
        languages.cache_clear()
        assert {item.code for item in languages()} == {"en-us", "fr-fr"}
        (tmp_path / "es_ES").mkdir()
        languages.cache_clear()
        assert {item.code for item in languages()} == {"en-us", "fr-fr"}
    finally:
        languages.cache_clear()
        i18n.get_locales.cache_clear()
