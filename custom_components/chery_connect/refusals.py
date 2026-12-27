"""Memory of the commands the manufacturer refuses on one car.

Some cars answer A00084 ("no vehicle control command permission") to a command that the
integration offers on every car: rear defrost and start charging on an Omoda 5 EV are refused
that way, and the official app does not offer them either. Sending such a command again gets
the same answer, and a script that sends several commands in a row fails on that one every
time. This module remembers the refusal, so that the entity can be shown as unavailable and
Home Assistant stops sending the command.

It is plain data and arithmetic, with no Home Assistant in it: the coordinator owns the
instance, feeds it and saves it.
"""
from __future__ import annotations

# The backend's "this function is not authorised on this car" answer. The only code remembered:
# every other refusal (busy, asleep, PIN, session) is about the moment, not about the car.
NOT_AUTHORISED_CODE = "A00084"

# How long a refusal is believed, in seconds (90 days). Permissions are assigned to the VIN by
# the manufacturer and can change, so the command is tried again once in a while.
REFUSAL_TTL_S = 90 * 24 * 3600


class RefusalMemory:
    """The commands one car has refused as not authorised, and when.

    It exists so that a refusal observed once is not asked for again at every launch. A record
    stops counting in two cases: it is older than `REFUSAL_TTL_S`, or it was made by another
    version of the integration, because a new version may reach the same function through a
    different request.

    Attributes:
        integration_version: Version of the integration running now, as in `manifest.json`.
            Records made by any other version are ignored. An empty string is a valid version
            and only matches records that also carry an empty string.
        records: Command key (as in the command catalogue, for example `defrost_lunotto`) to a
            dict with `at` (Unix time of the refusal, seconds) and `version` (the integration
            version that observed it).
    """

    def __init__(self, integration_version: str, records: dict | None = None) -> None:
        """Build the memory, optionally from what was saved.

        Args:
            integration_version: Version of the integration running now.
            records: What `as_dict` returned in a previous run, or None for an empty memory.
                Entries that are not well formed are dropped, never trusted.
        """
        self.integration_version = integration_version
        self.records: dict[str, dict] = {}
        for command_key, record in (records or {}).items():
            if isinstance(record, dict) and isinstance(record.get("at"), (int, float)):
                self.records[str(command_key)] = {"at": float(record["at"]), "version": str(record.get("version", ""))}

    def remember(self, command_key: str, now_s: float) -> None:
        """Record that the car refused this command as not authorised.

        Args:
            command_key: Key of the command in the catalogue.
            now_s: Current Unix time, in seconds.
        """
        self.records[command_key] = {"at": float(now_s), "version": self.integration_version}

    def forget(self, command_key: str) -> bool:
        """Drop the record of a command, because the car has just accepted it.

        Args:
            command_key: Key of the command in the catalogue.

        Returns:
            True when a record existed and was removed.
        """
        return self.records.pop(command_key, None) is not None

    def forget_all(self) -> int:
        """Drop every record, because the owner asked to try the refused functions again.

        Returns:
            How many records were removed.
        """
        removed_count = len(self.records)
        self.records.clear()
        return removed_count

    def is_refused(self, command_key: str, now_s: float) -> bool:
        """Tell whether a refusal of this command is on record and still believed.

        Args:
            command_key: Key of the command in the catalogue.
            now_s: Current Unix time, in seconds.

        Returns:
            True when the record exists, was made by this version and is younger than
            `REFUSAL_TTL_S`. False in every other case, an unknown command included: not
            knowing never disables a function.
        """
        record = self.records.get(command_key)
        if record is None or record["version"] != self.integration_version:
            return False
        return 0 <= now_s - record["at"] < REFUSAL_TTL_S

    def as_dict(self) -> dict:
        """Return the records in the form `__init__` accepts, for saving."""
        return {command_key: dict(record) for command_key, record in self.records.items()}
