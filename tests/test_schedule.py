import pytest

from voc import Room, Schedule

ROOMS = [
    {'name': 'Main Hall', 'guid': '67D04C40-B35A-496A-A31C-C0F3FF63DAB7'},
    {'name': 'Workshop Room', 'guid': '5564FBA9-DBB5-4B6B-A0F0-CCF6C9F1EBD7'},
]


def make_schedule():
    return Schedule.from_template('My Conference', 'mc24', 2024, 12, 25, 3, 'Europe/Berlin')


def test_add_rooms_without_context():
    schedule = make_schedule()
    schedule.add_rooms([dict(r) for r in ROOMS])

    assert schedule.rooms() == ['Main Hall', 'Workshop Room']
    assert all('location' not in r for r in schedule.rooms(mode='dicts'))


def test_add_rooms_with_location_context():
    schedule = make_schedule()
    schedule.add_rooms([dict(r) for r in ROOMS], {'location': 'Hamburg'})

    assert [r['location'] for r in schedule.rooms(mode='dicts')] == ['Hamburg', 'Hamburg']


def test_add_room_without_guid_uses_derived_uid():
    schedule = make_schedule()
    room = Room(name='Unpinned Room')

    schedule.add_room(room)
    schedule.add_room(room)

    assert schedule.room(name=room.name)['guid'] == room.uid
    assert len(schedule.rooms(mode='dicts')) == 1
    assert f'<room name="{room.name}" guid="{room.uid}"/>' in schedule.xml()


def test_rename_room_without_guid_uses_derived_uid():
    schedule = make_schedule()
    schedule.add_room(Room(guid='old-guid', name='Old Room'))
    replacement = Room(name='New Room')

    schedule.rename_rooms({'Old Room': replacement})

    assert schedule.room(name=replacement.name)['guid'] == replacement.uid
    assert f'guid="{replacement.uid}"' in schedule.xml()


def test_add_event_to_schedule_loaded_from_json(tmp_path):
    from datetime import datetime
    from voc import Event, Room
    from voc.schedule import ScheduleDay

    schedule = make_schedule()
    schedule.add_rooms([dict(r) for r in ROOMS])
    schedule.export(str(tmp_path / 'schedule.json'))

    loaded = Schedule.from_file(tmp_path / 'schedule.json')
    assert all(isinstance(day, ScheduleDay) for day in loaded.days())

    loaded.add_event(Event(
        guid='44444444-0000-4000-8000-444444444444',
        title='Late addition',
        start=datetime.fromisoformat('2024-12-26T12:00:00+01:00'),
        end=datetime.fromisoformat('2024-12-26T13:00:00+01:00'),
        room=Room.from_dict(loaded.room(name='Main Hall')),
    ))
    assert [e['title'] for e in loaded.events()] == ['Late addition']


def test_xsd_path_does_not_depend_on_calling_script():
    from pathlib import Path
    import voc.schedule

    repo = Path(voc.schedule.__file__).resolve().parent.parent
    assert Path(voc.schedule.xsd_file) == repo / 'validator' / 'xsd' / 'schedule.xml.xsd'
    assert Path(voc.schedule.xsd_file).exists()


def test_exported_xml_of_loaded_schedule_has_one_generator(tmp_path):
    schedule = make_schedule()
    schedule.add_rooms([dict(r) for r in ROOMS])
    schedule.export(str(tmp_path / 'schedule.json'))

    loaded = Schedule.from_file(tmp_path / 'schedule.json')
    assert loaded.xml().count('<generator') == 1
    assert loaded.json()['generator'] == loaded.generator
    assert 'generator' not in loaded.json()['schedule']


def test_generator_info_without_version(monkeypatch):
    from voc import tools

    monkeypatch.setattr(tools, 'get_version', lambda: None)
    schedule = make_schedule()
    assert '<generator name=' in schedule.xml()
    assert 'version' not in tools.generator_info()


# --- XML declaration (#40) ------------------------------------------------------------

XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n'


def schedule_with_umlauts():
    schedule = make_schedule()
    schedule['conference']['title'] = 'Kongress für Schöne Grüße'
    return schedule


@pytest.fixture(params=['lxml', 'stdlib'])
def xml_backend(request, monkeypatch):
    if request.param == 'lxml':
        pytest.importorskip('lxml')
    else:
        import xml.etree.ElementTree as stdlib_et

        import voc.schedule
        monkeypatch.setattr(voc.schedule, 'HAS_LXML', False)
        monkeypatch.setattr(voc.schedule, 'ET', stdlib_et)
    return request.param


def test_xml_string_starts_with_declaration(xml_backend):
    xml = schedule_with_umlauts().xml()
    assert xml.startswith(XML_DECLARATION)
    assert xml.count('<?xml') == 1
    assert 'Kongress für Schöne Grüße' in xml


def test_xml_bytes_are_utf8_with_declaration(xml_backend):
    xml = schedule_with_umlauts().xml('bytes')
    assert xml.startswith(XML_DECLARATION.encode())
    assert xml.count(b'<?xml') == 1
    assert 'Kongress für Schöne Grüße'.encode() in xml


def test_exported_xml_file_is_utf8_with_declaration(xml_backend, tmp_path):
    import xml.etree.ElementTree as stdlib_et

    schedule_with_umlauts().export(str(tmp_path / 'schedule.xml'))
    content = (tmp_path / 'schedule.xml').read_bytes()
    assert content.startswith(XML_DECLARATION.encode())
    assert stdlib_et.fromstring(content).find('conference/title').text == 'Kongress für Schöne Grüße'


# --- interpretations (schedule.xml.xsd: <recording><audios>) and conference links -------

def schedule_with_interpretations(**event_changes):
    import json
    from pathlib import Path

    doc = json.loads((Path(__file__).parent.parent / 'validator' / 'json' / 'examples' / 'pretalx-democon.json').read_text())
    doc['schedule']['conference']['links'] = [
        {'url': 'https://audio.c3lingo.org/', 'type': 'interpretation', 'title': 'c3lingo audio relay', 'language': 'de, en'},
    ]
    event = next(e for day in doc['schedule']['conference']['days'] for evs in day['rooms'].values() for e in evs)
    event.update({'language': 'en', 'interpretations': ['de', 'pt-BR'], **event_changes})
    return Schedule(json=doc), event


def find_event(xml, guid):
    import xml.etree.ElementTree as stdlib_et

    root = stdlib_et.fromstring(xml.encode())
    return root, next(e for e in root.iter('event') if e.get('guid') == guid)


def test_xml_interpretations_become_audio_channels(xml_backend):
    schedule, event = schedule_with_interpretations()
    root, node = find_event(schedule.xml(), event['guid'])
    assert node.find('interpretations') is None
    assert [(a.get('type'), a.get('language')) for a in node.findall('recording/audios/audio')] == [
        ('original', None), ('interpretation', 'de'), ('interpretation', 'pt-BR'),
    ]
    assert node.find('recording/optout').text == ('true' if event.get('do_not_record') else 'false')


def test_xml_interpretations_without_do_not_record_add_recording(xml_backend):
    schedule, event = schedule_with_interpretations()
    event.pop('do_not_record', None)
    event.pop('recording_license', None)
    root, node = find_event(schedule.xml(), event['guid'])
    assert len(node.findall('recording')) == 1
    assert node.find('recording/optout').text == 'false'
    assert len(node.findall('recording/audios/audio')) == 3


def test_xml_event_without_interpretations_has_no_audios(xml_backend):
    schedule, event = schedule_with_interpretations(interpretations=None)
    root, node = find_event(schedule.xml(), event['guid'])
    assert node.find('recording/audios') is None


def test_xml_conference_links_are_wrapped(xml_backend):
    schedule, event = schedule_with_interpretations()
    root, _ = find_event(schedule.xml(), event['guid'])
    links = root.findall('conference/links/link')
    assert [(link.get('href'), link.get('type'), link.get('language'), link.text) for link in links] == [
        ('https://audio.c3lingo.org/', 'interpretation', 'de, en', 'c3lingo audio relay'),
    ]
    assert root.find('conference/link') is None


def test_xml_with_interpretations_is_valid(xml_backend, tmp_path):
    import shutil
    import subprocess

    import voc.schedule

    if not shutil.which('xmllint'):
        pytest.skip('needs xmllint')
    schedule, event = schedule_with_interpretations()
    (tmp_path / 'schedule.xml').write_text(schedule.xml())
    result = subprocess.run(['xmllint', '--noout', '--schema', voc.schedule.xsd_file, str(tmp_path / 'schedule.xml')], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
