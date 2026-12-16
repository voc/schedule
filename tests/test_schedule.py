from voc import Schedule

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
