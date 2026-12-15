"""Read and write TSPLIB instances.

TSPLIB is the instance library and file format TSP solvers exchange. This
module covers the part np-lab's TSP solvers can use:

- ``EDGE_WEIGHT_TYPE: EUC_2D`` (and ``CEIL_2D``) with a ``NODE_COORD_SECTION``
  of ``<id> <x> <y>`` rows;
- ``EDGE_WEIGHT_TYPE: EXPLICIT`` with ``EDGE_WEIGHT_FORMAT`` ``FULL_MATRIX``,
  ``LOWER_DIAG_ROW`` or ``UPPER_ROW``.

Anything else (``GEO``, ``ATT``, ``EUC_3D``, sparse explicit formats) raises a
``ValueError`` that names the supported set instead of guessing. Every read
produces a distance matrix through :meth:`TSPLIBInstance.distance_matrix`, so
the result feeds ``nplab``'s solvers directly::

    from nplab import read_tsplib, write_tsplib, tsp_held_karp

    instance = read_tsplib("berlin52.tsp")
    cost, tour = tsp_held_karp(instance.distance_matrix())
    write_tsplib(instance, "copy.tsp")
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import IO

__all__ = [
    "TSPLIBInstance",
    "dumps_tsplib",
    "read_tsplib",
    "write_tsplib",
]

COORD_TYPES = ("EUC_2D", "CEIL_2D")
EXPLICIT_FORMATS = ("FULL_MATRIX", "LOWER_DIAG_ROW", "UPPER_ROW")
_SUPPORTED = (
    "EDGE_WEIGHT_TYPE EUC_2D or CEIL_2D with NODE_COORD_SECTION, or "
    "EXPLICIT with EDGE_WEIGHT_FORMAT FULL_MATRIX, LOWER_DIAG_ROW or UPPER_ROW"
)


def _nint(value: float) -> int:
    """TSPLIB's nint: round half up, not Python's round-half-to-even."""
    return math.floor(value + 0.5)


@dataclass(frozen=True)
class TSPLIBInstance:
    """One TSPLIB instance: its header fields, and either coordinates or a matrix."""

    name: str
    dimension: int
    edge_weight_type: str
    problem_type: str = "TSP"
    comment: str | None = None
    edge_weight_format: str | None = None
    coords: list[tuple[float, float]] | None = field(default=None, repr=False)
    matrix: list[list[float]] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.dimension < 1:
            raise ValueError("dimension must be at least 1")
        if self.coords is not None and len(self.coords) != self.dimension:
            raise ValueError(f"{len(self.coords)} coordinates for dimension {self.dimension}")
        if self.matrix is not None:
            if len(self.matrix) != self.dimension:
                raise ValueError(f"{len(self.matrix)} matrix rows for dimension {self.dimension}")
            for row in self.matrix:
                if len(row) != self.dimension:
                    raise ValueError("distance matrix must be square")

    @classmethod
    def from_matrix(
        cls,
        matrix: list[list[float]],
        name: str = "instance",
        comment: str | None = None,
    ) -> TSPLIBInstance:
        """Build an EXPLICIT FULL_MATRIX instance from a distance matrix.

        A symmetric matrix is written as ``TYPE: TSP``, an asymmetric one as
        ``TYPE: ATSP``, so a reader knows whether it can assume symmetry.
        """
        n = len(matrix)
        if n == 0:
            raise ValueError("distance matrix must have at least one city")
        for row in matrix:
            if len(row) != n:
                raise ValueError("distance matrix must be square")
        symmetric = all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n))
        return cls(
            name=name,
            dimension=n,
            edge_weight_type="EXPLICIT",
            problem_type="TSP" if symmetric else "ATSP",
            comment=comment,
            edge_weight_format="FULL_MATRIX",
            matrix=[[_number(value) for value in row] for row in matrix],
        )

    @classmethod
    def from_coords(
        cls,
        coords: list[tuple[float, float]],
        name: str = "instance",
        comment: str | None = None,
    ) -> TSPLIBInstance:
        """Build a two-dimensional EUC_2D instance from ``(x, y)`` points."""
        if not coords:
            raise ValueError("need at least one point")
        return cls(
            name=name,
            dimension=len(coords),
            edge_weight_type="EUC_2D",
            problem_type="TSP",
            comment=comment,
            coords=[(float(x), float(y)) for x, y in coords],
        )

    def distance_matrix(self) -> list[list[float]]:
        """The instance as a full distance matrix, the form nplab's solvers take.

        An EXPLICIT instance returns its matrix; a coordinate instance computes
        distances the way TSPLIB does: ``nint(sqrt(dx^2 + dy^2))`` for EUC_2D,
        ``ceil(sqrt(dx^2 + dy^2))`` for CEIL_2D.
        """
        if self.matrix is not None:
            return [list(row) for row in self.matrix]
        assert self.coords is not None  # one of the two is always set
        n = self.dimension
        round_fn = _nint if self.edge_weight_type == "EUC_2D" else math.ceil
        out: list[list[float]] = [[0] * n for _ in range(n)]
        for i in range(n):
            xi, yi = self.coords[i]
            for j in range(i + 1, n):
                xj, yj = self.coords[j]
                d = round_fn(math.sqrt((xi - xj) ** 2 + (yi - yj) ** 2))
                out[i][j] = out[j][i] = d
        return out


def _number(value: float) -> float:
    """Keep integral values as ints, so a written matrix reads back unchanged."""
    return int(value) if float(value).is_integer() else float(value)


def _format_number(value: float) -> str:
    number = _number(value)
    return str(number) if isinstance(number, int) else repr(number)


def parse_tsplib(text: str) -> TSPLIBInstance:
    """Parse TSPLIB text. See the module docstring for the supported subset."""
    name = "instance"
    problem_type = "TSP"
    comment: str | None = None
    dimension = 0
    edge_weight_type = ""
    edge_weight_format: str | None = None
    coord_rows: list[tuple[int, float, float]] = []
    weight_tokens: list[str] = []
    section: str | None = None

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("EOF"):
            break
        if section == "NODE_COORD_SECTION":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"line {number}: expected '<id> <x> <y>' in NODE_COORD_SECTION")
            try:
                coord_rows.append((int(parts[0]), float(parts[1]), float(parts[2])))
            except ValueError:
                raise ValueError(f"line {number}: expected '<id> <x> <y>' in NODE_COORD_SECTION") from None
            continue
        if section == "EDGE_WEIGHT_SECTION":
            weight_tokens.extend(line.split())
            continue
        if line.endswith("_SECTION"):
            section = line
            continue
        if ":" not in line:
            raise ValueError(f"line {number}: expected 'KEY: value'")
        key, _, value = line.partition(":")
        key = key.strip().upper()
        value = value.strip()
        if key == "NAME":
            name = value
        elif key == "TYPE":
            problem_type = value.upper()
        elif key == "COMMENT":
            comment = value
        elif key == "DIMENSION":
            try:
                dimension = int(value)
            except ValueError:
                raise ValueError(f"line {number}: DIMENSION must be an integer") from None
        elif key == "EDGE_WEIGHT_TYPE":
            edge_weight_type = value.upper()
        elif key == "EDGE_WEIGHT_FORMAT":
            edge_weight_format = value.upper()

    if dimension < 1:
        raise ValueError("missing DIMENSION")
    if edge_weight_type in COORD_TYPES:
        if not coord_rows:
            raise ValueError(f"EDGE_WEIGHT_TYPE {edge_weight_type} needs a NODE_COORD_SECTION")
        if len(coord_rows) != dimension:
            raise ValueError(f"declared dimension {dimension}, found {len(coord_rows)} coordinates")
        coord_rows.sort(key=lambda row: row[0])
        if [row[0] for row in coord_rows] != list(range(1, dimension + 1)):
            raise ValueError("node ids must run from 1 to DIMENSION")
        return TSPLIBInstance(
            name=name,
            dimension=dimension,
            edge_weight_type=edge_weight_type,
            problem_type=problem_type,
            comment=comment,
            coords=[(x, y) for _, x, y in coord_rows],
        )
    if edge_weight_type == "EXPLICIT":
        fmt = edge_weight_format or "FULL_MATRIX"
        if fmt not in EXPLICIT_FORMATS:
            raise ValueError(f"unsupported EDGE_WEIGHT_FORMAT {fmt}; supported: {_SUPPORTED}")
        try:
            weights = [float(tok) for tok in weight_tokens]
        except ValueError:
            raise ValueError("EDGE_WEIGHT_SECTION contains a non-numeric value") from None
        return TSPLIBInstance(
            name=name,
            dimension=dimension,
            edge_weight_type="EXPLICIT",
            problem_type=problem_type,
            comment=comment,
            edge_weight_format=fmt,
            matrix=_matrix_from_weights(weights, dimension, fmt),
        )
    raise ValueError(f"unsupported EDGE_WEIGHT_TYPE {edge_weight_type or '(missing)'}; supported: {_SUPPORTED}")


def _matrix_from_weights(weights: list[float], n: int, fmt: str) -> list[list[float]]:
    matrix: list[list[float]] = [[0] * n for _ in range(n)]
    if fmt == "FULL_MATRIX":
        if len(weights) != n * n:
            raise ValueError(f"FULL_MATRIX needs {n * n} values, found {len(weights)}")
        for i in range(n):
            matrix[i] = [_number(weights[i * n + j]) for j in range(n)]
        return matrix
    if fmt == "LOWER_DIAG_ROW":
        if len(weights) != n * (n + 1) // 2:
            raise ValueError(f"LOWER_DIAG_ROW needs {n * (n + 1) // 2} values, found {len(weights)}")
        k = 0
        for i in range(n):
            for j in range(i + 1):
                value = _number(weights[k])
                k += 1
                matrix[i][j] = matrix[j][i] = value
        return matrix
    if len(weights) != n * (n - 1) // 2:
        raise ValueError(f"UPPER_ROW needs {n * (n - 1) // 2} values, found {len(weights)}")
    k = 0
    for i in range(n):
        for j in range(i + 1, n):
            value = _number(weights[k])
            k += 1
            matrix[i][j] = matrix[j][i] = value
    return matrix


def dumps_tsplib(instance: TSPLIBInstance) -> str:
    """Serialize an instance to TSPLIB text."""
    lines = [f"NAME: {instance.name}", f"TYPE: {instance.problem_type}"]
    if instance.comment:
        lines.append(f"COMMENT: {instance.comment}")
    lines.append(f"DIMENSION: {instance.dimension}")
    lines.append(f"EDGE_WEIGHT_TYPE: {instance.edge_weight_type}")
    if instance.coords is not None:
        lines.append("NODE_COORD_SECTION")
        for index, (x, y) in enumerate(instance.coords, 1):
            lines.append(f"{index} {_format_number(x)} {_format_number(y)}")
    else:
        assert instance.matrix is not None  # one of the two is always set
        fmt = instance.edge_weight_format or "FULL_MATRIX"
        lines.append(f"EDGE_WEIGHT_FORMAT: {fmt}")
        lines.append("EDGE_WEIGHT_SECTION")
        for row in instance.matrix:
            lines.append(" ".join(_format_number(value) for value in row))
    lines.append("EOF")
    return "\n".join(lines) + "\n"


def read_tsplib(source: str | os.PathLike[str] | IO[str]) -> TSPLIBInstance:
    """Read a TSPLIB file. A parse error is a ``ValueError`` prefixed with the file name."""
    if isinstance(source, (str, os.PathLike)):
        path = os.fspath(source)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        try:
            return parse_tsplib(text)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from None
    return parse_tsplib(source.read())


def write_tsplib(instance: TSPLIBInstance, target: str | os.PathLike[str] | IO[str]) -> None:
    """Write an instance as TSPLIB: a path or an open text file."""
    text = dumps_tsplib(instance)
    if isinstance(target, (str, os.PathLike)):
        with open(os.fspath(target), "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        target.write(text)
