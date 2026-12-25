"""40C3 shift room decorations and shift plans, one plan class per module."""

from ..edition import Congress40C3

Rooms = Congress40C3.Rooms.use(
    ACCESS="Hall Access (A4, GF)",
    DISTRIBUTE="Hall Distribute (B7, GF)",
    FORK="Hall Fork (B7, GF)",
    INSPECT="Hall Inspect (B4, 1F)",
    MODIFY="Hall Modify (A4, 3F)",
    SZB="Sendezentrum Bühne (B4, 1F)",
    B7_INFO_VOC="C3VOC Helpdesk (B7, GF)",
    B7_B71_VOC="C3VOC Office (B7, 1F)",
)


from .c3voc_av_support import C3VocAvSupport
from .c3voc_av_technician import C3VocAvTechnician
from .c3voc_backoffice import C3VocBackoffice
from .c3voc_buildup import C3VocBuildup
from .c3voc_helpdesk import C3VocHelpdesk
from .c3voc_lecture_recording_camera import C3VocLectureRecordingCamera
from .c3voc_lecture_recording_video import C3VocLectureRecordingVideo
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
    "Rooms",
    "C3VocAvSupport",
    "C3VocAvTechnician",
    "C3VocBackoffice",
    "C3VocBuildup",
    "C3VocHelpdesk",
    "C3VocLectureRecordingCamera",
    "C3VocLectureRecordingVideo",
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
