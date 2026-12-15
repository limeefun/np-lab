"""Read and write DIMACS CNF files.

DIMACS CNF is the format SAT solvers and the SAT competitions exchange. A file
starts with an optional comment block, then a header line::

    p cnf <variables> <clauses>

and then one clause per line: non-zero literals, positive for ``x3`` and
negative for ``not x3``, terminated by a ``0``.

This module is the file-level pair around :func:`nplab.parse_dimacs` and
:func:`nplab.to_dimacs`, which do the text conversion. ``read``/``write`` take
a path or an open text file, so a formula can be handed to another solver and
read back::

    from nplab import read_dimacs_cnf, write_dimacs_cnf

    clauses = read_dimacs_cnf("instance.cnf")
    write_dimacs_cnf(clauses, "copy.cnf")
"""
from __future__ import annotations

import os
from typing import IO

from .sat import Clauses, parse_dimacs, to_dimacs

__all__ = [
    "dumps_dimacs_cnf",
    "loads_dimacs_cnf",
    "read_dimacs_cnf",
    "write_dimacs_cnf",
]


def loads_dimacs_cnf(text: str) -> Clauses:
    """Parse DIMACS CNF text into clauses.

    A ``p cnf`` header, when present, is checked against the literal and clause
    counts. Raises :class:`ValueError` naming the offending line for a bad
    header, a literal beyond the declared variable count, a clause with no
    terminating ``0``, or a clause count that disagrees with the header.
    """
    return parse_dimacs(text)


def dumps_dimacs_cnf(clauses: Clauses) -> str:
    """Serialize clauses to DIMACS CNF text, header and terminating zeros included."""
    return to_dimacs(clauses)


def read_dimacs_cnf(source: str | os.PathLike[str] | IO[str]) -> Clauses:
    """Read a DIMACS CNF file into clauses.

    ``source`` is a path or an open text file. A parse error is re-raised as a
    :class:`ValueError` prefixed with the file name, so a bad instance names the
    file as well as the line.
    """
    if isinstance(source, (str, os.PathLike)):
        path = os.fspath(source)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        try:
            return parse_dimacs(text)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from None
    return parse_dimacs(source.read())


def write_dimacs_cnf(clauses: Clauses, target: str | os.PathLike[str] | IO[str]) -> None:
    """Write clauses to ``target`` as DIMACS CNF: a path or an open text file."""
    text = dumps_dimacs_cnf(clauses)
    if isinstance(target, (str, os.PathLike)):
        with open(os.fspath(target), "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        target.write(text)
