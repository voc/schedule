import copy
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from voc.schedule import Schedule
from voc.schedule2 import (
    SCHEDULE2_VERSION,
    Schedule2,
    Schedule2Encoder,
    event_type,
    is_break,
    language_tag,
    languages,
    reference_type,
    short_code,
    slugify,
)
from voc.schedulexml import ScheduleXML

EXAMPLES = Path(__file__).parent.parent / 'validator' / 'json' / 'examples'
SCHEMA2 = Path(__file__).parent.parent / 'validator' / 'json' / 'schema2.json'
SCHEDULE_XML_EXAMPLE = Path(__file__).parent.parent / 'validator' / 'xsd' / 'examples' / 'audio-interpretation.xml'


def load(name):
    # frab exports contain raw control characters in strings
    return json.loads((EXAMPLES / name).read_text(), strict=False)


@pytest.fixture
def democon():
    """pretalx schedule.json (schedule1) as dict, mutable per test."""
    return load('pretalx-democon.json')


def first_event(doc):
    return next(e for day in doc['schedule']['conference']['days'] for evs in day['rooms'].values() for e in evs)


def encode(doc):
    """Encode a schedule1 document as schedule2 and round-trip it through JSON like an export would."""
    return json.loads(Schedule2.from_schedule(Schedule(json=doc)).json('string'))


def encoded_event(doc, **changes):
    first_event(doc).update(changes)
    return encode(doc)['schedule']['events'][0]


# --- helpers -----------------------------------------------------------------------

@pytest.mark.parametrize('value, expected', [
    ('en', 'en'),
    ('DE', 'de'),
    ('pt-br', 'pt-BR'),
    ('PT_br', 'pt-BR'),
    ('zh-hans', 'zh-Hans'),
    ('es-419', 'es-419'),
    ('gsg', 'gsg'),
])
def test_language_tag(value, expected):
    assert language_tag(value) == expected


@pytest.mark.parametrize('value, expected', [
    (None, None),
    ('', None),
    ('en', ['en']),
    ('pt-BR', ['pt-BR']),
    ('gsg', ['gsg']),
    ('de, EN', ['de', 'en']),
    ('de/en', ['de', 'en']),
    ('en en', ['en']),
    (['en', 'de'], ['en', 'de']),
    ('??', None),
    ('de, ??', ['de']),
])
def test_languages(value, expected):
    assert languages(value) == expected


@pytest.mark.parametrize('value, expected', [
    (None, None),
    ('', None),
    ('HQCCYH', 'HQCCYH'),
    ('ab12c', 'AB12C'),
    ('A1B2C3D4E5F6', 'A1B2C3D4E5F6'),
    ('abc', 'ABC'),
    (42, '42'),
    ('AB-CD', None),
    ('MÄAN0', None),
])
def test_short_code(value, expected):
    assert short_code(value) == expected


@pytest.mark.parametrize('value, expected', [
    ('Main Hall', 'main-hall'),
    ('Saal Grün', 'saal-gruen'),
    ('  -Stage 1!- ', 'stage-1'),
    ('some_track', 'some_track'),
])
def test_slugify(value, expected):
    assert slugify(value) == expected


@pytest.mark.parametrize('value', ['🎤', 'a', '', '会议室'])
def test_slugify_falls_back_to_stable_hash(value):
    slug = slugify(value)
    assert len(slug) == 8
    assert slug == slugify(value)
    assert slug != slugify('🎸')


@pytest.mark.parametrize('value, expected', [
    (None, 'OTHER'),
    ('', 'OTHER'),
    ('Talk', 'TALK'),
    ('lecture', 'TALK'),
    ('Vortrag', 'TALK'),
    ('Lightning Talk', 'LIGHTNING_TALK'),
    ('workshop', 'WORKSHOP'),
    ('Podium', 'DISCUSSION'),
    ('LIGHTNING_TALK', 'LIGHTNING_TALK'),
    ('something else', 'OTHER'),
])
def test_event_type(value, expected):
    assert event_type(value) == expected


@pytest.mark.parametrize('value, expected', [
    (None, 'RELATED'),
    ('slides', 'SLIDES'),
    ('FEEDBACK', 'FEEDBACK'),
    ('livestream', 'LIVESTREAM'),
    ('VIDEO_STREAM', 'VIDEO_STREAM'),
    ('unknown', 'RELATED'),
])
def test_reference_type(value, expected):
    assert reference_type(value) == expected


@pytest.mark.parametrize('value, expected', [
    ('Break', True),
    ('pause', True),
    ('Talk', False),
    (None, False),
    ('', False),
])
def test_is_break(value, expected):
    assert is_break(value) == expected


# --- schedule ------------------------------------------------------------------------

def test_schedule_envelope(democon):
    doc = encode(democon)
    assert doc['$schema'] == f'https://c3voc.de/schedule/schema2.json#{SCHEDULE2_VERSION}'
    assert set(doc['schedule']) >= {'version', 'conference', 'events', 'persons'}


def test_base_url_is_read_next_to_conference(democon):
    # frab and pretalx put base_url next to conference, not inside it
    assert 'base_url' not in democon['schedule']['conference']
    assert encode(democon)['schedule']['baseUrl'] == democon['schedule']['base_url']


def test_base_url_inside_conference_is_used_as_well(democon):
    democon['schedule']['conference']['base_url'] = democon['schedule'].pop('base_url')
    assert encode(democon)['schedule']['baseUrl'] == 'http://localhost/democon/schedule/'


def test_from_schedule_keeps_source_unchanged(democon):
    schedule = Schedule(json=democon)
    before = copy.deepcopy(dict(schedule))
    Schedule2.from_schedule(schedule).json()
    assert dict(schedule) == before


def test_export_writes_schedule2_file(democon, tmp_path):
    Schedule2.from_schedule(Schedule(json=democon)).export(str(tmp_path / 'democon'))
    doc = json.loads((tmp_path / 'democon.schedule2.json').read_text())
    assert doc['schedule']['conference']['acronym'] == 'democon'


def test_encoder_without_schedule_encodes_single_event(democon):
    event = next(Schedule(json=democon).events())
    encoded = json.loads(json.dumps(event, cls=Schedule2Encoder))
    assert encoded['guid'] == str(event['guid'])
    assert encoded['room']['name'] == event['room']


# --- conference ------------------------------------------------------------------------

def test_conference_days(democon):
    conference = encode(democon)['schedule']['conference']
    days = democon['schedule']['conference']['days']
    assert [d['start'] for d in conference['days']] == [d['day_start'] for d in days]
    assert conference['start'] == days[0]['day_start']
    assert conference['end'] == days[-1]['day_end']


def test_conference_languages_are_normalized(democon):
    democon['schedule']['conference']['languages'] = ['EN', 'pt_br', '??']
    assert encode(democon)['schedule']['conference']['languages'] == ['en', 'pt-BR']


def test_tracks_are_collected_from_events_without_conference_tracks(democon):
    democon['schedule']['conference'].pop('tracks', None)
    first_event(democon)['track'] = 'Some Track'
    tracks = encode(democon)['schedule']['conference']['tracks']
    assert {'name': 'Some Track', 'slug': 'some-track'} in tracks


def test_event_references_explicit_track_slug(democon):
    democon['schedule']['conference']['tracks'] = [{'name': 'Some Track', 'slug': 'st', 'color': '#ff0000'}]
    first_event(democon)['track'] = 'Some Track'
    doc = encode(democon)
    assert doc['schedule']['conference']['tracks'] == [
        {'name': 'Some Track', 'slug': 'st', 'colors': {'light': '#ff0000', 'dark': '#ff0000'}}
    ]
    assert doc['schedule']['events'][0]['track'] == {'slug': 'st'}


def test_room_with_unusable_name_gets_valid_slug(democon):
    democon['schedule']['conference']['rooms'][0]['name'] = '🎤'
    rooms = encode(democon)['schedule']['conference']['rooms']
    assert rooms[0]['slug'] == slugify('🎤')


def test_room_scheduling_feature_is_kept(validator, democon):
    democon['schedule']['conference']['rooms'][0]['features'] = {'scheduling': 'CONCURRENT'}
    rooms = encode(democon)['schedule']['conference']['rooms']
    assert rooms[0]['features'] == {'scheduling': 'CONCURRENT'}
    assert_valid(validator, encode(democon))


@pytest.mark.parametrize('recording', [
    'record_by_default',
    'not_recorded_by_default',
    'recording_forbidden',
    'recording_not_possible',
    'unknown',
])
def test_schedule1_room_recording_feature_is_normalized(validator, democon, recording):
    democon['schedule']['conference']['rooms'][0]['features'] = {'recording': recording}

    doc = encode(democon)

    assert doc['schedule']['conference']['rooms'][0]['features']['recording'] == recording.upper()
    assert democon['schedule']['conference']['rooms'][0]['features']['recording'] == recording
    assert_valid(validator, doc)


# --- events -----------------------------------------------------------------------------

def test_event_languages_keep_bcp47_tags(democon):
    assert encoded_event(democon, language='pt-BR')['languages'] == ['pt-BR']


def test_event_languages_split_lists(democon):
    assert encoded_event(democon, language='de, en')['languages'] == ['de', 'en']


def test_event_without_language(democon):
    assert encoded_event(democon, language=None)['languages'] is None


def test_event_code_is_upper_cased(democon):
    assert encoded_event(democon, code='ab12c')['code'] == 'AB12C'


def test_invalid_event_code_is_dropped(democon):
    assert 'code' not in encoded_event(democon, code='AB-CD')


def test_event_url_is_kept(democon):
    url = first_event(democon)['url']
    assert encoded_event(democon)['url'] == url


def test_event_url_falls_back_to_pretalx_talk_page(democon):
    event = encoded_event(democon, url=None, code='AB12C')
    assert event['url'] == 'http://localhost/democon/talk/AB12C/'


def test_event_url_falls_back_to_conference_url(democon):
    democon['schedule']['conference']['url'] = 'https://example.org/'
    assert encoded_event(democon, url=None, code=None)['url'] == 'https://example.org/'


def test_event_url_stays_null_without_any_fallback(democon):
    assert encoded_event(democon, url=None, code=None)['url'] is None


def test_relative_urls_are_resolved_against_base_url(democon):
    event = encoded_event(
        democon,
        url='/democon/talk/X/',
        logo='/media/logo.png',
        attachments=[{'url': '/media/slides.pdf', 'title': 'Slides'}],
        links=[{'url': 'https://example.org/', 'title': 'Example'}],
        feedback_url='feedback/',
    )
    assert event['url'] == 'http://localhost/democon/talk/X/'
    assert event['image'] == {'url': 'http://localhost/media/logo.png'}
    assert event['attachments'] == [{'url': 'http://localhost/media/slides.pdf', 'title': 'Slides'}]
    assert event['links'] == [
        {'type': 'RELATED', 'url': 'https://example.org/', 'title': 'Example'},
        {'type': 'FEEDBACK', 'url': 'http://localhost/democon/schedule/feedback/'},
    ]


def test_event_interpretations(democon):
    event = encoded_event(democon, language='en', interpretations=['DE', 'pt_br', 'de'])
    assert event['languages'] == ['en']
    assert event['interpretations'] == ['de', 'pt-BR']


@pytest.mark.parametrize('value', [None, []])
def test_event_without_interpretations(democon, value):
    assert 'interpretations' not in encoded_event(democon, interpretations=value)


def test_interpretation_link_with_language(democon):
    event = encoded_event(democon, links=[{'type': 'interpretation', 'url': 'https://audio.c3lingo.org/', 'language': 'de,en'}])
    assert event['links'] == [{'type': 'INTERPRETATION', 'url': 'https://audio.c3lingo.org/', 'languages': ['de', 'en']}]


def test_attachment_language(democon):
    event = encoded_event(democon, attachments=[{'url': '/media/slides.pdf', 'language': 'EN'}])
    assert event['attachments'][0]['languages'] == ['en']


def test_invalid_link_language_is_dropped(democon):
    assert 'languages' not in encoded_event(democon, links=[{'url': 'https://example.org/', 'language': '??'}])['links'][0]


def test_conference_interpretation_link(democon):
    democon['schedule']['conference']['links'] = [{'type': 'interpretation', 'url': 'https://audio.c3lingo.org/', 'language': 'de'}]
    links = encode(democon)['schedule']['conference']['links']
    assert links == [{'type': 'INTERPRETATION', 'url': 'https://audio.c3lingo.org/', 'languages': ['de']}]


def test_link_can_reference_event_by_guid(democon):
    guid = 'b9eb2dc6-a33e-5e58-a2e2-5b5f8e0e3a9f'
    event = encoded_event(democon, links=[{'guid': guid, 'relation': 'previous'}])
    assert event['links'] == [{'type': 'RELATED', 'guid': guid, 'relation': 'PREVIOUS'}]


def test_invalid_link_relation_is_dropped(democon):
    event = encoded_event(democon, links=[{'url': 'https://example.org/', 'relation': 'parent'}])
    assert 'relation' not in event['links'][0]


def test_link_title_equal_to_url_is_dropped(democon):
    event = encoded_event(democon, links=['https://example.org/', {'url': 'https://a.example/', 'title': 'https://a.example/'}])
    assert [link.get('title') for link in event['links']] == [None, None]


def test_event_room_reference(democon):
    event = encoded_event(democon)
    assert set(event['room']) == {'name', 'slug', 'guid'}
    assert event['room']['name'] == first_event(democon)['room']


def test_event_without_room_uses_location(democon):
    event = encoded_event(democon, room=None, location='Bar')
    assert 'room' not in event
    assert event['location'] == {'name': 'Bar'}


def test_event_location_dict_is_kept(democon):
    location = {'name': 'Bar', 'address': 'Main Street 1'}
    assert encoded_event(democon, room=None, location=location)['location'] == location


def test_event_with_room_ignores_location(democon):
    # schema2 forbids room and location on the same event
    assert 'location' not in encoded_event(democon, location='Bar')


@pytest.mark.parametrize('type_', ['Break', 'pause'])
def test_break_becomes_meta_event(democon, type_):
    event = encoded_event(democon, type=type_, subtitle='')
    assert event['type'] == 'BREAK'
    assert set(event) == {'type', 'guid', 'start', 'end', 'room', 'title'}


def test_do_not_record_becomes_flag(democon):
    assert encoded_event(democon, do_not_record=True)['flags'] == ['DO_NOT_RECORD']


def test_event_without_flags_has_no_flags(democon):
    assert 'flags' not in encoded_event(democon, do_not_record=False)


def test_event_flags_are_kept_and_deduplicated(democon):
    event = encoded_event(democon, flags=['DO_NOT_STREAM', 'DO_NOT_RECORD', 'invalid flag'], do_not_record=True)
    assert event['flags'] == ['DO_NOT_STREAM', 'DO_NOT_RECORD']


def test_event_meta_is_passed_through(democon):
    assert encoded_event(democon, meta={'hub': {'kind': 'assembly'}})['meta'] == {'hub': {'kind': 'assembly'}}


def test_empty_meta_is_omitted(democon):
    assert 'meta' not in encoded_event(democon, meta={})


@pytest.mark.parametrize('type_', ['VIDEO_STREAM', 'AUDIO_STREAM'])
def test_stream_link_keeps_mime_type(democon, type_):
    link = {'type': type_, 'url': 'https://cdn.example/s1.m3u8', 'mimeType': 'application/vnd.apple.mpegurl'}
    assert encoded_event(democon, links=[link])['links'] == [link]


def test_stream_link_without_mime_type_becomes_livestream(democon):
    link = {'type': 'VIDEO_STREAM', 'url': 'https://streaming.example/s1'}
    assert encoded_event(democon, links=[link])['links'] == [{'type': 'LIVESTREAM', 'url': 'https://streaming.example/s1'}]


def test_invalid_mime_type_is_dropped(democon):
    link = {'type': 'WEB', 'url': 'https://example.org/', 'mimeType': 'not a mime type'}
    assert encoded_event(democon, links=[link])['links'] == [{'type': 'WEB', 'url': 'https://example.org/'}]


def test_room_links_and_meta(democon):
    room = democon['schedule']['conference']['rooms'][0]
    room['links'] = [{'type': 'livestream', 'url': 'https://streaming.example/s1'}]
    room['meta'] = {'floor': 1}
    encoded = encode(democon)['schedule']['conference']['rooms'][0]
    assert encoded['links'] == [{'type': 'LIVESTREAM', 'url': 'https://streaming.example/s1'}]
    assert encoded['meta'] == {'floor': 1}
    # room references in events stay minimal
    assert set(encode(democon)['schedule']['events'][0]['room']) == {'name', 'slug', 'guid'}


def test_conference_links(democon):
    democon['schedule']['conference']['links'] = [{'type': 'volunteer', 'url': 'https://volunteers.example/'}]
    assert encode(democon)['schedule']['conference']['links'] == [{'type': 'VOLUNTEER', 'url': 'https://volunteers.example/'}]


def test_track_meta(democon):
    democon['schedule']['conference']['tracks'] = [{'name': 'Some Track', 'meta': {'id': 7}}]
    assert encode(democon)['schedule']['conference']['tracks'][0]['meta'] == {'id': 7}


# --- date-time -------------------------------------------------------------------------

@pytest.fixture
def berlin_encoder(democon):
    democon['schedule']['conference']['time_zone_name'] = 'Europe/Berlin'
    encoder = Schedule2Encoder()
    encoder.schedule = Schedule(json=democon)
    return encoder


@pytest.mark.parametrize('value, expected', [
    (None, None),
    ('', None),
    ('2026-06-01T10:00:00+01:00', '2026-06-01T10:00:00+01:00'),
    ('2026-06-01T10:00:00Z', '2026-06-01T10:00:00+00:00'),
    ('2026-06-01T10:00', '2026-06-01T10:00:00+02:00'),
    ('2026-12-01T10:00:00', '2026-12-01T10:00:00+01:00'),
    ('2026-06-01', '2026-06-01T00:00:00+02:00'),
    (datetime(2026, 6, 1, 10), '2026-06-01T10:00:00+02:00'),
    (date(2026, 6, 1), '2026-06-01T00:00:00+02:00'),
    (datetime(2026, 6, 1, 10, tzinfo=timezone.utc), '2026-06-01T10:00:00+00:00'),
])
def test_date_time_has_utc_offset(berlin_encoder, value, expected):
    assert berlin_encoder.date_time(value) == expected


def test_naive_date_time_without_time_zone_becomes_utc():
    assert Schedule2Encoder().date_time('2026-06-01T10:00:00') == '2026-06-01T10:00:00+00:00'


# --- persons ---------------------------------------------------------------------------

def test_participants_are_collected_as_persons(democon):
    doc = encode(democon)
    persons = {p['guid']: p for p in doc['schedule']['persons']}
    for event in doc['schedule']['events']:
        for participant in event['participants']:
            assert participant['role'] == 'SPEAKER'
            assert persons[participant['guid']]['name'] == participant['name']


def test_person_shared_by_events_is_listed_once(democon):
    events = [e for day in democon['schedule']['conference']['days'] for evs in day['rooms'].values() for e in evs]
    for event in events[:2]:
        event['persons'] = [{'name': 'Rita Radio', 'code': 'rita42', 'avatar': '/media/rita.png'}]
    doc = encode(democon)
    ritas = [p for p in doc['schedule']['persons'] if p['name'] == 'Rita Radio']
    assert len(ritas) == 1
    assert ritas[0]['code'] == 'RITA42'
    assert ritas[0]['avatar'] == {'url': 'http://localhost/media/rita.png'}
    assert doc['schedule']['events'][0]['participants'][0]['guid'] == ritas[0]['guid']


def test_person_with_invalid_code_has_no_code(democon):
    first_event(democon)['persons'] = [{'name': 'X', 'code': 'A-B'}]
    person = next(p for p in encode(democon)['schedule']['persons'] if p['name'] == 'X')
    assert 'code' not in person


def test_person_public_name_is_used_as_name(democon):
    first_event(democon)['persons'] = [{'public_name': 'Y', 'guid': '0b5d3c1e-6f0a-4c39-9a7e-2f1f1d0c8b11'}]
    person = next(p for p in encode(democon)['schedule']['persons'] if p['name'] == 'Y')
    assert person['guid'] == '0b5d3c1e-6f0a-4c39-9a7e-2f1f1d0c8b11'


# --- schema2 validation ------------------------------------------------------------------

@pytest.fixture(scope='module')
def validator():
    jsonschema = pytest.importorskip('jsonschema')
    schema = json.loads(SCHEMA2.read_text())
    return jsonschema.Draft202012Validator(schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER)


def assert_valid(validator, doc):
    errors = list(validator.iter_errors(doc))
    assert not errors, '\n'.join(f'{e.json_path}: {e.message[:200]}' for e in errors)


@pytest.mark.parametrize('name', ['pretalx-democon.json', 'frab-camp2019.json'])
def test_encoded_examples_are_valid(validator, name):
    assert_valid(validator, encode(load(name)))


def test_schedule1_json_file_converts_to_valid_schedule2(validator):
    schedule = Schedule.from_file(str(EXAMPLES / 'pretalx-democon.json'))
    doc = json.loads(Schedule2.from_schedule(schedule).json('string'))

    assert_valid(validator, doc)
    event = doc['schedule']['events'][0]
    duration = datetime.fromisoformat(event['end']) - datetime.fromisoformat(event['start'])
    assert duration == timedelta(minutes=30)


@pytest.mark.parametrize('as_element', [False, True])
def test_schedule_xml_converts_to_valid_schedule2(validator, as_element):
    import xml.etree.ElementTree as ET

    if as_element:
        schedule_xml = ScheduleXML(ET.fromstring(SCHEDULE_XML_EXAMPLE.read_text()))
    else:
        schedule_xml = ScheduleXML.from_file(str(SCHEDULE_XML_EXAMPLE))
    conference_xml = schedule_xml.conference()
    if conference_xml.findtext('url') is None:
        ET.SubElement(conference_xml, 'url').text = 'https://audio.c3lingo.org/'
    doc = json.loads(Schedule2.from_schedule(schedule_xml).json('string'))

    conference = doc['schedule']['conference']
    assert conference['links'] == [{
        'type': 'INTERPRETATION',
        'url': 'https://audio.c3lingo.org/',
        'title': 'c3lingo audio relay',
    }]
    event = doc['schedule']['events'][0]
    assert event['guid'] == 'b9eb2dc6-a33e-5e58-a2e2-5b5f8e0e3a9f'
    assert event['languages'] == ['en']
    assert event['interpretations'] == ['de', 'pt-BR']
    assert event['participants'][0]['guid'] == '0e1d3b4c-1111-5a6b-8c9d-0123456789ab'
    duration = datetime.fromisoformat(event['end']) - datetime.fromisoformat(event['start'])
    assert duration == timedelta(minutes=30)
    assert_valid(validator, doc)


@pytest.mark.parametrize('changes', [
    {'language': 'pt-BR'},
    {'language': 'de, en'},
    {'code': 'ab12c'},
    {'type': 'Break'},
    {'room': None, 'location': 'Bar'},
    {'attachments': [{'url': '/media/slides.pdf'}]},
    {'persons': [{'name': 'X', 'code': 'abc12', 'meta': {'pronouns': 'they/them'}}]},
    {'do_not_record': True, 'flags': ['DO_NOT_STREAM']},
    {'meta': {'hub': {'kind': 'assembly'}}},
    {'links': [
        {'type': 'VIDEO_STREAM', 'url': 'https://cdn.example/s1.m3u8', 'mimeType': 'application/vnd.apple.mpegurl'},
        {'type': 'AUDIO_STREAM', 'url': 'https://cdn.example/s1.mp3'},
    ]},
    {'language': 'en', 'interpretations': ['de', 'pt-BR']},
    {'links': [{'type': 'interpretation', 'url': 'https://audio.c3lingo.org/', 'language': 'de, en'}]},
    {'attachments': [{'url': '/media/slides.pdf', 'title': 'Slides', 'language': 'en'}]},
    {'links': [{'guid': 'b9eb2dc6-a33e-5e58-a2e2-5b5f8e0e3a9f', 'relation': 'PREVIOUS'}]},
], ids=str)
def test_encoded_variants_are_valid(validator, democon, changes):
    first_event(democon).update(changes)
    assert_valid(validator, encode(democon))
