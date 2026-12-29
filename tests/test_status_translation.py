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
    assert (
        translate_status(source, "fr-FR")
        == "Function not authorized for this vehicle 🚫 (this is not the PIN)"
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Non in ricarica", "Nie ładuje się"),
        ("In ricarica", "Ładuje się"),
        ("In esecuzione", "W trakcie realizacji"),
        ("Collegata (ricarica rapida)", "Podłączone (szybkie ładowanie)"),
        ("Bloccata", "Zablokowany"),
        ("Sbloccata", "Odblokowany"),
        (
            "L'auto non si è accesa in tempo — riprova, o si aggiornerà al prossimo viaggio",
            "Samochód nie wybudził się na czas — spróbuj ponownie albo dane "
            "zaktualizują się podczas następnej jazdy",
        ),
    ],
)
def test_polish_entity_states_describe_status_not_an_action(source, expected):
    assert translate_status(source, "pl-PL") == expected


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        (
            "pl-PL",
            "Rozpocznij ładowanie: HTTP 200 A00084 — funkcja niedozwolona w tym "
            "pojeździe 🚫 (to nie PIN) · producent w ogóle nie zezwala na tę funkcję "
            "w tym pojeździe: żadne dostosowanie polecenia nie sprawi, że zostanie "
            "zaakceptowane",
        ),
        (
            "en-US",
            "Start charging: HTTP 200 A00084 — Function not authorized for this "
            "vehicle 🚫 (this is not the PIN) · The manufacturer does not allow this "
            "function on this vehicle: No adjustment to the command can make it "
            "succeed",
        ),
    ],
)
def test_explains_vehicle_permission_denial_without_suggesting_pin_or_command_changes(
        language, expected):
    source = (
        "Avvia ricarica: HTTP 200 A00084 — funzione non autorizzata su questa auto 🚫 "
        "(non è il PIN) · il costruttore non autorizza affatto questa funzione su "
        "questa auto: nessun adattamento può farla passare"
    )

    assert translate_status(source, language) == expected
