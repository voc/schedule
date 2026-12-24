"""40C3 shift room decorations and shift plans, one plan class per module."""

from shifts.rooms import display
from voc import RoomCatalog

from ..edition import Congress40C3


class Halls(RoomCatalog):
    """40C3 main lecture halls with shift-schedule display names."""

    ACCESS = display(Congress40C3.Stages.ACCESS, "Hall Access (A4, GF)")
    DISTRIBUTE = display(Congress40C3.Stages.DISTRIBUTE, "Hall Distribute (B7, GF)")
    FORK = display(Congress40C3.Stages.FORK, "Hall Fork (B7, GF)")
    INSPECT = display(Congress40C3.Stages.INSPECT, "Hall Inspect (B4, 1F)")
    MODIFY = display(Congress40C3.Stages.MODIFY, "Hall Modify (A4, 3F)")


class Stages(Halls):
    """All 40C3 VOC stages (main lecture halls + Sendezentrum Bühne) with shift display names."""

    SZB = display(Congress40C3.Stages.SZB, "Sendezentrum Bühne (B4, 1F)")


class Crews(RoomCatalog):
    """40C3 crew rooms with shift-schedule display names."""

    B7_INFO_VOC = display(Congress40C3.Crews.B7_INFO_VOC, "C3VOC Helpdesk (B7, GF)")
    B7_B71_VOC = display(Congress40C3.Crews.B7_B71_VOC, "C3VOC Office (B7, 1F)")
    A4_PRSZ = display(Congress40C3.Crews.A4_PRSZ, "Speakers' Desk (A4 Annex, 2F)")
    E = Congress40C3.Crews.E


from .c3voc_av_support import C3VocAvSupport
from .c3voc_av_technician import C3VocAvTechnician
from .c3voc_backoffice import C3VocBackoffice
from .c3voc_buildup import C3VocBuildup
from .c3voc_helpdesk import C3VocHelpdesk
from .c3voc_lecture_recording import C3VocLectureRecording
from .c3voc_teardown import C3VocTeardown
from .hac_crowd_consulting import HacCrowdConsulting
from .heralds import Heralds
from .mentalists_speaker_support import MentalistsSpeakerSupport
from .saal_lecture_hall_nightwatch import SaalLectureHallNightwatch
from .sessions_av_support import SessionsAvSupport
from .shoc_office import ShocOffice
from .signal_remote_qa import SignalRemoteQa
from .stagemanagement import Stagemanagement

__all__ = [
    "Crews",
    "Halls",
    "Stages",
    "C3VocAvSupport",
    "C3VocAvTechnician",
    "C3VocBackoffice",
    "C3VocBuildup",
    "C3VocHelpdesk",
    "C3VocLectureRecording",
    "C3VocTeardown",
    "HacCrowdConsulting",
    "Heralds",
    "MentalistsSpeakerSupport",
    "SaalLectureHallNightwatch",
    "SessionsAvSupport",
    "ShocOffice",
    "SignalRemoteQa",
    "Stagemanagement",
]
