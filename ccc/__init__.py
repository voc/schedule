"""Congress edition models, room catalogs, and discovery.

Each Congress edition lives in `ccc/<ACRONYM>/` and declares:

    edition.py     Congress<ACRONYM>(Congress) with NUMBER, ACRONYM, YEAR, VENUE, and room bindings
    rooms/         Edition room catalogs (Stages, SoS, Workshop, Assemblies, Crews, and full Rooms)
    shifts/        Concrete ShiftPlan subclasses discovered via ShiftPlan.load_plans("<ACRONYM>")

Use Congress.load_congress("<ACRONYM>") / load_congress("<ACRONYM>") or load_congresses() to
look up editions dynamically, or import edition classes such as Congress40C3 directly.
"""

from .base import Congress

load_congress = Congress.load_congress
load_congresses = Congress.load_congresses

_EDITIONS = load_congresses()
Congress40C3 = _EDITIONS["40C3"]

__all__ = [
    "Congress",
    "Congress40C3",
    "load_congress",
    "load_congresses",
]

for _edition in _EDITIONS.values():
    globals()[_edition.__name__] = _edition
    if _edition.__name__ not in __all__:
        __all__.append(_edition.__name__)
