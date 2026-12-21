# C3VOC Schedule Tools

[![PyPI version](https://badge.fury.io/py/c3voc-schedule-tools.svg)](https://badge.fury.io/py/c3voc-schedule-tools)
[![License: EUPL-1.2](https://img.shields.io/badge/License-EUPL--1.2-blue.svg)](https://joinup.ec.europa.eu/collection/eupl/eupl-text-eupl-12)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

A Python library for generating, converting, and validating [schedule files](https://c3voc.de/wiki/schedule) for conferences and events.

Originally developed for the Chaos Computer Club events (C3), this library supports multiple schedule formats and conference management systems including [pretalx](https://github.com/pretalx/pretalx), [frab](https://frab.github.io/frab/).
## Features

- **Integration**: Direct integration with pretalx, frab, and other conference planning systems
- **Schedule Validation**: Built-in validation against schedule XML schema
- **Flexible Data Sources**: Support for web APIs, local files, and custom data sources
- **Multiple Converters**: Built-in converters for various data sources and formats


## Supported Formats

### Input Formats

- **JSON**: 
    - C3VOC schedule2.json format aka [vnd.c3voc.schedule+json](https://www.iana.org/assignments/media-types/application/vnd.c3voc.schedule+json)
    - C3VOC schedule.json format
- **iCal**: RFC 5545 iCalendar format
- **Pretalx API**: Direct API integration
- **CSV**: Custom CSV formats (see examples in [parent folder](https://github.com/voc/schedule/blob/master/csv2schedule_deu.py))

### Output Formats

- **JSON**:
    - C3VOC schedule2.json format aka [vnd.c3voc.schedule+json](https://www.iana.org/assignments/media-types/application/vnd.c3voc.schedule+json)
    - C3VOC schedule.json format
- **XML**: CCC / Frab schedule XML aka [vnd.c3voc.schedule+xml](https://www.iana.org/assignments/media-types/application/vnd.c3voc.schedule+xml)
- **iCal**: RFC 5545 format (TODO?)



## Installation

```bash
pip install c3voc-schedule-tools
```

### Installing without lxml

`lxml` is declared as a regular dependency, but the library only imports it optionally
(`voc/schedule.py` falls back to the standard library `xml.etree.ElementTree` when `lxml`
is missing). This is useful on platforms where `lxml` has no prebuilt wheel and compiling
it against `libxml2`/`libxslt` is not an option.

> The fallback exists since version 1.2.0. Version 1.1.0 and older import `lxml`
> unconditionally and fail with `ModuleNotFoundError: No module named 'lxml'`.

pip resolves dependencies automatically, so you have to skip them and install the rest
yourself:

```bash
# from PyPI
pip install --no-deps "c3voc-schedule-tools>=1.2.0"
pip install requests python-dateutil pytz six "gql>=3.0.0a5" "aiohttp>=3.7.4.post0" \
  GitPython beautifulsoup4 html5lib icalendar pydantic ics
```

From a source checkout, filter `lxml` out of `requirements.txt`:

```bash
grep -v '^lxml' requirements.txt > requirements-nolxml.txt
pip install -r requirements-nolxml.txt
pip install --no-deps .
```

**Limitations without lxml:**

- JSON import/export, XML export and pretalx/webcal/generic sources work as usual.
- XML output is equivalent but not byte-identical to the lxml output: empty elements are
  written as `<tag />` instead of `<tag/>`, `xml(method="bytes")` declares `utf-8`
  instead of `ASCII`, and carriage returns in text are written raw instead of as `&#13;`.
- The scripts `filter_xcal.py` and `wiki2schedule.py` in the repository root import `lxml`
  directly and will not run.

## Quick Start

### Basic Schedule Creation

```python
from datetime import datetime
from voc import Schedule, Event, Room

# Create a new schedule
schedule = Schedule.from_template(
    title="My Conference",
    acronym="mc24",
    year=2024,
    month=12,
    day=25,
    days_count=3,
    tz="Europe/Berlin"
)

# Add rooms, generate your own global unique ids e.g. via `uuidgen`
schedule.add_rooms([
    {"name": "Main Hall", "guid": "67D04C40-B35A-496A-A31C-C0F3FF63DAB7"},
    {"name": "Workshop Room", "guid": "5564FBA9-DBB5-4B6B-A0F0-CCF6C9F1EBD7"}
])

# Add a classic event
event = Event({
    "guid": "8F2C9D1E-4A3B-4E5F-9C7D-1B2A3C4D5E6F",
    "id": 1001,
    "title": "Opening Keynote",
    "abstract": "Welcome to the conference",
    "date": "2024-12-25T10:00:00+01:00",
    "duration": "01:00",
    "room": "Main Hall",
    "track": "Keynotes",
    "type": "lecture",
    "language": "en",
    "persons": [{"name": "Jane Doe"}]
})
schedule.add_event(event)

# Add a modern event
workshop1 = Room.from_dict(schedule.room(name="Workshop Room"))
schedule.add_event(Event(
    guid="2B5A7E0C-3F4D-4C1E-9A8B-6D2F1E0C9B7A",
    title="Soldering Workshop",
    abstract="Learn to solder your first badge",
    start=datetime.fromisoformat("2024-12-25T14:00:00+01:00"),
    end=datetime.fromisoformat("2024-12-25T16:00:00+01:00"),
    room=workshop1,
    track="Hardware",
    type="workshop",
    language="en",
    persons=[{"name": "John Doe"}],
))


# Export to JSON
schedule.export('schedule.json')
```

### Loading from Pretalx

```python
from voc import PretalxConference, Schedule

# Load conference data from pretalx
conference = PretalxConference(
    url="https://pretalx.example.com/event/my-conference/",
    data={"name": "My Conference"}
)

# Get the schedule
schedule = conference.schedule()

# Modify / Filter / etc

# Export to different formats
schedule.export('schedule.json')
schedule.export('schedule.xml')
```

### Working with Existing Schedules

```python
from voc import Schedule

# Load from URL
schedule = Schedule.from_url("https://example.com/schedule.json")

# Load from file
schedule = Schedule.from_file("schedule.json")

# Filter events by track
track_events = [e for e in schedule.events() if e['track'] == 'Security']

# Get all room names
rooms = schedule.rooms()

# Get events for a specific day
day = schedule.day(1)
day_1_events = [e for e in schedule.events() if day.start <= e.start < day.end]
```

### Exporting schedule2.json

```python
from voc import Schedule
from voc.schedule2 import Schedule2
from voc.schedulexml import ScheduleXML

schedule = Schedule.from_file("schedule.json")

# Wrap a (schedule.json v1) schedule to export it as schedule2.json, writes schedule.schedule2.json
schedule2 = Schedule2.from_schedule(schedule)
schedule2.export("schedule")

# Or load schedule.xml and export it as schedule2.json
schedule_xml = ScheduleXML.from_file("schedule.xml")
Schedule2.from_schedule(schedule_xml).export("schedule-from-xml")

# or get the schedule2 document as dict
doc = schedule2.json()
```

The export follows [schema2.json](https://github.com/voc/schedule/blob/develop/validator/json/schema2.json): event types, link types, language tags (BCP47), slugs and short codes are normalized, all times get a UTC offset, breaks become `BREAK` meta events, `do_not_record` becomes the `DO_NOT_RECORD` flag and `meta` objects are passed through.


## API Reference

### Core Classes

#### Schedule

The main schedule container that holds conference metadata, days, rooms, and events.

**Key Methods:**

- `Schedule.from_url(url)` - Load schedule from URL
- `Schedule.from_file(path)` - Load schedule from file
- `Schedule.from_template(...)` - Create from template
- `add_event(event)` - Add an event to the schedule
- `add_rooms(rooms)` - Add rooms to the schedule
- `export(filename)` - Export to `.json`, `.xml`, or both when given a prefix; XML is validated if possible

#### Schedule2

`Schedule` subclass which exports the schedule2.json format.

- `Schedule2.from_schedule(schedule)` - Wrap an existing schedule.json v1 model or `ScheduleXML` parser
- `json()` - schedule2 document as dict
- `export(prefix_or_target)` - Export to `<prefix>.schedule2.json` or the given `.json` file
- `ScheduleXML.to_schedule()` - Convert schedule.xml into the schedule.json v1 model used by the Schedule2 exporter


#### Event

Represents a single conference event/talk.

**Properties:**

- `guid` - Global unique event identifier
- `id` - Local event identifier, deprecated
- `title` - Event title
- `abstract` - Event description
- `date` - Start date/time
- `duration` - Event duration
- `room` - Room name
- `track` - Track/category
- `persons` - List of speakers


#### Room

Represents a conference room / lecture hall / etc.

**Properties:**

- `name` - Room name
- `guid` - Global unique room identifier


### Conference Planning Systems

#### PretalxConference

Integration with pretalx conference management system.

```python
from voc import PretalxConference

conference = PretalxConference(
    url="https://pretalx.example.com/event/",
    data={"name": "Conference Name"}
)
schedule = conference.schedule()
```

#### GenericConference

Base class for generic conference data sources.

```python
from voc import GenericConference

conference = GenericConference(
    url="https://example.com/schedule.json",
    data={"name": "Conference Name"}
)
```

#### WebcalConference

Import from iCal/webcal sources.

```python
from voc import WebcalConference

conference = WebcalConference(url="https://example.com/events.ics", data={"name": "Calendar"})
# events are added to a copy of an existing schedule, e.g. one created via Schedule.from_template(...)
schedule = conference.schedule(template_schedule)
```



## Configuration

### Environment Variables

- `PRETALX_TOKEN` - API token for pretalx integration
- `C3DATA_API_URL` - C3data API endpoint
- `C3DATA_TOKEN` - C3data authentication token

### Validation

`schedule.export('schedule.xml')` validates the written file against the schedule XML schema
(`validator/xsd/schedule.xml.xsd`) using `xmllint`. Validation errors are printed, not raised.
It is skipped when `xmllint` is not installed or the XSD is not available, e.g. when the
library was installed from PyPI instead of a source checkout.

To validate JSON files, see [validator/json](https://github.com/voc/schedule/tree/master/validator/json).

## Examples

TBD, see parent folder

## License

This project is licensed under the EUPL-1.2 License - see the [LICENSE](LICENSE) file for details.

## Links

- [Documentation](https://c3voc.de/wiki/schedule)
- [PyPI Package](https://pypi.org/project/c3voc-schedule-tools/)
- [Source Code](https://github.com/voc/schedule)
- [Issue Tracker](https://github.com/voc/schedule/issues)
