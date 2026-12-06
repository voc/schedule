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
