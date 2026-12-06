"""Run the python examples from voc/README.md so docs and API cannot drift apart.

Remote URLs in the examples are redirected to a local HTTP server, which serves the
schedule.json written by the Quick Start example and a small iCal file.
"""
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from voc import Schedule

README = Path(__file__).parent.parent / 'voc' / 'README.md'

ICS = '''BEGIN:VCALENDAR
VERSION:2.0
PRODID:test
BEGIN:VEVENT
UID:11111111-2222-4333-8444-555555555555
DTSTAMP:20241201T000000Z
DTSTART:20241225T100000Z
DTEND:20241225T110000Z
SUMMARY:Calendar Talk (lecture)
LOCATION:Main Hall
END:VEVENT
END:VCALENDAR
'''


def python_blocks():
    text = README.read_text()
    return [
        pytest.param(m.group(1), id=f'line-{text[:m.start()].count(chr(10)) + 1}')
        for m in re.finditer(r'```python\n(.*?)```', text, re.S)
    ]


BLOCKS = python_blocks()
QUICK_START = BLOCKS[0].values[0]


@pytest.fixture(scope='module')
def workdir(tmp_path_factory):
    """Directory containing the schedule.json written by the Quick Start example."""
    path = tmp_path_factory.mktemp('readme')
    run_in(path, QUICK_START)
    return path


@pytest.fixture(scope='module')
def server(workdir):
    schedule_json = (workdir / 'schedule.json').read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.endswith('/schedule.json'):
                body, content_type = schedule_json, 'application/json'
            elif self.path.endswith('.ics'):
                body, content_type = ICS.encode(), 'text/calendar'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{httpd.server_port}'
    httpd.shutdown()


def run_in(path, code, base_url=None, **namespace):
    if base_url:
        code = re.sub(r'https://[\w.-]*example\.com', base_url, code)
    import os
    cwd = os.getcwd()
    os.chdir(path)
    try:
        exec(code, namespace)
    finally:
        os.chdir(cwd)
    return namespace


def test_quick_start(workdir):
    schedule = Schedule.from_file(workdir / 'schedule.json')
    events = {e['title']: e for e in schedule.events()}
    assert events['Opening Keynote']['room'] == 'Main Hall'
    assert events['Soldering Workshop']['room'] == 'Workshop Room'


@pytest.mark.parametrize('code', BLOCKS[1:])
def test_readme_example_runs(code, workdir, server):
    template = Schedule.from_template('My Conference', 'mc24', 2024, 12, 25, 3, 'Europe/Berlin')
    run_in(workdir, code, server, template_schedule=template)
