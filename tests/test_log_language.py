"""The log is written in English whatever the language of Home Assistant.

The progress messages of a command are born in Italian, because Italian is the key the
translations of the interface are looked up by. The log is what owners attach to public issues,
and the people who read it there do not read Italian: the messages are turned into English at
the point where they are written to the log, while the sensors keep the owner's language.
"""
from __future__ import annotations

import logging


async def test_the_progress_of_a_command_is_logged_in_english(hass, integrazione_avviata, cloud, caplog):
    from custom_components.chery_connect.const import DOMAIN

    hass.config.language = "it"
    coordinator = hass.data[DOMAIN][integrazione_avviata.entry_id]

    with caplog.at_level(logging.INFO, logger="custom_components.chery_connect"):
        await coordinator.async_send_command("clima_on")

    command_lines = [record.getMessage() for record in caplog.records if record.getMessage().startswith("[cmd]")]
    assert any("Sending Climate control on" in line for line in command_lines), command_lines
    assert not any("invio" in line or "conio" in line for line in command_lines), command_lines
