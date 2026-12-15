"""Adapter around OR-tools' CP-SAT solver for benchmarking TSP.

OR-tools is not vendored or copied: this module imports it when you create an
adapter and raises :class:`nplab.adapters.MissingDependency` with the install
command when it is absent. The adapter presents CP-SAT through the same
``solve(matrix) -> TSPSolution`` interface np-lab's own solvers use, so
:func:`nplab.benchmark.run_tsp` treats both identically.

CP-SAT works in integers, so the distance matrix must be integer-valued (TSPLIB
``EUC_2D`` distances and :func:`nplab.random_euclidean` both are). A matrix with
fractional distances raises ``ValueError`` rather than being silently rounded,
because rounding would change the problem and any "proven optimal" claim with it.
"""
from __future__ import annotations

from typing import Any

from ..benchmark import TSPSolution
from ..tsp import Matrix, is_valid_tour, tour_cost
from .errors import MissingDependency

__all__ = ["ORToolsTSPSolver"]


def _import_cp_model() -> Any:
    try:
        from ortools.sat.python import cp_model
    except ImportError as exc:
        raise MissingDependency(
            "OR-tools is not installed. Install the optional dependencies with "
            "`pip install np-hard-lab[adapters]`, or just OR-tools with `pip install ortools`."
        ) from exc
    return cp_model


def _integer_costs(matrix: Matrix) -> list[list[int]]:
    costs: list[list[int]] = []
    for row in matrix:
        out: list[int] = []
        for value in row:
            if float(value) != int(value):
                raise ValueError(
                    "the OR-tools adapter needs integer edge weights; "
                    f"got {value!r}. Use TSPLIB EUC_2D distances or nplab.random_euclidean."
                )
            out.append(int(value))
        costs.append(out)
    return costs


class ORToolsTSPSolver:
    """CP-SAT with a circuit constraint, behind np-lab's TSP solver interface.

    ``proven_optimal`` is True only when CP-SAT reports ``OPTIMAL``. If the time
    limit cuts the search short the answer is kept but marked unproven, which is
    what the benchmark table then shows.
    """

    def __init__(self, time_limit: float = 10.0, workers: int = 1) -> None:
        self.time_limit = time_limit
        self.workers = workers
        self.name = "ortools:cpsat"
        self.max_size: int | None = None
        self._cp_model = _import_cp_model()

    def solve(self, matrix: Matrix) -> TSPSolution:
        n = len(matrix)
        if n == 0:
            raise ValueError("distance matrix must have at least one city")
        costs = _integer_costs(matrix)
        if n == 1:
            return TSPSolution(cost=0.0, tour=[0, 0], proven_optimal=True)
        cp_model = self._cp_model
        model = cp_model.CpModel()
        arc: dict[tuple[int, int], Any] = {}
        for i in range(n):
            for j in range(n):
                if i != j:
                    arc[i, j] = model.NewBoolVar(f"x_{i}_{j}")
        for i in range(n):
            model.AddExactlyOne([arc[i, j] for j in range(n) if j != i])
            model.AddExactlyOne([arc[j, i] for j in range(n) if j != i])
        model.AddCircuit([(i, j, var) for (i, j), var in arc.items()])
        model.Minimize(sum(costs[i][j] * arc[i, j] for (i, j) in arc))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = float(self.time_limit)
        solver.parameters.num_search_workers = int(self.workers)
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return TSPSolution(cost=None, tour=None, proven_optimal=False)
        successor = {i: j for (i, j), var in arc.items() if solver.Value(var) == 1}
        tour = [0]
        while len(tour) <= n:
            nxt = successor[tour[-1]]
            tour.append(nxt)
            if nxt == 0:
                break
        if not is_valid_tour(matrix, tour):  # pragma: no cover - the circuit constraint guarantees it
            raise ValueError("CP-SAT returned a solution that is not a tour")
        return TSPSolution(
            cost=float(tour_cost(matrix, tour)),
            tour=tour,
            proven_optimal=status == cp_model.OPTIMAL,
        )
