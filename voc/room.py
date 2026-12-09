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
    """Anything with a display name, e.g. locations.mhc.Floor ("B4 OG")."""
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

    @property
    def location_name(self) -> str | None:
        if self.location is None or isinstance(self.location, str):
            return self.location
        return self.location.name

    def json(self):
        return self.graphql()

    def graphql(self):
        return {
            'name': self.name,
            'guid': self.guid or gen_uuid(self.name),
            'description': self.description,
            # 'stream_id': room.stream,
            'slug': normalise_string(self.name.lower()),
            'meta': {'location': self.location_name},
        }

    # @name.setter
    def update_name(self, new_name: str, update_parent=True):
        if self._parent and update_parent:
            self._parent.rename_rooms({self.name: new_name})
    
        self.name = new_name
