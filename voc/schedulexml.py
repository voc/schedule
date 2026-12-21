from collections.abc import Callable, Generator
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, ElementTree
from datetime import datetime, timedelta 
import dateutil.parser

import requests

try:
    from voc.event import Event
except ImportError:
    from event import Event


# from https://git.cccv.de/hub/hub/-/blob/develop/src/core/schedules/schedulexml.py#L65

class ScheduleXML:
    """
    Schedule from XML document using etree, with inspirations from
      - https://github.com/pretalx/pretalx-downstream/blob/master/pretalx_downstream/tasks.py#L67
      - https://github.com/Zverik/schedule-convert/blob/master/schedule_convert/importers/frab_xml.py#L55
    """

    _schedule: ElementTree[Element] | Element
    tz = None

    def __init__(self, etree: ElementTree[Element] | Element):
        self._schedule = etree

    def _root(self) -> Element:
        if isinstance(self._schedule, ElementTree):
            root = self._schedule.getroot()
            if root is None:
                raise ValueError("schedule.xml has no document root")
            return root
        return self._schedule

    @classmethod
    def from_url(cls, url):
        r = requests.get(url)

        if r.ok is False:
            raise Exception(f'Request failed, HTTP {r.status_code}.')

        # TODO: with lxml we could use the remove_blank_text option to avoid whitespace-only text nodes
        #etree = ET.fromstring(r.text, parser=ET.XMLParser(encoding='utf-8', remove_blank_text=True))
        etree = ET.fromstring(r.text)

        # Close the raw file handle if it's still open
        if hasattr(r, 'raw') and r.raw.closed is False:
            r.raw.close()

        return ScheduleXML(etree=etree)

    @classmethod
    def from_file(cls, path):
        etree = ET.parse(path)
        return ScheduleXML(etree=etree)


    def __getitem__(self, key):
        return self._root().find(key)

    def schedule(self):
        return self._schedule

    def version(self):
        v = self._root().find('version')
        return v.text if v is not None else None
    
    def base_url(self):
        root = self._root()
        return root.findtext('base_url') or root.findtext('conference/base_url')

    def conference(self, key=None, filter: Callable|None = None, fallback=None):
        c = self._root().find('conference')
        assert c is not None, "Schedule XML must contain a conference node"

        if key:
            items = c.find(key)
            if filter:
                return next((item for item in items if filter(item)), fallback) if items is not None else fallback

            return items if items is not None else fallback
        else:
            return c

    def days(self):
        return self._root().findall('day')

    def rooms(self):
        rooms = {}
        for day in self.days():
            for room in day.findall('room'):
                room_name = room.attrib['name']
                room_guid = room.attrib.get('guid')
                room_desc = room.attrib.get('description')
                rooms[room_name] = {'guid': room_guid, 'name': room_name, 'description': room_desc}

        return list(rooms.values())

    def events(self) -> Generator['EventXML', None, None]:
        for day in self.days():
            date = day.attrib.get('date')  # Get date from day element
            for room in day.findall('room'):
                for event in room.findall('event'):
                    e = EventXML(event, parent=self, day_date=date)
                    e['id'] = event.attrib.get('id')
                    e['guid'] = event.attrib.get('guid')
                    yield e

    def to_schedule(self):
        """Convert this schedule.xml into the schedule1 model consumed by Schedule2."""
        try:
            from voc.schedule import Schedule
        except ImportError:
            from schedule import Schedule

        root = self._root()
        conference_node = root.find('conference')
        if conference_node is None:
            raise ValueError("schedule.xml has no conference element")

        def text(node, name):
            child = node.find(name)
            if child is None:
                return None
            value = ''.join(child.itertext()).strip()
            return value or None

        def references(node, container, item, label):
            section = node.find(container)
            if section is None:
                return []
            result = []
            for entry in section.findall(item):
                url = entry.get('href')
                if not url:
                    raise ValueError(f"schedule.xml {label} reference has no href")
                reference = {'url': url}
                if link_type := entry.get('type'):
                    reference['type'] = link_type
                if language := entry.get('language'):
                    reference['language'] = language
                if title := ''.join(entry.itertext()).strip():
                    reference['title'] = title
                result.append(reference)
            return result

        def event_data(event_node, room_name, day_date):
            event = EventXML(event_node, parent=self, day_date=day_date)
            event_id = event_node.get('id')
            event_guid = event_node.get('guid')
            if not event_id or not event_guid:
                raise ValueError("schedule.xml events require id and guid attributes")
            event['id'] = event_id
            event['guid'] = event_guid
            if event.start is None:
                raise ValueError(f"schedule.xml event {event_guid} has no date")
            duration = text(event_node, 'duration')
            if not duration:
                raise ValueError(f"schedule.xml event {event_guid} has no duration")

            persons_node = event_node.find('persons')
            data = {
                'id': int(event_id),
                'guid': event_guid,
                'date': event.start.isoformat(),
                'duration': duration,
                'room': text(event_node, 'room') or room_name,
                'persons': [
                    {
                        'name': ''.join(person.itertext()).strip(),
                        **({'guid': person.get('guid')} if person.get('guid') else {}),
                        **({'id': person.get('id')} if person.get('id') else {}),
                    }
                    for person in (persons_node if persons_node is not None else [])
                ],
            }
            if code := event_node.get('code'):
                data['code'] = code
            for field in (
                'title', 'subtitle', 'type', 'abstract', 'slug', 'track', 'language',
                'description', 'logo', 'feedback_url', 'video_download_url', 'origin_url',
            ):
                if (value := event[field]) is not None:
                    data[field] = value
            if event_url := event.url():
                data['url'] = event_url

            if links := references(event_node, 'links', 'link', f"event {event_guid}"):
                data['links'] = links
            if attachments := references(event_node, 'attachments', 'attachment', f"event {event_guid} attachment"):
                data['attachments'] = attachments

            recording = event_node.find('recording')
            if recording is not None:
                if license := text(recording, 'license'):
                    data['recording_license'] = license
                if optout := text(recording, 'optout'):
                    if optout.lower() not in ('true', 'false', '1', '0'):
                        raise ValueError(f"schedule.xml event {event_guid} has invalid recording optout {optout!r}")
                    data['do_not_record'] = optout.lower() in ('true', '1')
                audios = recording.find('audios')
                if audios is not None:
                    interpretations = []
                    for audio in audios.findall('audio'):
                        language = audio.get('language')
                        if not language:
                            continue
                        if audio.get('type') == 'interpretation':
                            interpretations.append(language)
                        elif audio.get('type') == 'original' and not data.get('language'):
                            data['language'] = language
                    if interpretations:
                        data['interpretations'] = interpretations
            return data

        xml_days = self.days()
        if not xml_days:
            raise ValueError("schedule.xml has no days")
        days = []
        for day_index, day in enumerate(xml_days, start=1):
            day_start = day.get('start')
            day_end = day.get('end')
            day_date = day.get('date') or (day_start[:10] if day_start else None)
            if not day_start or not day_end or not day_date:
                raise ValueError(f"schedule.xml day {day_index} must have start, end, and date")
            rooms = {}
            for room in day.findall('room'):
                room_name = room.get('name')
                if not room_name:
                    raise ValueError(f"schedule.xml day {day_index} has a room without a name")
                room_events = rooms.setdefault(room_name, [])
                room_events.extend(event_data(event, room_name, day_date) for event in room.findall('event'))
            days.append({
                'index': int(day.get('index') or day_index),
                'date': day_date,
                'day_start': day_start,
                'day_end': day_end,
                'rooms': rooms,
            })

        acronym = text(conference_node, 'acronym')
        title = text(conference_node, 'title')
        if not acronym or not title:
            raise ValueError("schedule.xml conference requires acronym and title")

        conference = {
            'acronym': acronym,
            'title': title,
            'start': text(conference_node, 'start') or days[0]['date'],
            'end': text(conference_node, 'end') or days[-1]['date'],
            'daysCount': int(text(conference_node, 'days') or len(days)),
            'days': days,
            'rooms': self.rooms(),
            'tracks': [
                {
                    'name': track.get('name') or ''.join(track.itertext()).strip(),
                    **({'slug': track.get('slug')} if track.get('slug') else {}),
                    **({'color': track.get('color')} if track.get('color') else {}),
                }
                for track in conference_node.findall('track')
                if track.get('name') or ''.join(track.itertext()).strip()
            ],
        }
        for field in ('time_zone_name', 'url', 'logo'):
            if value := text(conference_node, field):
                conference[field] = value
        if links := references(conference_node, 'links', 'link', 'conference'):
            conference['links'] = links

        schedule_data = {
            'version': self.version() or '',
            'conference': conference,
        }
        if base_url := self.base_url():
            schedule_data['base_url'] = base_url

        generator_node = root.find('generator')
        document = {'schedule': schedule_data}
        if generator_node is not None:
            generator = {
                key: generator_node.get(key)
                for key in ('name', 'version', 'url')
                if generator_node.get(key)
            }
            if generator:
                document['generator'] = generator
        return Schedule(json=document)

    # TODO: make this more efficient by: 
    #   a) filter before creating Event objects  and/or
    #   b) building an index of events by id and guid
    def event(self, id=None, guid=None):
        for event in self.events():
            if (id and event['id'] == id) or (guid and event['guid'] == guid):
                return event
        return None

    def foreach_event(self, func, *args):
        out = []
        for event in self.events():
            result = func(event, *args)
            if result:
                out.append(result)
        return out

    def __str__(self):
        return ET.tounicode(self._root(), pretty_print=True)


class EventXML(Event[Element]):
    def __init__(self, tree: Element, parent: ScheduleXML, start_time=None, day_date=None):
        self._conference = parent
        self._event = tree
        self._values = {}
        if start_time is not None:
            self.start = start_time
        else:
            # First try to find a 'date' node in the event
            node = self._event.find('date')
            
            if node is not None and node.text:
                self.start = dateutil.parser.parse(node.text)
            elif day_date:
                # If no 'date' on Event, combine day_date with event's start time
                start_node = self._event.find('start')
                if start_node is not None and start_node.text:
                    # Combine day date with event start time
                    combined = f"{day_date} {start_node.text}"
                    self.start = dateutil.parser.parse(combined)
                    # Store the combined date in _values for Event class
                    self._values['date'] = self.start.isoformat()
                else:
                    self.start = None
            else:
                self.start = None
        
        # Very old schedule.xml variants e.g. from Datenspuren 2008 have no slug, but tag. 
        # In that case, we can use the tag as slug
        if not self['slug'] and self['tag']:
            self._values['slug'] = self['tag']

    def persons(self) -> list[str]:
        persons = self._event.findall('persons/person')
        return [p.text or '' for p in persons]

    def url(self):
        url_node = self._event.find('url')
        if url_node is not None and url_node.text:
            return url_node.text

        base_url = self._conference.base_url() if self._conference else None
        if self['id'] and base_url:
            return base_url.format(id=self['id'])

        return None

    def __getitem__(self, key):
        # First check if the value is _values, eg. id or guid from event attributes
        if key in self._values:
            return self._values[key]

        # TODO: map do_not_record to recording="false" in XML

        # Otherwise, try to find the value in the XML tree
        item = self._event.find(key)

        # cleanup whitespace from xml values, e.g. for description
        return "".join(item.itertext()).strip() if item is not None else None

    def __setitem__(self, key, value):
        self._values[key] = value

    def __iter__(self):
        # TODO
        return self._event.__iter__()

    def __len__(self):
        # TODO
        return len(self._event)

    def __lt__(self, other):
        return self.start < other.start

    def items(self):
        # TODO
        return self._event.items()
