"""The generator element belongs to the root of schedule.json, next to $schema and schedule (#167)."""
import copy
import json
from pathlib import Path

import pytest

from voc import tools
from voc.schedule import Schedule, ScheduleEncoder

JSON_DIR = Path(__file__).parent.parent / 'validator' / 'json'
GENERATOR = {'name': 'voc/schedule/test', 'version': 'abcde'}


@pytest.fixture
def doc():
    return json.loads((JSON_DIR / 'examples' / 'pretalx-democon.json').read_text())


@pytest.fixture(autouse=True)
def generator_info(monkeypatch):
    monkeypatch.setattr(tools, 'generator_info', lambda: dict(GENERATOR))


def test_generator_is_at_root(doc):
    out = Schedule(json=doc).json()
    assert list(out) == ['$schema', 'generator', 'schedule']
    assert out['generator'] == GENERATOR
    assert 'generator' not in out['schedule']


def test_loaded_root_generator_is_kept(doc):
    doc['generator'] = {'name': 'pretalx', 'version': '2026.1.2'}
    out = Schedule(json=doc).json()
    assert out['generator'] == {'name': 'pretalx', 'version': '2026.1.2'}
    assert 'generator' not in out['schedule']


def test_loaded_nested_generator_moves_to_root(doc):
    """Older exports of this library put the generator into schedule."""
    doc.pop('generator', None)
    doc['schedule']['generator'] = {'name': 'voc/schedule/gpn', 'version': 'cfdc5'}
    source = copy.deepcopy(doc)
    out = Schedule(json=doc).json()
    assert out['generator'] == {'name': 'voc/schedule/gpn', 'version': 'cfdc5'}
    assert 'generator' not in out['schedule']
    assert doc == source


def test_reset_generator(doc):
    doc['generator'] = {'name': 'pretalx', 'version': '2026.1.2'}
    schedule = Schedule(json=doc)
    schedule.reset_generator()
    assert schedule.json()['generator'] == GENERATOR


def test_copy_keeps_generator(doc):
    doc['generator'] = {'name': 'pretalx', 'version': '2026.1.2'}
    assert Schedule(json=doc).copy('Room A').json()['generator'] == {'name': 'pretalx', 'version': '2026.1.2'}


def test_json_string_contains_root_generator(doc):
    out = json.loads(Schedule(json=doc).json('string'))
    assert out['generator'] == GENERATOR
    assert 'generator' not in out['schedule']


def test_export_writes_root_generator(doc, tmp_path):
    Schedule(json=doc).export(str(tmp_path / 'out.json'))
    out = json.loads((tmp_path / 'out.json').read_text())
    assert out['generator'] == GENERATOR
    assert 'generator' not in out['schedule']


def test_xml_has_one_generator(doc):
    pytest.importorskip('lxml')
    doc['schedule']['generator'] = {'name': 'voc/schedule/gpn', 'version': 'cfdc5'}
    root = Schedule(json=doc).xml('etree')
    generators = root.findall('.//generator')
    assert len(generators) == 1
    assert generators[0].getparent() is root
    assert generators[0].attrib == {'name': 'voc/schedule/gpn', 'version': 'cfdc5'}


def test_json_is_valid_against_schema(doc):
    jsonschema = pytest.importorskip('jsonschema')
    schema = json.loads((JSON_DIR / 'schema.json').read_text())
    out = json.loads(json.dumps(Schedule(json=doc).json(), cls=ScheduleEncoder))
    errors = list(jsonschema.Draft6Validator(schema).iter_errors(out))
    assert not errors, '\n'.join(f'{e.json_path}: {e.message[:200]}' for e in errors)
