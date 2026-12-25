from datetime import timedelta

from shifts.filters import EventFilter
from shifts.plans import EntryShiftPlan

from ..edition import Congress40C3
from . import Rooms


class Heralds(EntryShiftPlan):
    """Paired herald shifts on the five main stages with 45 min lead and 15 min lag."""

    congress = Congress40C3
    rooms = Rooms.Halls
    schedules_to_fit = (Congress40C3.VOC_SCHEDULE,)

    # Pair up to 2 consecutive talks with 45 min lead and 15 min lag.
    merge = 2
    lead = timedelta(minutes=45)
    lag = timedelta(minutes=15)

    # Excluded events (not staffed by Heralds) and solo talks (not merged into paired double slots).
    filters = (
        EventFilter("847358c2-6979-5a68-8a76-cb1bfee71ba7"),  # ignore: Day 2 Modify #3950: Junghacker:innentag Einführung
        EventFilter("2d1144c0-72fb-5c76-9711-604ea6650e47"),  # ignore: Day 3 Modify #3960: Azubi-Tag Einführung
        EventFilter.solo("67fc59ed-a487-5e7c-97bf-1a508a460e10"),  # single: Day 1 Access #2576: 40C3: Opening Ceremony
        EventFilter.solo("b9df98f9-8dd7-519a-a841-c69492bb3d10"),  # single: Day 1 Access #3519: The Deportation Project
        EventFilter.solo("5090089c-3499-5ff7-89cf-159714237f46"),  # single: Day 1 Fork #3935: The big lobby hack?
        EventFilter.solo("8863df59-00fa-5100-b463-307733c68490"),  # single: Day 2 Access #2580: CCC-Jahresrückblick
        EventFilter.solo("3c6c4df4-4440-5157-afa1-670e1860cc56"),  # single: Day 2 Fork #2578: Lightning Talks – Tag 2
        EventFilter.solo("233bd250-e2df-546b-ae38-6e259b5c2ba7"),  # single: Day 3 Access #2678: Russische Drohnen zerlegen für Anfänger
        EventFilter.solo("c379a770-223d-546c-a7f7-2e414f6a71a4"),  # single: Day 3 Distribute #3069: The EU Kids Act
        EventFilter.solo("bd51156f-be64-5243-9512-e6815c8938d4"),  # single: Day 3 Distribute #3140: BurnBack!
        EventFilter.solo("7f1a8b1b-2fa9-5043-b4be-e6cc7efb52cb"),  # single: Day 3 Fork #2579: Lightning Talks – Tag 3
        EventFilter.solo("d9a83535-ae20-5d7c-bef6-634fcabc78d6"),  # single: Day 3 Fork #4034: Ooops they did it again
        EventFilter.solo("551df1ac-e9e4-581a-bbd4-a2babcc32dbc"),  # single: Day 4 Access #3478: Denial, anger and bargaining
    )
