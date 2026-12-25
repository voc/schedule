#!/usr/bin/env -S uv run
# -*- coding: UTF-8 -*-

from importlib import import_module
import inspect
import optparse
import os

from git import Repo

from ccc import Congress40C3
from shifts.export import export_shift_schedules
from voc import Logger
from voc.c3data import C3data
from voc.tools import (
    commit_changes_if_something_relevant_changed,
    git,
    write,
)

orga_assembly = import_module("ccc.40C3.orga_assembly")

xc3 = Congress40C3.ACRONYM
local = False

parser = optparse.OptionParser()
parser.add_option(
    "--task",
    "-t",
    action="append",
    dest="tasks",
    default=[],
    help="Task(s) to perform, repeatable; without -t this help is shown",
)
parser.add_option(
    "--plan",
    action="append",
    dest="plans",
    default=[],
    help="Shift plan class name for -t create_shift_schedules, repeatable; default: all",
)
parser.add_option("--online", action="store_true", dest="online", default=False)
parser.add_option(
    "--fail", action="store_true", dest="exit_when_exception_occours", default=local
)
parser.add_option("--stats", action="store_true", dest="only_stats", default=False)
parser.add_option("--git", action="store_true", dest="git", default=False)
parser.add_option("--debug", action="store_true", dest="debug", default=local)

log = Logger(__name__)
options, args = parser.parse_args()


def main():
    parser.print_help()
    print("\nAvailable tasks (use -t <task>, repeatable):")
    for name, fn in available_tasks().items():
        doc = (inspect.getdoc(fn) or "").split("\n")[0]
        print(f"  {name:<36} {doc}".rstrip())


def create_orga_assembly_schedule():
    """Orga Assembly schedule (team meetings & workshops) from the crew sessions xlsx."""
    orga_assembly.create_orga_assembly_schedule(log=log)


def create_shift_schedules(feeds: dict | None = None) -> dict[str, type]:
    """Export shift schedules for all 40C3 shift plans (or those selected via --plan)."""
    try:
        return export_shift_schedules(
            Congress40C3,
            selected_plans=options.plans,
            feeds=feeds,
            log=log,
        )
    except LookupError as e:
        parser.error(str(e))


def available_tasks():
    """Module-level functions callable as task, i.e. without arguments."""
    tasks = {}
    for name, obj in globals().items():
        if name.startswith("_") or name in ("main", "available_tasks"):
            continue
        if not inspect.isfunction(obj) or obj.__module__ != __name__:
            continue
        params = inspect.signature(obj).parameters.values()
        if any(p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in params):
            continue
        tasks[name] = obj
    return tasks


def cron():
    """Default run: fetch hub schedule, export, commit and update c3data."""
    global local
    conference = Congress40C3()
    local = conference.local
    # fahrplan = conference.main_cfp.schedule()
    voc = conference.voc.schedule()
    try:
        create_orga_assembly_schedule()
    except Exception as e:
        log.error(f"Orga assembly schedule failed: {e}")

    try:
        create_shift_schedules(feeds={Congress40C3.VOC_SCHEDULE: voc})
    except Exception as e:
        log.error(f"Shift schedules failed: {e}")

    try:
        everything = conference.hub.schedule()

        # to get proper a state, we first have to remove all event files from the previous run
        if not local or options.git:
            git("rm events/*  >/dev/null")
        os.makedirs("events", exist_ok=True)

        write("\nExporting... ")

        everything.export("everything")

        print("\nDone")
        print("  hub      version: " + everything.version())

    except Exception as e:
        log.error(f"An error occurred: {e}")
        exit(-1)

    if not local or options.git:
        commit_changes_if_something_relevant_changed(everything)
        # Attention: This method exits the script, if nothing relevant changed
        # TOOD: make this fact more obvious or refactor code

    if not local and "c3data" in conference.targets:
        print("\n== Updating c3data via API…")

        c3data = C3data(everything)
        c3data.process_changed_events(Repo("."), options)


if __name__ == "__main__":
    if len(options.tasks) == 0:
        main()
        exit(0)
    tasks = available_tasks()

    # Change to the xc3 directory (e.g. 40C3) if it exists
    if os.path.exists(xc3):
        os.chdir(xc3)

    for task in options.tasks:
        if task in tasks:
            tasks[task]()
        else:
            log.error(f" Unknown task '{task}', available: {', '.join(tasks)}")
            exit(-2)
