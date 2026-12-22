"""40C3 shift plans, one plan class per module."""

from .c3voc_av_operations import C3VocAvOperations
from .c3voc_av_support import C3VocAvSupport
from .c3voc_buildup import C3VocBuildup
from .c3voc_helpdesk import C3VocHelpdesk
from .c3voc_lecture_recording import C3VocLectureRecording
from .c3voc_teardown import C3VocTeardown
from .hac_crowd_consulting import HacCrowdConsulting
from .mentalists_speaker_support import MentalistsSpeakerSupport
from .saal_lecture_hall_nightwatch import SaalLectureHallNightwatch
from .sessions_av_support import SessionsAvSupport
from .shoc_herald import ShocHerald
from .shoc_office import ShocOffice
from .shoc_stagemanagement import ShocStagemanagement
from .signal_remote_qa import SignalRemoteQa

__all__ = [
    "C3VocAvOperations",
    "C3VocAvSupport",
    "C3VocBuildup",
    "C3VocHelpdesk",
    "C3VocLectureRecording",
    "C3VocTeardown",
    "HacCrowdConsulting",
    "MentalistsSpeakerSupport",
    "SaalLectureHallNightwatch",
    "SessionsAvSupport",
    "ShocHerald",
    "ShocOffice",
    "ShocStagemanagement",
    "SignalRemoteQa",
]
