"""A small benchmark harness for np-lab's solvers and the third-party adapters.

The point is comparison on equal terms: every solver, whether np-lab's own or
one from :mod:`nplab.adapters`, is wrapped in the same interface and timed on
the same instances, and the result is one table.

A SAT solver implements ``name``, ``max_size`` and ``solve(clauses) ->
SATSolution``; a TSP solver implements ``name``, ``max_size`` and
``solve(matrix) -> TSPSolution``. ``max_size`` is the largest instance size the
solver is meant for (``None`` for no limit), so brute force can sit in the same
table without being run past the size where it stops being usable.

``proven`` is the honest column: a complete solver's answer is a proof, and a
heuristic's is not. A model returned by an incomplete search is checked, so a
satisfiable answer that verifies counts as proven even from WalkSAT.
"""
from __future__ import annotations

import os
import platform
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Protocol

from .sat import Clauses, check_sat
from .tsp import Matrix, is_valid_tour, tour_cost

__all__ = [
    "BuiltinSATSolver",
    "BuiltinTSPSolver",
    "Row",
    "SATSolution",
    "SATSolver",
    "TSPSolution",
    "TSPSolver",
    "benchmark_header",
    "format_markdown",
    "machine_info",
    "run_sat",
    "run_tsp",
    "timed",
]


@dataclass(frozen=True)
class SATSolution:
    """A SAT answer. ``satisfiable`` is None when an incomplete search found nothing."""

    satisfiable: bool | None
    model: dict[int, bool] | None
    proven: bool


@dataclass(frozen=True)
class TSPSolution:
    """A TSP answer: a tour cost and the tour itself, or neither when none was found."""

    cost: float | None
    tour: list[int] | None
    proven_optimal: bool


class SATSolver(Protocol):
    """A SAT solver the harness can time."""

    name: str
    max_size: int | None

    def solve(self, clauses: Clauses) -> SATSolution: ...


class TSPSolver(Protocol):
    """A TSP solver the harness can time."""

    name: str
    max_size: int | None

    def solve(self, matrix: Matrix) -> TSPSolution: ...


class BuiltinSATSolver:
    """Wrap one of np-lab's SAT functions in the harness interface."""

    def __init__(
        self,
        name: str,
        solve_fn: Callable[[Clauses], dict[int, bool] | None],
        proven: bool = True,
        max_size: int | None = None,
    ) -> None:
        self.name = name
        self.max_size = max_size
        self._solve_fn = solve_fn
        self._proven = proven

    def solve(self, clauses: Clauses) -> SATSolution:
        model = self._solve_fn(clauses)
        if model is not None:
            if not check_sat(clauses, model):
                raise ValueError(f"{self.name} returned a model that does not satisfy the formula")
            # A model that checks out is a proof of satisfiability, whoever found it.
            return SATSolution(satisfiable=True, model=model, proven=True)
        if self._proven:
            return SATSolution(satisfiable=False, model=None, proven=True)
        return SATSolution(satisfiable=None, model=None, proven=False)


class BuiltinTSPSolver:
    """Wrap one of np-lab's TSP functions in the harness interface."""

    def __init__(
        self,
        name: str,
        solve_fn: Callable[[Matrix], tuple[float, list[int]]],
        proven: bool = True,
        max_size: int | None = None,
    ) -> None:
        self.name = name
        self.max_size = max_size
        self._solve_fn = solve_fn
        self._proven = proven

    def solve(self, matrix: Matrix) -> TSPSolution:
        cost, tour = self._solve_fn(matrix)
        if not is_valid_tour(matrix, tour):
            raise ValueError(f"{self.name} returned an invalid tour")
        if abs(tour_cost(matrix, tour) - cost) > 1e-9:
            raise ValueError(f"{self.name} returned a cost that does not match its tour")
        return TSPSolution(cost=cost, tour=list(tour), proven_optimal=self._proven)


@dataclass(frozen=True)
class Row:
    """One line of the results table."""

    family: str
    size: int
    solver: str
    seconds: float
    answer: str
    proven: bool


def timed(solve: Callable[[], object]) -> tuple[object, float]:
    """Run ``solve`` once and return its result with the wall-clock seconds it took."""
    start = time.perf_counter()
    result = solve()
    return result, time.perf_counter() - start


def run_sat(family: str, clauses: Clauses, size: int, solvers: Sequence[SATSolver]) -> list[Row]:
    """Time every solver that fits ``size`` on one SAT instance.

    Two proven solvers that disagree raise ``ValueError``: on one instance at
    most one of them can be right, so a disagreement is a bug in the harness or
    in a solver, never a benchmark result.
    """
    rows: list[Row] = []
    proven_answer: str | None = None
    for solver in solvers:
        if solver.max_size is not None and size > solver.max_size:
            continue
        result, seconds = timed(partial(solver.solve, clauses))
        solution = _as_sat_solution(result)
        answer = "unknown" if solution.satisfiable is None else ("SAT" if solution.satisfiable else "UNSAT")
        if solution.proven and answer != "unknown":
            if proven_answer is not None and answer != proven_answer:
                raise ValueError(
                    f"{family} size {size}: {solver.name} says {answer} "
                    f"but another proven solver says {proven_answer}"
                )
            proven_answer = answer
        rows.append(Row(family, size, solver.name, seconds, answer, solution.proven))
    return rows


def run_tsp(family: str, matrix: Matrix, solvers: Sequence[TSPSolver]) -> list[Row]:
    """Time every solver that fits ``len(matrix)`` on one TSP instance."""
    rows: list[Row] = []
    size = len(matrix)
    proven_cost: str | None = None
    for solver in solvers:
        if solver.max_size is not None and size > solver.max_size:
            continue
        result, seconds = timed(partial(solver.solve, matrix))
        solution = _as_tsp_solution(result)
        if solution.tour is not None and not is_valid_tour(matrix, solution.tour):
            raise ValueError(f"{family} size {size}: {solver.name} returned an invalid tour")
        answer = "none" if solution.cost is None else f"{solution.cost:g}"
        if solution.proven_optimal:
            if proven_cost is not None and answer != proven_cost:
                raise ValueError(
                    f"{family} size {size}: {solver.name} proves {answer} "
                    f"but another proven solver proves {proven_cost}"
                )
            proven_cost = answer
        rows.append(Row(family, size, solver.name, seconds, answer, solution.proven_optimal))
    return rows


def _as_sat_solution(result: object) -> SATSolution:
    if not isinstance(result, SATSolution):
        raise TypeError(f"a SAT solver must return SATSolution, got {type(result).__name__}")
    return result


def _as_tsp_solution(result: object) -> TSPSolution:
    if not isinstance(result, TSPSolution):
        raise TypeError(f"a TSP solver must return TSPSolution, got {type(result).__name__}")
    return result


def machine_info() -> dict[str, str]:
    """The facts a reader needs to judge the timings: machine, Python, CPU count."""
    return {
        "machine": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "cpu_count": str(os.cpu_count() or 1),
    }


def benchmark_header(info: dict[str, str] | None = None) -> str:
    """The paragraph above the table: machine, method, and what the columns mean."""
    info = info if info is not None else machine_info()
    return (
        "Every number below was produced by one command, `python benchmarks/bench.py`, on one "
        f"machine: {info['machine']}, {info['processor']}, {info['cpu_count']} CPUs, "
        f"Python {info['python']} ({info['implementation']}). Each cell is a single run of one "
        "solver on one instance, timed with `time.perf_counter()`, so expect small variation "
        "between runs and larger differences on other hardware. Regenerate the table on your own "
        "machine with that command; `--quick` runs a small subset in a few seconds.\n\n"
        '"Proven optimal" means the answer is a proof: a complete solver\'s SAT or UNSAT, an '
        "exact search that reached the optimum, or a model checked against the formula. `no` "
        "means a heuristic answer that may be bettered; `unknown` means an incomplete search ran "
        "out of its budget without finding anything.\n"
    )


def format_markdown(
    rows: Sequence[Row],
    info: dict[str, str] | None = None,
    extra: dict[str, str] | None = None,
) -> str:
    """Render rows as a Markdown table, optionally followed by extra notes."""
    del info  # kept for symmetry with benchmark_header; the header carries the machine facts
    lines = [
        "| Instance family | Size | Solver | Time (s) | Answer | Proven optimal |",
        "| --- | ---: | --- | ---: | ---: | :---: |",
    ]
    for row in rows:
        proven = "yes" if row.proven else "no"
        lines.append(
            f"| {row.family} | {row.size} | {row.solver} | {row.seconds:.3f} | {row.answer} | {proven} |"
        )
    text = "\n".join(lines) + "\n"
    if extra:
        text += "\n" + "\n".join(f"- **{key}**: {value}" for key, value in extra.items()) + "\n"
    return text
