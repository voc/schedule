from collections.abc import Iterator, Sequence
from dataclasses import dataclass, fields, replace
from typing import Protocol, runtime_checkable

try:
    from voc.event import Schedule
    from voc.tools import gen_uuid, normalise_string
except:
    from event import Schedule
    from tools import gen_uuid, normalise_string

@runtime_checkable
class Location(Protocol):
    """Anything with a display name that can be used as a room location."""
    name: str


@dataclass
class Room:
    guid: str = None
    name: str = None
    char: str = None
    stream: str = None
    description: str = None
    capacity: int = None
    area: int | None = None  # m²
    location: str | Location | None = None  # plain string or a Location object
    parts: tuple['Room', ...] = ()  # rooms this one is combined from, see __add__
    display_name: str | None = None  # exported name in shift schedules; canonical identity is unchanged
    display_guid: str | None = None  # exported GUID when display_name does not keep the canonical GUID

    _parent: Schedule = None

    @classmethod
    def from_dict(cls, data: dict):
        assert isinstance(data, dict), 'Data must be a dictionary.'

        fieldSet = {f.name for f in fields(cls) if f.init}
        filteredData = {k: v for k, v in data.items() if k in fieldSet}

        return cls(**filteredData)

    def use(self, **changes) -> 'Room':
        """Copy of this room with some fields replaced, e.g. a venue room used as a stage:

            MODIFY = Conference.CHICAGO.use(name='modify', char='M', stream='s5')

        The original stays untouched; the copy is not attached to any schedule.
        """
        return replace(self, _parent=None, **changes)

    def displayed(self) -> 'Room':
        """Copy of this room with its display name and GUID applied for export."""
        if self.display_name is None:
            return self.use(guid=self.uid)
        return self.use(
            name=self.display_name,
            guid=self.display_guid or self.uid,
            display_name=None,
            display_guid=None,
        )

    @property
    def location_name(self) -> str | None:
        if self.location is None or isinstance(self.location, str):
            return self.location
        return self.location.name

    @property
    def uid(self) -> str:
        """guid of this room, or the one derived from its name as in json()"""
        return self.guid or gen_uuid(self.name)

    def json(self):
        return {
            'name': self.name,
            'guid': self.uid,
            'description': self.location_name or self.description,
            'slug': normalise_string(self.name.replace('.', '')).replace('_', '-'),
        }

    def graphql(self):
        return {
            'name': self.name,
            'guid': self.uid,
            'description': self.description,
            'stream_id': self.stream,
            'meta': {'location': self.location_name},
        }

    def __add__(self, other: 'Room') -> 'Room':
        """Combine divisible rooms, e.g. MARSEILLE_2_3 = MARSEILLE_2 + MARSEILLE_3.

        The result gets a stable guid derived from the guids of its parts, independent of
        order and grouping: (a + b) + c == a + (b + c) == c + b + a. Name ('Marseille 2+3'),
        area and capacity are combined too; use .use(name=…) to override them.
        """
        if not isinstance(other, Room):
            return NotImplemented
        parts = tuple({r.uid: r for r in (*(self.parts or (self,)), *(other.parts or (other,)))}.values())
        if len(parts) == 1:
            return parts[0]
        parts = tuple(sorted(parts, key=lambda r: r.name or ''))
        locations = {r.location for r in parts}

        def total(attr):
            values = [getattr(r, attr) for r in parts]
            return sum(values) if all(v is not None for v in values) else None

        return Room(
            guid=gen_uuid('+'.join(sorted(r.uid for r in parts))),
            name=self._combined_name(parts),
            capacity=total('capacity'),
            area=total('area'),
            location=locations.pop() if len(locations) == 1 else None,
            parts=parts,
        )

    def __radd__(self, other):
        # allows sum([a, b, c]), which starts with 0
        return self if other == 0 else NotImplemented

    @staticmethod
    def _combined_name(parts) -> str:
        # 'Marseille 2' + 'Marseille 3' -> 'Marseille 2+3', otherwise 'A + B'
        split = [(r.name or '').rsplit(' ', 1) for r in parts]
        if all(len(x) == 2 for x in split) and len({x[0] for x in split}) == 1:
            return f"{split[0][0]} {'+'.join(x[1] for x in split)}"
        return ' + '.join(r.name or '' for r in parts)

    # @name.setter
    def update_name(self, new_name: str, update_parent=True):
        if self._parent and update_parent:
            self._parent.rename_rooms({self.name: new_name})

        self.name = new_name


class RoomCatalogMeta(type):
    """Metaclass turning a Room namespace class into an ordered Sequence[Room]."""

    def __init__(cls, name: str, bases: tuple[type, ...], namespace: dict) -> None:
        super().__init__(name, bases, namespace)
        by_uid: dict[str, Room] = {}
        for room in cls._items():
            if not (room.guid or room.name):
                continue
            uid = room.display_guid or room.uid
            prev = by_uid.get(uid)
            if prev is not None and prev is not room:
                prev_label = prev.display_name or prev.name
                room_label = room.display_name or room.name
                raise ValueError(
                    f"{name} defines duplicate room GUID {uid!r} for {prev_label!r} and {room_label!r}"
                )
            by_uid[uid] = room

    def _items(cls) -> tuple[Room, ...]:
        seen: set[int] = set()
        rooms: list[Room] = []

        def collect(catalog: type) -> None:
            for base in catalog.__bases__:
                if isinstance(base, RoomCatalogMeta) and base is not RoomCatalog:
                    collect(base)
            for value in catalog.__dict__.values():
                if isinstance(value, Room) and id(value) not in seen:
                    seen.add(id(value))
                    rooms.append(value)

        collect(cls)
        return tuple(rooms)

    def __iter__(cls) -> Iterator[Room]:
        return iter(cls._items())

    def __len__(cls) -> int:
        return len(cls._items())

    def __getitem__(cls, index: int | slice) -> Room | tuple[Room, ...]:
        return cls._items()[index]

    def __contains__(cls, item: object) -> bool:
        return item in cls._items()

    def __bool__(cls) -> bool:
        return bool(cls._items())

    def index(cls, value: Room, start: int = 0, stop: int | None = None) -> int:
        items = cls._items()
        return items.index(value, start, len(items) if stop is None else stop)

    def count(cls, value: Room) -> int:
        return cls._items().count(value)


Sequence.register(RoomCatalogMeta)


class RoomCatalog(metaclass=RoomCatalogMeta):
    """Ordered, iterable namespace of Room definitions supporting attribute lookup and Sequence operations."""

    def __new__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} is a room catalog and cannot be instantiated")
