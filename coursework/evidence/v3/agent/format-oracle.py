import pytest

from commons.i18n import choices
from system import serializers, services


def test_scope_implementation():
    from system import language_scripts

    assert serializers.ScriptType is language_scripts.ScriptType
    assert serializers.get_script_type is language_scripts.get_script_type
    assert services.get_script_type is language_scripts.get_script_type
    assert services.LanguageSerializer is serializers.LanguageSerializer
    assert services.TextDirection is serializers.TextDirection
    assert language_scripts.get_script_type.__module__ == "system.language_scripts"
    assert language_scripts.ScriptType.__module__ == "system.language_scripts"


@pytest.mark.parametrize("group,expected", [
    ("LATIN_LANGS", "latin"), ("CYRILLIC_LANGS", "cyrillic"),
    ("GREEK_LANGS", "greek"), ("HEBREW_LANGS", "hebrew"),
    ("ARABIC_LANGS", "arabic"), ("CHINESE_AND_DEV_LANGS", "chinese_and_devs"),
])
def test_language_group(group, expected):
    for identifier in getattr(choices, group):
        assert serializers.get_script_type(identifier).value == expected
    assert serializers.get_script_type("fixture-unknown").value == "other"
