from __future__ import annotations

import pytest

from custom_components.chery_connect.status_translation import translate_status


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("en-US", "duration 30′ is not supported by this vehicle → using 15′"),
        ("pl-PL", "czas trwania 30′ jest niedozwolony w tym pojeździe → używam 15′"),
        ("cs-CZ", "duration 30′ is not supported by this vehicle → using 15′"),
        ("de-DE", "duration 30′ is not supported by this vehicle → using 15′"),
    ],
)
def test_translates_status_while_preserving_dynamic_details(language, expected):
    source = "durata 30′ non ammessa da questa vettura → uso 15′"

    translated = translate_status(source, language)

    assert translated == expected


def test_leaves_italian_unchanged():
    source = "funzione non autorizzata su questa auto 🚫 (non è il PIN)"

    assert translate_status(source, "it-IT") == source
    assert translate_status(source, "it_IT") == source
