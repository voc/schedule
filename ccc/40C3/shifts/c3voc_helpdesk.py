from . import Rooms
from .c3voc_backoffice import C3VocBackoffice


class C3VocHelpdesk(C3VocBackoffice):
    """3-hour C3VOC helpdesk shifts in C3VOC Helpdesk (B7, GF), matching VOC Backoffice."""

    identifier = "VOC Helpdesk"
    rooms = [Rooms.B7_INFO_VOC]
