"""Run the README Quick Start example so docs and API cannot drift apart."""
import re
from pathlib import Path

README = Path(__file__).parent.parent / 'voc' / 'README.md'


def quick_start_code():
    text = README.read_text()
    section = text.split('### Basic Schedule Creation', 1)[1]
    return re.search(r'```python\n(.*?)```', section, re.S).group(1)


def test_readme_quick_start_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    namespace = {}
    exec(quick_start_code(), namespace)

    schedule = namespace['schedule']
    events = {e['title']: e for e in schedule.events()}
    assert events['Opening Keynote']['room'] == 'Main Hall'
    assert events['Soldering Workshop']['room'] == 'Workshop Room'
    assert (tmp_path / 'schedule.json').exists()
