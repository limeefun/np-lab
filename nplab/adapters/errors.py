"""The error raised when an optional adapter dependency is missing."""
from __future__ import annotations


class MissingDependency(ImportError):
    """An optional third-party solver package is not installed.

    The message names the package and the command that installs it, so a user
    who hits this knows what to do without reading the source.
    """
