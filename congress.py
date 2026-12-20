from datetime import datetime
import sys
from typing import List
from voc import (
    GenericConference,
    PretalxConference,
    Schedule,
    Room
)
from voc.tools import ensure_folders_exist

from locations.mhc import MHC

class Congress:
    def __init__(self, nr, xc3, year) -> None:
        self.main_cfp = PretalxConference(
            # https://fahrplan.events.ccc.de/congress/2026/schedules/fahrplan.json
            url=f"https://cfp.cccv.de/{xc3}",
            data={
                "name": "fahrplan",
            },
            use_token=True,
        )
        self.voc = GenericConference(
            url=f"https://api.events.ccc.de/congress/{year}/schedule.json?room.tags=voc",
            data={
                "name": "fahrplan + Sendezentrum Bühne",
            },
        )
        self.hub = GenericConference(
            url=f"https://api.events.ccc.de/congress/{year}/schedule.json",
            data={
                "name": "hub",
            },
        )

        self.base_schedule = Schedule(
            conference={
                "url": f"https://events.ccc.de/congress/{year}/",
                "acronym": xc3,
                "title": f"{nr}th Chaos Communication Congress",
                "start": f"{year}-12-27T09:30:00+00:00",
                "end": f"{year}-12-30T17:30:00+00:00",
                "daysCount": 4,
                "timeslot_duration": "00:10",
                "time_zone_name": "Europe/Berlin",
            },
            version=str(datetime.now().strftime("%Y-%m-%d %H:%M")),
        )

        self.sendezentrum = PretalxConference(
            url=f"https://pretalx.c3voc.de/{xc3}-sendezentrum",
            data={
                "name": "sendezentrum",
            },
        )
        self.music = PretalxConference(
            url=f"https://cfp.cccv.de/{xc3}-chaos-computer-music-club",
            data={
                "name": "music",
            },
            use_token=True,
        )
        self.punk = PretalxConference(
            url=f"https://cfp.cccv.de/{xc3}-call-for-punk",
            data={
                "name": "punk",
            },
            use_token=True,
        )

        self.subconferences: List[GenericConference] = [
            self.music,
            self.punk,
        ]

        self.loaded_schedules = {}

        self.targets = [
            "filesystem",
            "c3data",
            # "voctoimport",
            # "rc3hub"
        ]

        # this list/map is required to sort the events in the schedule.xml in the correct way
        # other rooms/assemblies are added at the end on demand.
        self.rooms = {}
        self.channels = {}

        global output_dir, secondary_output_dir, local
        output_dir = "/srv/www/" + xc3
        secondary_output_dir = "./" + xc3
        if len(sys.argv) == 2:
            output_dir = sys.argv[1]

        local = ensure_folders_exist(output_dir, secondary_output_dir)


class Congress_HMC(Congress):
    # Room mapping for 40C3, see https://c3voc.de/wiki/events:40c3:start#raum-mapping
    class Stages:
        ACCESS     = Room(location=MHC.A4["EG"],   name='access',     guid='1f2ddfbc-7e8c-5af7-b018-ccdac5b7f5c2', char='A', stream='s1', capacity=2992)
        DISTRIBUTE = Room(location=MHC.B7["EG"],   name='distribute', guid='b36c394a-f75a-5c20-9f04-790d25d8144e', char='D', stream='s2', capacity=2000)
        FORK       = Room(location=MHC.B7["EG"],   name='fork',       guid='fa2ed1b0-f982-59b5-88c5-34f18bfca97d', char='F', stream='s3', capacity=1500)
        INSPECT    = Room(location=MHC.B4["OG"],   name='inspect',    guid='ccbea4db-856e-5f8f-9b2a-3876a6614009', char='I', stream='s4', capacity=745)
        MODIFY     = MHC.Conference.CHICAGO.use(   name='modify',                                                  char='M', stream='s5')
        SZB        = Room(location=MHC.B4["OG"],   name='Sendezentrum Bühne', guid='5c5eabea-d2b4-515a-8df6-d10b05f70b88', char='S', stream='s6', capacity=70)

    class SoS:
        SHANGHAI   = MHC.Conference.SHANGHAI.use(     name='SoS Shanghai',      capacity=58)
        PETERSBURG = MHC.Conference.ST_PETERSBURG.use(name='SoS Petersburg',    capacity=58)
        PRAG       = MHC.Conference.PRAG.use(         name='SoS Prag',          capacity=84)
        A1a        = Room(location=MHC.A1["EG"],      name='SoS Workshop A1.a', capacity=48, guid='51ca6c4d-f56a-4927-b25c-d5da5ace6f63')
        A1b        = Room(location=MHC.A1["EG"],      name='SoS Lecture A1.b',  capacity=98, guid='51ca6c4d-f56a-4927-b25c-d5da5ace6f64')

    # see saal coordination xls
    class Rooms:
        VO         = Room(location=MHC.B7["ZG"], name='B7.1',        description='C3VOC Office', guid='a5b0b1c5-2872-48ee-a7ef-80252af0f76c', char='VO')
        VHD        = Room(location=MHC.B7["EG"], name='Information', description='C3VOC Hel(l|p)desk', guid='a5b0b1c5-2872-48ee-a7ef-80252af0f76b', char='VHD')
        # hub room of the Spätverkauf assembly, as in the merged schedule
        SPAETI     = Room(name='Späti x Komona',                                                 guid='82590838-31c9-4dd4-bf3b-35a01aea09a9')
        # merch team backoffice, room and guid as in 40C3_Räume (Halle A1, EG)
        FOC        = Room(location=MHC.A1["EG"], name='Backoffice Merch (FOC)',                  guid='47a657d1-62eb-5eba-acab-8b9cba8d8056', char='FOC')
        E          = Room(name='Everywhere',                                                     guid='7abcfbfd-4b2f-4fc4-8e6c-6ff854d4936f', char='∀')
