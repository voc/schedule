"""Declarative room display decorators for shift plans."""

from voc import Room
from voc.tools import gen_uuid


def display(room: Room, name: str, *, keep_guid: bool = True) -> Room:
    """Return `room` with `name` as its exported display name.

    The canonical room identity is unchanged. By default the displayed room
    keeps the canonical GUID; otherwise it becomes a deterministic virtual room
    backed by `room`'s schedule.
    """
    if not keep_guid:
        return virtual(room, name)
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Room display name must not be empty")
    return room.use(display_name=name, display_guid=None)


def virtual(room: Room, name: str, *, guid: str | None = None) -> Room:
    """Return a virtual room backed by `room`'s schedule with its own deterministic identity.

    Source event lookup still matches `room`'s canonical GUID/name, while generated
    shifts and exported schedules rewrite the room to `name` with deterministic UUIDv5
    `gen_uuid(f"{room.uid}:{name}")` (or explicit `guid`).
    """
    if not isinstance(room, Room) or not (room.guid or room.name):
        raise ValueError("Virtual room needs a source Room with a GUID or name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Virtual room name must not be empty")
    if guid is not None and (not isinstance(guid, str) or not guid.strip()):
        raise ValueError("Virtual room GUID must not be empty")
    target_guid = gen_uuid(f"{room.uid}:{name}") if guid is None else guid
    if target_guid == room.uid:
        raise ValueError("Virtual room GUID must differ from source room GUID")
    return room.use(display_name=name, display_guid=target_guid)


def located(room: Room) -> Room:
    """Return `room` with display name '<name> (<location>)'."""
    if not room.name or not room.name.strip():
        raise ValueError("A located room needs a name")
    label = f"{room.name} ({room.location_name})" if room.location_name else room.name
    return display(room, label)


def hall(room: Room) -> Room:
    """Return `room` with default stage display name 'Hall <Title-cased name> (<location>)'."""
    if not room.name or not room.name.strip():
        raise ValueError("A hall room needs a name")
    titled = " ".join(word[:1].upper() + word[1:] for word in room.name.split())
    label = f"Hall {titled} ({room.location_name})" if room.location_name else f"Hall {titled}"
    return display(room, label)


__all__ = ["display", "hall", "located", "virtual"]
