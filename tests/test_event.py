from datetime import datetime, timedelta

from voc import Event


def make_event(**kwargs):
    defaults = dict(
        start=datetime(2024, 12, 25, 10, 0),
        end=datetime(2024, 12, 25, 11, 0),
        guid='11111111-aaaa-4aaa-8aaa-111111111111',
        title='A',
    )
    return Event(**(defaults | kwargs))


def test_events_without_data_are_independent():
    a = make_event(guid='11111111-aaaa-4aaa-8aaa-111111111111', title='A', track='Track A')
    b = make_event(guid='22222222-bbbb-4bbb-8bbb-222222222222', title='B')

    assert a['guid'] == '11111111-aaaa-4aaa-8aaa-111111111111'
    assert a['title'] == 'A'
    assert a['track'] == 'Track A'
    assert b['guid'] == '22222222-bbbb-4bbb-8bbb-222222222222'
    assert b['title'] == 'B'
    assert b['track'] is None


def test_passed_data_dict_is_still_used():
    data = {
        'guid': '33333333-cccc-4ccc-8ccc-333333333333',
        'title': 'C',
        'date': '2024-12-25T10:00:00+01:00',
        'duration': '01:00',
        'room': 'Main Hall',
    }
    event = Event(data)

    assert event['guid'] == '33333333-cccc-4ccc-8ccc-333333333333'
    assert event['title'] == 'C'
    assert event['room'] == 'Main Hall'
    assert event.duration == timedelta(hours=1)
