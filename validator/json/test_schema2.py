#!/usr/bin/env -S uv run --quiet --no-project --with pytest --with jsonschema pytest

"""Rule tests for schema2.json.

Each test starts from a valid example (hub = published schedule, halfnarp = DRAFT schedule),
changes one thing, and checks whether the schema accepts or rejects the result.

Run: ./test_schema2.py (needs uv), or: pip install pytest jsonschema && pytest validator/json
"""
import copy
import json
import re
import urllib.request
from functools import cache
from pathlib import Path

import jsonschema
import pytest
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

HERE = Path(__file__).parent
SCHEMA = json.loads((HERE / 'schema2.json').read_text())


@cache
def retrieve(uri):
    """Fetch remote $refs (e.g. the GeoJSON schema) explicitly instead of relying on jsonschema's deprecated implicit fetching."""
    with urllib.request.urlopen(uri) as response:
        return Resource.from_contents(json.load(response), default_specification=DRAFT7)


REGISTRY = Registry(retrieve=retrieve)
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA, registry=REGISTRY, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER)


# a JSON string (kept as is) or a // or /* */ comment (removed); strings come first, so `//` in URLs is kept
JSONC_TOKEN = re.compile(r'("(?:[^"\\]|\\.)*")|//[^\n]*|/\*.*?\*/', re.DOTALL)


def strip_comments(text):
    """Turn JSONC (JSON with // and /* */ comments) into plain JSON."""
    return JSONC_TOKEN.sub(lambda m: m.group(1) or '', text)


def load(name):
    text = (HERE / 'examples' / name).read_text()
    return json.loads(strip_comments(text) if name.endswith('.jsonc') else text)


@pytest.fixture
def published():
    return load('hub-schedule2.jsonc')


@pytest.fixture
def draft():
    return load('halfnarp-schedule2.json')


def messages(doc):
    """All error messages, including the ones nested in oneOf/anyOf branches."""
    def walk(errors):
        for e in errors:
            yield e.message
            yield from walk(e.context or [])
    return list(walk(VALIDATOR.iter_errors(doc)))


def assert_valid(doc):
    errors = list(VALIDATOR.iter_errors(doc))
    assert not errors, '\n'.join(f'{e.json_path}: {e.message[:200]}' for e in errors)


def assert_invalid(doc, expected):
    msgs = messages(doc)
    assert msgs, 'expected validation errors, got none'
    assert any(expected in m for m in msgs), f'{expected!r} not in:\n' + '\n'.join(m[:200] for m in msgs)


def test_strip_comments_keeps_strings():
    text = '{"url": "https://example.org/a/*b*/", // line\n /* block\n */ "t": "say \\"//\\""}'
    assert json.loads(strip_comments(text)) == {'url': 'https://example.org/a/*b*/', 't': 'say "//"'}


def test_schema_is_valid_draft2020_12():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


@pytest.mark.parametrize('name', sorted(p.name for p in (HERE / 'examples').glob('*-schedule2.json*')))
def test_examples_are_valid(name):
    assert_valid(load(name))


# --- schedule.state / persons ------------------------------------------------

def test_published_schedule_requires_persons(published):
    del published['schedule']['persons']
    assert_invalid(published, "'persons' is a required property")


def test_draft_schedule_may_omit_persons(draft):
    draft['schedule'].pop('persons', None)
    assert_valid(draft)


def test_unknown_schedule_state_is_rejected(published):
    published['schedule']['state'] = 'FOO'
    assert_invalid(published, "'FOO' is not one of")


# --- room / location -----------------------------------------------------------

def test_published_event_requires_room_or_location(published):
    del published['schedule']['events'][0]['room']
    assert_invalid(published, "'room' is a required property")


def test_published_event_with_location_instead_of_room_is_valid(published):
    event = published['schedule']['events'][0]
    del event['room']
    event['location'] = {'name': 'Bar'}
    assert_valid(published)


def test_event_must_not_have_room_and_location(published):
    published['schedule']['events'][0]['location'] = {'name': 'Bar'}
    assert_invalid(published, 'should not be valid under')


def test_draft_schedule_events_need_no_room(draft):
    assert all('room' not in e and 'location' not in e for e in draft['schedule']['events'])
    assert_valid(draft)


def test_draft_event_in_published_schedule_needs_no_room(published):
    event = published['schedule']['events'][0]
    del event['room']
    event['state'] = 'DRAFT'
    assert_valid(published)


def test_room_rule_does_not_depend_on_event_level_check(published):
    """PublishedEvent alone must enforce room/location, so Event needs no own if/then for it."""
    schema = copy.deepcopy(SCHEMA)
    rule = schema['definitions']['Event']['allOf'][0]
    rule.pop('if', None)
    rule.pop('then', None)
    del published['schedule']['events'][0]['room']
    errors = jsonschema.Draft202012Validator(schema, registry=REGISTRY).iter_errors(published)

    def walk(errs):
        for e in errs:
            yield e.message
            yield from walk(e.context or [])
    assert "'room' is a required property" in list(walk(errors))


# --- links / participants / languages -------------------------------------------

def test_published_event_requires_links(published):
    del published['schedule']['events'][0]['links']
    assert_invalid(published, "'links' is a required property")


def test_draft_event_may_omit_links(draft):
    draft['schedule']['events'][0].pop('links', None)
    assert_valid(draft)


def test_published_participant_requires_guid(published):
    del published['schedule']['events'][0]['participants'][0]['guid']
    assert_invalid(published, "'guid' is a required property")


def test_guid_must_be_uuid(published):
    """The uuid format is only defined from draft 2019-09 on, so this also guards the draft version."""
    published['schedule']['events'][0]['guid'] = 'not-a-uuid'
    assert_invalid(published, "is not a 'uuid'")


def test_draft_participant_may_omit_guid(draft):
    for p in draft['schedule']['events'][0]['participants']:
        p.pop('guid', None)
    assert_valid(draft)


def test_published_event_requires_languages(published):
    del published['schedule']['events'][0]['languages']
    assert_invalid(published, "'languages' is a required property")


def test_languages_may_be_null(published):
    published['schedule']['events'][0]['languages'] = None
    assert_valid(published)


def test_languages_must_be_list_of_codes(published):
    published['schedule']['events'][0]['languages'] = 'en'
    assert_invalid(published, "'en' is not of type 'array', 'null'")


def test_draft_event_may_omit_languages(draft):
    draft['schedule']['events'][0].pop('languages', None)
    assert_valid(draft)


def test_interpretations_may_be_null(published):
    published['schedule']['events'][0]['interpretations'] = None
    assert_valid(published)


def test_interpretations_must_be_language_tags(published):
    published['schedule']['events'][0]['interpretations'] = ['Deutsch']
    assert_invalid(published, "does not match")


def test_interpretations_must_be_unique(published):
    published['schedule']['events'][0]['interpretations'] = ['de', 'de']
    assert_invalid(published, 'has non-unique elements')


# --- meta events -----------------------------------------------------------------

def test_meta_event_in_published_schedule_needs_no_links_or_room(published):
    published['schedule']['events'].append({
        'type': 'BREAK',
        'title': 'Lunch',
        'start': '2024-12-27T12:00:00+01:00',
        'end': '2024-12-27T13:00:00+01:00',
    })
    assert_valid(published)


# --- event state -------------------------------------------------------------------

def test_unknown_event_state_is_rejected(published):
    published['schedule']['events'][0]['state'] = 'FOO'
    assert_invalid(published, "'FOO' is not valid under any of the given schemas")


# --- meta ---------------------------------------------------------------------------

@pytest.mark.parametrize('obj', [
    lambda d: d['schedule']['conference'],
    lambda d: d['schedule']['events'][0],
    lambda d: d['schedule']['events'][0]['participants'][0],
    lambda d: d['schedule']['persons'][0],
], ids=['conference', 'event', 'participant', 'person'])
def test_meta_accepts_any_keys(published, obj):
    obj(published)['meta'] = {'pretalx': {'answers': [1, 2]}, 'foo': 'bar'}
    assert_valid(published)


def test_meta_must_be_an_object(published):
    published['schedule']['events'][0]['meta'] = ['foo']
    assert_invalid(published, "is not of type 'object'")


def test_unknown_event_field_outside_meta_is_still_rejected(published):
    published['schedule']['events'][0]['foo'] = 'bar'
    assert_invalid(published, 'Additional properties are not allowed')


# --- flags --------------------------------------------------------------------------

@pytest.mark.parametrize('flags', [[], ['DO_NOT_RECORD'], ['DO_NOT_RECORD', 'DO_NOT_STREAM'], ['FOO2']])
def test_flags_are_valid(published, flags):
    published['schedule']['events'][0]['flags'] = flags
    assert_valid(published)


@pytest.mark.parametrize('flag', ['do_not_record', 'Do_Not_Record', 'DO-NOT-RECORD', '_FOO', 'FOO_', ''])
def test_flags_must_be_upper_snake_case(published, flag):
    published['schedule']['events'][0]['flags'] = [flag]
    assert_invalid(published, 'is not valid under any of the given schemas')


def test_flags_must_be_unique(published):
    published['schedule']['events'][0]['flags'] = ['DO_NOT_RECORD', 'DO_NOT_RECORD']
    assert_invalid(published, 'non-unique elements')


def test_flags_must_be_an_array(published):
    published['schedule']['events'][0]['flags'] = 'DO_NOT_RECORD'
    assert_invalid(published, "is not of type 'array'")


# --- start / end / duration --------------------------------------------------------

def test_duration_with_start_and_end_is_rejected(published):
    published['schedule']['events'][0]['duration'] = 'PT30M'
    assert_invalid(published, 'False schema does not allow')


def test_duration_requires_pre_schedule_state(draft):
    del draft['schedule']['events'][0]['state']
    assert_invalid(draft, "'state' is a required property")


def test_duration_with_confirmed_state_is_rejected(draft):
    draft['schedule']['events'][0]['state'] = 'CONFIRMED'
    assert_invalid(draft, "is not one of ['DRAFT', 'SUBMITTED', 'WITHDRAWN', 'ACCEPTED', 'REJECTED']")


def test_duration_with_withdrawn_state_is_valid(draft):
    draft['schedule']['events'][0]['state'] = 'WITHDRAWN'
    assert_valid(draft)


def test_duration_must_be_iso8601(draft):
    draft['schedule']['events'][0]['duration'] = '00:40'
    assert_invalid(draft, 'does not match')


# --- date-time values -----------------------------------------------------------

DATETIME_FIELDS = [
    ('conference', lambda d: d['schedule']['conference']),
    ('day', lambda d: d['schedule']['conference']['days'][0]),
    ('event', lambda d: d['schedule']['events'][0]),
]


@pytest.mark.parametrize('value', ['2025-12-27T10:30:00+01:00', '2025-12-27T09:30:00Z', '2025-12-27T10:30:00.250-05:00'])
@pytest.mark.parametrize('field', [f[1] for f in DATETIME_FIELDS], ids=[f[0] for f in DATETIME_FIELDS])
def test_datetime_with_offset_is_valid(published, field, value):
    field(published)['start'] = value
    assert_valid(published)


@pytest.mark.parametrize('value', [
    '2025-12-27T10:30:00',        # no offset
    '2025-12-27',                 # date only
    '2025-12-27T10:30+01:00',     # no seconds
    '2025-12-27 10:30:00+01:00',  # space instead of T
    '2025-12-27T10:30:00+0100',   # offset without colon
])
@pytest.mark.parametrize('field', [f[1] for f in DATETIME_FIELDS], ids=[f[0] for f in DATETIME_FIELDS])
def test_datetime_without_offset_is_rejected(published, field, value):
    field(published)['start'] = value
    assert_invalid(published, 'does not match')


# --- conference / room links -------------------------------------------------------

@pytest.fixture
def streaming():
    return load('fahrplan-40c3-schedule2.json')


def test_conference_links_are_valid(streaming):
    types = {link['type'] for link in streaming['schedule']['conference']['links']}
    assert {'BLOG', 'SCHEDULE', 'VOLUNTEER', 'MEDIA', 'SUPPORT'} <= types
    assert_valid(streaming)


def test_room_links_include_livestreams(streaming):
    room = streaming['schedule']['conference']['rooms'][0]
    types = {link['type'] for link in room['links']}
    assert {'WEB', 'LIVESTREAM', 'VIDEO_STREAM', 'AUDIO_STREAM'} <= types
    assert_valid(streaming)


@pytest.mark.parametrize('kind', ['VIDEO_STREAM', 'AUDIO_STREAM'])
def test_stream_link_requires_mime_type(streaming, kind):
    link = next(link for link in streaming['schedule']['conference']['rooms'][0]['links'] if link['type'] == kind)
    del link['mimeType']
    assert_invalid(streaming, "'mimeType' is a required property")


def test_web_link_may_omit_mime_type(streaming):
    link = streaming['schedule']['conference']['rooms'][0]['links'][0]
    assert link['type'] == 'WEB' and 'mimeType' not in link
    assert_valid(streaming)


def test_mime_type_must_look_like_a_media_type(streaming):
    streaming['schedule']['conference']['rooms'][0]['links'][2]['mimeType'] = 'hls'
    assert_invalid(streaming, 'does not match')


def test_mime_type_may_carry_parameters(streaming):
    streaming['schedule']['conference']['rooms'][0]['links'][2]['mimeType'] = 'application/vnd.apple.mpegurl; codecs="avc1.640028,mp4a.40.2"'
    assert_valid(streaming)


def test_unknown_link_type_is_rejected(streaming):
    streaming['schedule']['conference']['links'][0]['type'] = 'FOO'
    assert_invalid(streaming, "'FOO' is not valid under any of the given schemas")


@pytest.mark.parametrize('value', ['EXCLUSIVE', 'CONCURRENT'])
def test_room_scheduling_is_valid(streaming, value):
    streaming['schedule']['conference']['rooms'][0]['features'] = {'scheduling': value}
    assert_valid(streaming)


def test_unknown_room_scheduling_is_rejected(streaming):
    streaming['schedule']['conference']['rooms'][0]['features'] = {'scheduling': 'PARALLEL'}
    assert_invalid(streaming, "'PARALLEL' is not valid under any of the given schemas")


def test_unknown_room_property_is_still_rejected(streaming):
    streaming['schedule']['conference']['rooms'][0]['streams'] = []
    assert_invalid(streaming, "Additional properties are not allowed ('streams' was unexpected)")


def test_link_languages_are_allowed(streaming):
    link = next(link for link in streaming['schedule']['conference']['rooms'][0]['links'] if link['type'] == 'AUDIO_STREAM')
    link['languages'] = ['pt-BR']
    assert_valid(streaming)


@pytest.mark.parametrize('value', [['en-US', 'de', 'es'], ['de'], None])
def test_link_languages_may_list_several_languages_or_be_null(streaming, value):
    streaming['schedule']['conference']['rooms'][0]['links'][0]['languages'] = value
    assert_valid(streaming)


@pytest.mark.parametrize('value, message', [
    ('de', "is not of type 'array', 'null'"),
    ('en-US, de, es', "is not of type 'array', 'null'"),
    ([], 'should be non-empty'),
    (['de', 'de'], 'has non-unique elements'),
])
def test_link_languages_must_be_a_non_empty_unique_list(streaming, value, message):
    streaming['schedule']['conference']['rooms'][0]['links'][0]['languages'] = value
    assert_invalid(streaming, message)


@pytest.mark.parametrize('value', ['German', 'EN', 'de;q=0.9'])
def test_link_languages_must_be_bcp47(streaming, value):
    streaming['schedule']['conference']['rooms'][0]['links'][0]['languages'] = [value]
    assert_invalid(streaming, 'does not match')


def test_link_singular_language_is_rejected(streaming):
    streaming['schedule']['conference']['rooms'][0]['links'][0]['language'] = 'de'
    assert_invalid(streaming, "Additional properties are not allowed ('language' was unexpected)")
