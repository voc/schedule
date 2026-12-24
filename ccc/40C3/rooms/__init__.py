"""40C3 room catalogs: domain sub-catalogs and the full Rooms catalog."""

from .Assemblies import Assemblies
from .Crews import Crews
from .SoS import SoS
from .Stages import Halls, Stages
from .Workshop import Workshop


class Rooms(Stages, SoS, Workshop, Assemblies, Crews):
    """Full 40C3 room catalog combining Stages, SoS, Workshop, Assemblies, and Crews."""

    Halls = Halls
    Stages = Stages
    SoS = SoS
    Workshop = Workshop
    Assemblies = Assemblies
    Crews = Crews


__all__ = ["Assemblies", "Crews", "Halls", "Rooms", "SoS", "Stages", "Workshop"]
