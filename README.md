# schedule

Mono-Repo with various scripts and a library to generate, convert and validate [schedule files](https://c3voc.de/wiki/schedule) for events which use the [frab conference system][frab-website], [pretalx](https://github.com/pretalx/pretalx), or every other system able to generate schedule.json or CSV files in the correct format.`

See branch
- `develop` for ongoing `schedule2` development
- `schedule2-beta` for current beta-X schema
- …

## Schedule formats and validator

The specs for the schedule formats live in [`validator/`](validator/):

| Format                                         | Spec                                                               | Validate with                                                                    |
| ---------------------------------------------- | ------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| schedule.json v2 (`schedule2`)                 | [`validator/json/schema2.json`](validator/json/schema2.json)       | `check-jsonschema --schemafile validator/json/schema2.json <file>`               |
| schedule.json v1                               | [`validator/json/schema.json`](validator/json/schema.json)         | `check-jsonschema --schemafile validator/json/schema.json <file>`                |
| schedule.xml                                   | [`validator/xsd/schedule.xml.xsd`](validator/xsd/schedule.xml.xsd) | `validator/xsd/validate_schedule_xml.sh <url-or-file>` (needs `xmllint`, `curl`) |

- `validator/xml/examples/` – is it's own repo at https://github.com/frab/schedule.xml
- `validator/json/examples/` – example files from frab, pretalx, the hub and halfnarp; `validator/json/validate_schedule_json.sh` checks them against both JSON schemas
- `validator/web_validator/` – small Ruby (Sinatra) web app to validate schedule xml files in the browser, which is deployed at https://c3voc.de/schedulexml/


`check-jsonschema` is installed with `pip install check-jsonschema` (or `uvx check-jsonschema …`)

See also the [schedule documentation in the C3VOC wiki](https://c3voc.de/wiki/schedule).

## Repository layout

- `validator/` – specs and validators for schedule files, see below and [`validator/xsd/README.md`](validator/xsd/README.md) for schedule.xml
- `docs/` – data flow diagrams of past congresses
- `voc/` – the Python library (published to PyPI as `c3voc-schedule-tools`): schedule model, pretalx/frab/webcal importers, export, c3data and hub sync – see [`voc/README.md`](voc/README.md)
- `schedule_<event>.py` – per-event scripts (e.g. `schedule_40C3.py`),
- converters like `csv2schedule_deu.py`, `wiki2schedule.py`, `schedule_json2xml.py

## Dependencies

XML is typically parsed and rendered with `lxml`, which all install options below include. Without it, the `voc` library falls back to Python's built-in `xml.etree.ElementTree`; some scripts (e.g. `wiki2schedule.py`) still need `lxml`.

<details>
<summary>Debian and similar (pip)</summary>

```bash
sudo apt-get install python python-pip python-lxml libxslt1-dev libxml2-utils
pip3 install -r requirements.txt
pip3 install --pre gql[aiohttp]
```

</details>

<details>
<summary>brew + poetry</summary>

```bash
brew install python3 poetry
poetry install
poetry env activate
```

If you have problems with `lxml` see https://stackoverflow.com/a/26544099/521791

</details>

<details>
<summary>brew + uv</summary>

```bash
brew install python uv
uv sync
source .venv/bin/activate
```

Install dev dependencies as well:

```bash
uv sync --group dev
```

You can also scripts with uv without activating the environment:

```bash
uv run python schedule_40C3.py
```

</details>

## Schema tests

Run the schedule schema tests locally:

```bash
python -m pip install pytest jsonschema
python -m pytest validator/json
```

The tests validate schedule2 JSON and JSONC examples and require network access
to retrieve the GeoJSON schema. GitHub Actions runs them and the JSON schema
checks for changes in `validator/json/` or the validation workflow, including
pull requests targeting any branch.

<details>
<summary>nix + uv</summary>

Get Python, uv and `xmllint` (for the validator) into a temporary shell and let uv
use the Python from nixpkgs instead of downloading its own build (those don't run on NixOS).
Any Python ≥3.13 works (`python313`, `python314`, …):

```bash
nix shell nixpkgs#python313 nixpkgs#uv nixpkgs#libxml2
# or without flakes: nix-shell -p python313 uv libxml2

export UV_PYTHON_PREFERENCE=only-system
uv sync
./schedule_40C3.py
```

</details>

## Local usage for 40C3

- https://c3voc.de/wiki/events:40c3:schedule – data flow and all export URLs
- https://events.ccc.de/congress/2026/hub/en/wiki/schedule/ – public overview of the schedule URLs
- Fahrplan (main halls): https://fahrplan.events.ccc.de/congress/2026/schedules/fahrplan.xml (also `fahrplan.json`, `fahrplan.v2.json`)
- merged schedule incl. assemblies and self-organized sessions: https://fahrplan.events.ccc.de/congress/2026/schedules/schedule.xml (also `schedule.json`, `schedule.v2.json`); use its room list for room names and guids

```bash
mkdir 40C3
./schedule_40C3.py -t create_shift_schedules
# or selected plan(s), e.g. offline build-up shifts:
./schedule_40C3.py -t create_shift_schedules --plan C3VocBuildup
```

Shift plans are declarative classes under `ccc/40C3/shifts/`: each declares a
unique identifier of at most 16 characters (or uses its class name), rooms,
family settings, scoped `filters`, and optional `parts`. Run the shift tests
with `uv run pytest tests/shifts -q`.

The Orga Assembly schedule (team meetings & workshops) needs the share URL of its spreadsheet in `.env`:

```bash
source .env   # export ORGA_MEETINGS_XLSX_URL=https://cloud.cccv.de/s/<token>/download
./schedule_40C3.py -t create_orga_assembly_schedule
```

## History

<details>
<summary>Notes on previous events</summary>

### 39C3

- https://c3voc.de/wiki/events:39c3:schedule

### 38C3

- https://c3voc.de/wiki/events:38c3:schedule
  ![Data flow @ 38C3](docs/data_flow_38C3.png)

### 37C3

- https://c3voc.de/wiki/events:37c3:schedule

### CCCamp23

- https://c3voc.de/wiki/events:camp23:schedule

### JEV22

- https://c3voc.de/wiki/events:jev22:schedule

### rC3_21

- https://c3voc.de/wiki/events:jahresendveranstaltung2021:schedule
- https://git.cccv.de/rc3/schedule-2021

### rC3

- https://c3voc.de/wiki/events:rc3:schedule
- https://git.cccv.de/rc3/schedule

### 36C3

see also:

- https://github.com/n0emis/36c3-guid-fixer/

### 34C3

see [docs/data_flow_34C3_v0.7.pdf](docs/data_flow_34C3_v0.7.pdf) to get an overview and talk to @saerdnaer aka Andi if you have questions.

</details>

[frab-website]: http://frab.github.io/frab/
