import copy
import hashlib
import json
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any
from urllib.parse import urljoin, urlparse
from uuid import UUID

import dateutil.parser

from voc import tools

from .event import Event
from .logger import Logger
from .schedule import Schedule, ScheduleDay, ScheduleEncoder
from .schedulexml import ScheduleXML

log = Logger(__name__)

SCHEDULE2_VERSION = "beta-2"

# template for optimized attribute order
event_template = {
    "type": "OTHER",
    "guid": None,
    "start": None,
    "end": None,
    # 'room' is set in encode_event
    "title": None,
    "subtitle": None,
    "languages": None,
    # 'track' is optional in schema2 and only set when the event has one
    "abstract": None,
    "description": None,
    "image": None,
    "participants": [],
    "url": None,
}

# schema2#Event.type
EVENT_TYPES = {
    "TALK",
    "WORKSHOP",
    "HANDS-ON",
    "MEETING",
    "DISCUSSION",
    "CEREMONY",
    "PERFORMANCE",
    "CONCERT",
    "GAME",
    "LIGHTNING_TALK",
    "OTHER",
}

# schedule1 event types (frab, pretalx, ...) to schema2#Event.type, matched on the lowercased prefix
EVENT_TYPE_MAP = {
    "lightning": "LIGHTNING_TALK",
    "talk": "TALK",
    "lecture": "TALK",
    "vortrag": "TALK",
    "workshop": "WORKSHOP",
    "hands-on": "HANDS-ON",
    "meeting": "MEETING",
    "discussion": "DISCUSSION",
    "podium": "DISCUSSION",
    "panel": "DISCUSSION",
    "ceremony": "CEREMONY",
    "performance": "PERFORMANCE",
    "concert": "CONCERT",
    "game": "GAME",
}

# schema2#Reference.type
REFERENCE_TYPES = {
    "SLIDES",
    "PAPER",
    "WEB",
    "BLOG",
    "ARTICLE",
    "BOOK",
    "MEDIA",
    "RELATED",
    "FEEDBACK",
    "ORIGIN",
    "ACTIVITYPUB",
    "ATPROTO",
    "SCHEDULE",
    "VOLUNTEER",
    "SUPPORT",
    "LIVESTREAM",
    "VIDEO_STREAM",
    "AUDIO_STREAM",
    "INTERPRETATION",
}

# schema2#Reference types which require a mimeType
STREAM_REFERENCE_TYPES = {"VIDEO_STREAM", "AUDIO_STREAM"}

# schema2#Reference.relation
REFERENCE_RELATIONS = {"PREVIOUS", "NEXT", "PART_OF", "REPEAT", "RESPONSE", "INTERPRETATION"}

# schema2#Reference.mimeType (RFC 6838 media type, optionally with parameters)
MIME_TYPE_RE = re.compile(r"^[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+(\s*;.*)?$")

# schema2#Event.flags: UPPER_SNAKE_CASE
FLAG_RE = re.compile(r"^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$")


# schedule1 event types which become a schema2#MetaEvent of type BREAK, matched on the lowercased prefix
BREAK_TYPE_PREFIXES = ("break", "pause")

# schema2#Language (BCP47 language tag in canonical form)
LANGUAGE_RE = re.compile(r"^[a-z]{2,3}(-[A-Z][a-z]{3})?(-([A-Z]{2}|[0-9]{3}))?(-[A-Za-z0-9]{1,8})*$")

# schema2#Event.code and #Person.code, e.g. pretalx submission and speaker codes
SHORT_CODE_RE = re.compile(r"^[A-Z0-9]+$")


def is_break(value: str | None) -> bool:
    return bool(value) and value.lower().startswith(BREAK_TYPE_PREFIXES)


def language_tag(value: str) -> str:
    """Bring a BCP47 language tag into its canonical case: `PT_br` → `pt-BR`, `zh-hans` → `zh-Hans`."""
    lang, *subtags = value.strip().replace("_", "-").split("-")
    tag = [lang.lower()]
    for subtag in subtags:
        if len(subtag) == 4 and subtag.isalpha():
            tag.append(subtag.title())
        elif (len(subtag) == 2 and subtag.isalpha()) or (len(subtag) == 3 and subtag.isdigit()):
            tag.append(subtag.upper())
        else:
            tag.append(subtag)
    return "-".join(tag)


def languages(value: str | list | None) -> list[str] | None:
    """
    Map a schedule1 language (e.g. `en`, `pt-BR`, `de, en`) to schema2#Event.languages:
    a list of unique BCP47 tags, primary language first. Invalid entries are dropped.
    """
    if not value:
        return None
    items = value if isinstance(value, list) else re.split(r"[\s,;/]+", str(value))
    tags = []
    for item in items:
        if not item:
            continue
        tag = language_tag(str(item))
        if not LANGUAGE_RE.match(tag):
            log.debug(f"  dropping invalid language {item!r}")
        elif tag not in tags:
            tags.append(tag)
    return tags or None


def short_code(value) -> str | None:
    """Normalize a short code (pretalx submission/speaker code) to schema2#Event.code and #Person.code (upper case)."""
    if not value:
        return None
    code = str(value).upper()
    if SHORT_CODE_RE.match(code):
        return code
    log.debug(f"  dropping invalid short code {value!r}")
    return None


def event_type(value: str | None) -> str:
    """Map a schedule1 event type (free text) to schema2#Event.type."""
    if not value:
        return "OTHER"
    if value.upper() in EVENT_TYPES:
        return value.upper()
    value = value.lower()
    return next(
        (t for prefix, t in EVENT_TYPE_MAP.items() if value.startswith(prefix)), "OTHER"
    )


def reference_type(link_type: str | None) -> str:
    """Map a link type to schema2#Reference.type, unknown types fall back to RELATED."""
    if link_type and link_type.upper() in REFERENCE_TYPES:
        return link_type.upper()
    return "RELATED"


def reference_relation(value: str | None) -> str | None:
    """Normalize a valid schema2#Reference.relation, dropping unknown values."""
    if isinstance(value, str) and value:
        relation = value.upper()
        if relation in REFERENCE_RELATIONS:
            return relation
        log.debug(f"  dropping invalid reference relation {value!r}")
    elif value is not None:
        log.debug(f"  dropping invalid reference relation {value!r}")
    return None


def slugify(value: str) -> str:
    """
    Make a schema2#Slug (^[a-z0-9][a-z0-9_-]*[a-z0-9]$) out of an arbitrary string.
    Falls back to a stable hash when (nearly) nothing is left, e.g. for names without latin characters.
    """
    slug = str(value).lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        slug = slug.replace(a, b)
    slug = re.sub(r"[^a-z0-9_-]+", "-", slug).strip("-_")
    if len(slug) < 2:
        return hashlib.sha1(str(value).encode()).hexdigest()[:8]
    return slug


def flags(event: Event) -> list[str]:
    """schema2#Event.flags: keep valid flags of the event and map the schedule1 `do_not_record` field to DO_NOT_RECORD."""
    result = []
    for flag in event["flags"] or []:
        if not isinstance(flag, str) or not FLAG_RE.match(flag):
            log.debug(f"  dropping invalid flag {flag!r}")
        elif flag not in result:
            result.append(flag)
    if event["do_not_record"] is True and "DO_NOT_RECORD" not in result:
        result.append("DO_NOT_RECORD")
    return result


def meta(obj: dict) -> dict:
    """schema2#Meta: pass through an existing `meta` object, it is open by definition."""
    value = obj.get("meta")
    return {"meta": value} if isinstance(value, dict) and value else {}


class Schedule2Encoder(ScheduleEncoder):
    """
    Encode a (schedule1 modelled) Schedule as schedule2.
    As Schedule is a dict, json.dumps() serializes it directly without calling default(),
    so use Schedule2 or `json.dumps(Schedule2Encoder().transform(schedule), cls=Schedule2Encoder)`.
    """

    schedule: Schedule | None = None
    _persons: dict[str, dict]
    _tracks: list[dict] | None = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._persons = {}

    def base_url(self) -> str | None:
        """frab and pretalx put base_url next to conference, older exports inside it."""
        if not self.schedule:
            return None
        return self.schedule.get("base_url") or self.schedule.conference("base_url")

    def abs_url(self, url: str | None) -> str | None:
        """Resolve relative URLs (e.g. frab attachments `/system/...`) against base_url, as schema2 requires absolute URIs."""
        base = self.base_url()
        if url and base and not urlparse(url).scheme:
            return urljoin(base, url)
        return url

    def event_url(self, event: Event) -> str | None:
        """schema2#Event.url is required: fall back to the pretalx talk page, then the conference website."""
        if event["url"]:
            return self.abs_url(event["url"])
        base = self.base_url()
        code = short_code(event["code"])
        if base and code:
            url = urljoin(re.sub(r"schedule/?$", "", base), f"talk/{code}/")
        else:
            url = self.schedule.conference("url") if self.schedule else None
        log.warning(f"  event {event['guid'] or event['id']} has no url, using {url}")
        return url

    def date_time(self, value) -> str | None:
        """
        Format a schema2#DateTime: RFC 3339 with seconds and UTC offset.
        Naive values are interpreted in the conference time zone (or UTC if there is none), dates as midnight.
        """
        if value is None or value == "":
            return None
        if isinstance(value, str):
            value = dateutil.parser.parse(value)
        elif isinstance(value, date) and not isinstance(value, datetime):
            value = datetime(value.year, value.month, value.day)
        if value.tzinfo is None or value.utcoffset() is None:
            if self.schedule and self.schedule.conference("time_zone_name"):
                value = self.schedule.localize(value)
            else:
                log.warning(f"  {value} has no UTC offset and there is no conference time zone, assuming UTC")
                value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()

    def track_slug(self, name: str) -> str:
        """Reference the slug of the conference track (which may be explicitly set), not the slugified name."""
        track = next((t for t in self._tracks or [] if t["name"] == name), None)
        return track["slug"] if track else slugify(name)

    def encode_event(self, event: Event):
        if is_break(event['type']):
            return self.encode_meta_event(event)

        location = event['location']
        if not event['room'] and not location:
            log.warning(f"  event {event['guid'] or event['id']} has neither room nor location")

        # fmt: off
        return {
            **event_template,
            'type': event_type(event['type']),
            'guid': event['guid'] or tools.gen_uuid(event['id']),
            **({'code': code} if (code := short_code(event['code'])) else {}),
            'start': self.date_time(event.start),
            'end': self.date_time(event.end),
            **({'room': self.room_reference(event['room'])} if event['room'] else {}),
            **({'location': location if isinstance(location, dict) else {'name': str(location)}} if location and not event['room'] else {}),
            **({'slug': slugify(event['slug'])} if event['slug'] else {}),
            'url': self.event_url(event),
            'title': event['title'],
            'subtitle': event['subtitle'] or None,
            'languages': languages(event['language']),
            **({'interpretations': i} if (i := languages(event['interpretations'])) else {}),
            **({'track': {'slug': self.track_slug(event['track'])}} if event['track'] else {}),
            'abstract': event['abstract'],
            'description': event['description'],
            'image': {'url': self.abs_url(event['logo'])} if event['logo'] else None,
            'participants': self.collect_participants(event),
            'links': self.collect_links(event),
            'attachments': [self.encode_attachment(a) for a in event['attachments'] or []],
            **({'flags': f} if (f := flags(event)) else {}),
            **meta(event),
        }
        # fmt: on

    def encode_meta_event(self, event: Event):
        """schema2#MetaEvent: breaks have no speakers, abstract, links, ..."""
        # fmt: off
        return {
            'type': 'BREAK',
            'guid': event['guid'] or tools.gen_uuid(event['id']),
            'start': self.date_time(event.start),
            'end': self.date_time(event.end),
            **({'room': self.room_reference(event['room'])} if event['room'] else {}),
            'title': event['title'],
            **({'subtitle': event['subtitle']} if event['subtitle'] else {}),
            **meta(event),
        }
        # fmt: on

    def collect_participants(self, event: Event):
        participants = []
        for p in event["persons"] or []:
            name = p.get("name") or p.get("public_name")
            guid = p.get("guid") or tools.gen_uuid(p.get("code") or p.get("id") or name)
            if guid not in self._persons:
                self._persons[guid] = {**p, "guid": guid, "name": name}
            participants.append(
                {
                    "role": "SPEAKER",
                    "guid": guid,
                    "name": name,
                }
            )
        return participants

    def encode_person(self, p: dict):
        return {
            "guid": p["guid"],
            **({"code": code} if (code := short_code(p.get("code"))) else {}),
            "name": p["name"],
            **({"avatar": {"url": self.abs_url(p["avatar"])}} if p.get("avatar") else {}),
            "biography": p.get("biography") or "",
            "links": [self.encode_link(link) for link in p.get("links") or []],
            **({"url": self.abs_url(p["url"])} if p.get("url") else {}),
            **meta(p),
        }

    def collect_links(self, event: Event):
        links = [self.encode_link(link) for link in event["links"] or []]

        if event["feedback_url"]:
            links.append({"type": "FEEDBACK", "url": self.abs_url(event["feedback_url"])})

        return links

    def encode_link(self, link: dict | str):
        """
        Encode a schedule1 link (dict with url/title or plain url string) as schema2#Reference.
        Stream links without a valid mimeType are downgraded to LIVESTREAM, as schema2 requires one for them.
        """
        if isinstance(link, str):
            link = {"url": link}
        url = link.get("url")
        guid = link.get("guid")
        if not url and not guid:
            raise ValueError("schedule2 references require a url or guid")
        type_ = reference_type(link.get('type'))
        mime_type = link.get('mimeType') or link.get('mime_type')
        if mime_type and not MIME_TYPE_RE.match(str(mime_type)):
            log.debug(f"  dropping invalid mimeType {mime_type!r}")
            mime_type = None
        if type_ in STREAM_REFERENCE_TYPES and not mime_type:
            log.warning(f"  {type_} link {url or guid} has no mimeType, using LIVESTREAM")
            type_ = 'LIVESTREAM'
        # fmt: off
        return {
            'type': type_,
            **({'url': self.abs_url(url)} if url else {}),
            **({'guid': guid} if guid else {}),
            **({'relation': relation} if (relation := reference_relation(link.get('relation'))) else {}),
            **({'title': link['title']} if link.get('title') and link['title'] != url else {}),
            **({'mimeType': mime_type} if mime_type else {}),
            **({'languages': langs} if (langs := languages(link.get('languages', link.get('language')))) else {}),
        }
        # fmt: on

    def encode_attachment(self, attachment: dict):
        url = attachment.get("url")
        guid = attachment.get("guid")
        if not url and not guid:
            raise ValueError("schedule2 attachments require a url or guid")
        return {
            **({"url": self.abs_url(url)} if url else {}),
            **({"guid": guid} if guid else {}),
            **({"relation": relation} if (relation := reference_relation(attachment.get("relation"))) else {}),
            **({"title": attachment["title"]} if attachment.get("title") else {}),
            **({"languages": langs} if (langs := languages(attachment.get("languages", attachment.get("language")))) else {}),
        }

    def encode_day(self, day: ScheduleDay | dict):
        return {
            "index": day["index"],
            "date": day["date"],
            "start": self.date_time(day["day_start"]),
            "end": self.date_time(day["day_end"]),
        }

    def encode_room(self, room: dict):
        features = room.get('features')
        if isinstance(features, dict):
            features = dict(features)
            if isinstance(features.get('recording'), str):
                features['recording'] = features['recording'].upper()
        return {
            "name": room["name"],
            "slug": slugify(room["name"]),
            "guid": room.get("guid") or tools.gen_uuid(room["name"]),
            **({"features": features} if features else {}),
            **({"stream": {"id": room["stream"]}} if room.get("stream") else {}),
            **(
                {"capacity": room["capacity"]}
                if room.get("capacity") is not None
                else {}
            ),
            **({"links": [self.encode_link(link) for link in room["links"]]} if room.get("links") else {}),
            **meta(room),
        }

    def room_reference(self, name: str):
        room = self.encode_room(
            self.schedule.room(name=name) if self.schedule else {"name": name}
        )
        return {k: room[k] for k in ("name", "slug", "guid")}

    def encode_track(self, track: dict | str):
        if isinstance(track, str):
            track = {"name": track}
        return {
            "name": track["name"],
            "slug": slugify(track.get("slug") or track["name"]),
            **(
                {"colors": {"light": track["color"], "dark": track["color"]}}
                if track.get("color")
                else {}
            ),
            **meta(track),
        }

    def collect_tracks(self, obj: Schedule):
        if obj.conference("tracks"):
            return [self.encode_track(track) for track in obj.conference("tracks")]
        # schedule1 imports often only have track names on the events
        names = dict.fromkeys(
            event["track"] for event in obj.events() if event["track"]
        )
        return [self.encode_track(name) for name in names]

    def encode_conference(self, obj: Schedule):
        conference = obj.conference()
        days = conference["days"]
        return {
            "acronym": conference["acronym"].lower(),
            "title": conference["title"],
            "start": self.date_time(days[0]["day_start"] if days else conference.get("start")),
            "end": self.date_time(days[-1]["day_end"] if days else conference.get("end")),
            **(
                {"timeZone": {"name": conference["time_zone_name"]}}
                if conference.get("time_zone_name")
                else {}
            ),
            **({"logo": {"url": self.abs_url(conference["logo"])}} if conference.get("logo") else {}),
            **({"url": conference["url"]} if conference.get("url") else {}),
            **({"languages": langs} if (langs := languages(conference.get("languages"))) else {}),
            **({"links": [self.encode_link(link) for link in conference["links"]]} if conference.get("links") else {}),
            "days": [self.encode_day(day) for day in days],
            "tracks": self._tracks if self._tracks is not None else self.collect_tracks(obj),
            "rooms": [self.encode_room(room) for room in obj.rooms(mode="raw")],
            **meta(conference),
        }

    def transform(self, obj):
        if isinstance(obj, Schedule):
            self.schedule = obj
            self._persons = {}
            # tracks first: events reference their slugs
            self._tracks = self.collect_tracks(obj)
            # encode events eagerly: collect_participants() fills self._persons as a side effect, which 'persons' needs below
            events = [self.encode_event(event) for event in obj.events()]
            return {
                "$schema": f"https://c3voc.de/schedule/schema2.json#{SCHEDULE2_VERSION}",
                "generator": obj.generator or tools.generator_info(),
                "schedule": {
                    "version": obj.version(),
                    **({"baseUrl": base_url} if (base_url := self.base_url()) else {}),
                    "conference": self.encode_conference(obj),
                    "events": events,
                    "persons": [self.encode_person(p) for p in self._persons.values()],
                },
            }
        if isinstance(obj, Event):
            return self.encode_event(obj)
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, datetime):
            return self.date_time(obj)
        if isinstance(obj, timedelta):
            return tools.format_duration(obj)
        return None

    def default(self, o: Any):
        r = self.transform(o)
        return super().default(o) if r is None else r


class Schedule2(Schedule):
    """
    Schedule class with export methods based on the new schedule2 specification
    https://c3voc.de/schedule/schema2.json
    """

    @classmethod
    def from_schedule(cls, schedule: Schedule | ScheduleXML) -> "Schedule2":
        """Wrap a schedule1 JSON model or XML parser, so it is exported as schedule2."""
        if isinstance(schedule, ScheduleXML):
            schedule = schedule.to_schedule()
        s = cls.__new__(cls)
        dict.__init__(s, copy.copy(dict(schedule)))
        s.__dict__.update(schedule.__dict__)
        return s

    def json(self, method="json", **args):
        if method == "string":
            return json.dumps(self.json(), indent=2, cls=Schedule2Encoder, **args)
        return Schedule2Encoder().transform(self)

    def export(self, prefix_or_target):
        """Export schedule to schedule2 json file"""
        target = (
            prefix_or_target
            if prefix_or_target.endswith(".json")
            else f"{prefix_or_target}.schedule2.json"
        )

        with open(target, "w") as fp:
            json.dump(self.json(), fp, indent=2, cls=Schedule2Encoder)

        # TODO we should also validate the json file here

    def __str__(self):
        return self.json("string")
