"""40C3 shift room decorations and shift plans, one plan class per module."""

from shifts.rooms import hall, located
from voc import RoomCatalog

from ..edition import Congress40C3


class Halls(RoomCatalog):
    """40C3 main lecture halls with 'Hall <Name> (<location>)' shift display names."""

    ACCESS = hall(Congress40C3.Stages.ACCESS)
    DISTRIBUTE = hall(Congress40C3.Stages.DISTRIBUTE)
    FORK = hall(Congress40C3.Stages.FORK)
    INSPECT = hall(Congress40C3.Stages.INSPECT)
    MODIFY = hall(Congress40C3.Stages.MODIFY)


class Stages(Halls):
    """All 40C3 VOC stages (main lecture halls + Sendezentrum Bühne) with shift display names."""

    SZB = located(Congress40C3.Stages.SZB)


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
