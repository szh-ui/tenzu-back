# -*- coding: utf-8 -*-
# Copyright (C) 2024-2025 BIRU
#
# This file is part of Tenzu.
#
# Tenzu is free software: you can redistribute it and/or modify it
# under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
#
# You can contact BIRU at ask@biru.sh

import json
import os
from pathlib import Path

import pytest

from commons import i18n
from system.services import get_available_languages_info


ENDPOINT = "/api/v1/system/languages"
SNAPSHOT_DIR_VAR = "TENZU_COURSEWORK_SNAPSHOT_DIR"


@pytest.fixture
def configure_languages(monkeypatch, settings):
    def configure(locales, default_code):
        monkeypatch.setattr(i18n, "get_locales", lambda: locales)
        settings.LANGUAGE_CODE = default_code
        get_available_languages_info.cache_clear()

    yield configure
    get_available_languages_info.cache_clear()


def save_snapshot(case, method, response, body):
    directory = os.environ.get(SNAPSHOT_DIR_VAR)
    if directory is None:
        return

    snapshot = {
        "request": {"method": method, "path": ENDPOINT},
        "response": {
            "status": response.status_code,
            "content_type": response.headers["Content-Type"],
            "allow": response.headers.get("Allow"),
            "body": body,
        },
    }
    with (Path(directory) / f"{case}.json").open("x", encoding="utf-8") as file:
        json.dump(snapshot, file, indent=2, ensure_ascii=False, sort_keys=True)
        file.write("\n")


async def test_list_languages_full_payload(async_client, configure_languages):
    configure_languages(
        [
            i18n.Locale("en-gb", "en", "British English", "Zulu", "Unused translation", False),
            i18n.Locale("ar", "ar", "Arabic", "العربية", "Unused translation", True),
            i18n.Locale("en-us", "en", "American English", "beta", "Unused translation", False),
            i18n.Locale("xx", "xx", "Synthetic language", "Local name", "Unused translation", False),
        ],
        "en-gb",
    )
    response = await async_client.get(ENDPOINT)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "data": [
            {
                "code": "en-us",
                "name": "beta",
                "englishName": "American English",
                "scriptType": "latin",
                "textDirection": "ltr",
                "isDefault": False,
            },
            {
                "code": "en-gb",
                "name": "Zulu",
                "englishName": "British English",
                "scriptType": "latin",
                "textDirection": "ltr",
                "isDefault": True,
            },
            {
                "code": "ar",
                "name": "العربية",
                "englishName": "Arabic",
                "scriptType": "arabic",
                "textDirection": "rtl",
                "isDefault": False,
            },
            {
                "code": "xx",
                "name": "Local name",
                "englishName": "Synthetic language",
                "scriptType": "other",
                "textDirection": "ltr",
                "isDefault": False,
            },
        ]
    }
    assert all(type(item["isDefault"]) is bool for item in body["data"])
    save_snapshot("list-languages", "GET", response, body)


async def test_list_languages_empty(async_client, configure_languages):
    configure_languages([], "en-us")
    response = await async_client.get(ENDPOINT)

    assert response.status_code == 200
    body = response.json()
    assert body == {"data": []}
    save_snapshot("no-languages", "GET", response, body)


async def test_list_languages_default_matches_full_code(async_client, configure_languages):
    configure_languages(
        [i18n.Locale("en-gb", "en", "British English", "English", "Unused translation", False)],
        "en-us",
    )
    response = await async_client.get(ENDPOINT)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "data": [
            {
                "code": "en-gb",
                "name": "English",
                "englishName": "British English",
                "scriptType": "latin",
                "textDirection": "ltr",
                "isDefault": False,
            }
        ]
    }
    assert body["data"][0]["isDefault"] is False
    save_snapshot("unmatched-default", "GET", response, body)


async def test_list_languages_other_script_groups(async_client, configure_languages):
    configure_languages(
        [
            i18n.Locale("ja", "ja", "Japanese", "Local name", "Unused translation", False),
            i18n.Locale("he", "he", "Hebrew", "Local name", "Unused translation", True),
            i18n.Locale("el", "el", "Greek", "Local name", "Unused translation", False),
            i18n.Locale("ru", "ru", "Russian", "Local name", "Unused translation", False),
        ],
        "en-us",
    )
    response = await async_client.get(ENDPOINT)

    assert response.status_code == 200
    body = response.json()
    expected_scripts = [
        ("ru", "Russian", "cyrillic", "ltr"),
        ("el", "Greek", "greek", "ltr"),
        ("he", "Hebrew", "hebrew", "rtl"),
        ("ja", "Japanese", "chinese_and_devs", "ltr"),
    ]
    assert body == {
        "data": [
            {
                "code": code,
                "name": "Local name",
                "englishName": english_name,
                "scriptType": script_type,
                "textDirection": direction,
                "isDefault": False,
            }
            for code, english_name, script_type, direction in expected_scripts
        ]
    }
    assert all(item["isDefault"] is False for item in body["data"])
    save_snapshot("other-scripts", "GET", response, body)


async def test_list_languages_rejects_post(async_client):
    response = await async_client.post(ENDPOINT, data={}, content_type="application/json")

    assert response.status_code == 405
    assert response.headers["Allow"] == "GET"
    assert response.content == b"Method not allowed"
    save_snapshot("unsupported-method", "POST", response, response.content.decode(response.charset))


def test_language_service_preserves_admin_choice_attributes(configure_languages):
    configure_languages(
        [
            i18n.Locale("en-us", "en", "American English", "English", "", False),
            i18n.Locale("en-gb", "en", "British English", "English", "", False),
        ],
        "en-us",
    )

    assert [(language.code, language.english_name) for language in get_available_languages_info()] == [
        ("en-us", "American English"),
        ("en-gb", "British English"),
    ]
