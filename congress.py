"""Compatibility shim re-exporting Congress, Congress_HMC (Congress40C3), and HMC."""

from ccc import Congress
from ccc import Congress40C3 as Congress_HMC
from ccc import congress as _congress
from locations.hmc import HMC

__all__ = ["HMC", "Congress", "Congress_HMC"]


def __getattr__(name: str):
    # Congress sets these globals when an instance prepares output directories.
    if name in ("output_dir", "secondary_output_dir", "local"):
        return getattr(_congress, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
