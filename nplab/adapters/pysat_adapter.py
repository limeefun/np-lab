"""Adapter around PySAT (the ``python-sat`` package) for benchmarking SAT solvers.

PySAT is not vendored or copied: this module imports it when you create an
adapter and raises :class:`nplab.adapters.MissingDependency` with the install
command when it is absent. The adapter presents PySAT's solvers through the
same ``solve(clauses) -> SATSolution`` interface np-lab's own solvers use, so
:func:`nplab.benchmark.run_sat` treats both identically.
"""
from __future__ import annotations

from typing import Any

from ..benchmark import SATSolution
from ..sat import Clauses
from .errors import MissingDependency

__all__ = ["BACKENDS", "PySATSolver"]

# The PySAT classes this adapter knows, keyed by the name used in a report.
BACKENDS = {
    "minisat22": "Minisat22",
    "glucose4": "Glucose4",
    "cadical153": "Cadical153",
}


def _import_pysat() -> Any:
    try:
        from pysat import solvers
    except ImportError as exc:
        raise MissingDependency(
            "PySAT (python-sat) is not installed. Install the optional dependencies with "
            "`pip install np-hard-lab[adapters]`, or just PySAT with `pip install python-sat`."
        ) from exc
    return solvers


class PySATSolver:
    """One PySAT backend behind np-lab's SAT solver interface.

    PySAT's solvers are complete, so every answer they give is a proof and
    ``proven`` is always True. A model is returned as a full assignment over
    variables 1..n, with variables the solver left free set to False.
    """

    def __init__(self, backend: str = "minisat22") -> None:
        key = backend.lower()
        if key not in BACKENDS:
            raise ValueError(f"unknown PySAT backend {backend!r}; choose from {sorted(BACKENDS)}")
        self.backend = key
        self.name = f"pysat:{key}"
        self.max_size: int | None = None
        self._solvers = _import_pysat()

    def solve(self, clauses: Clauses) -> SATSolution:
        solver_class = getattr(self._solvers, BACKENDS[self.backend])
        n = max((abs(lit) for clause in clauses for lit in clause), default=0)
        with solver_class(bootstrap_with=[list(clause) for clause in clauses]) as solver:
            if solver.solve():
                raw = solver.get_model() or []
                model = {abs(lit): lit > 0 for lit in raw if lit != 0}
                return SATSolution(
                    satisfiable=True,
                    model={var: model.get(var, False) for var in range(1, n + 1)},
                    proven=True,
                )
            return SATSolution(satisfiable=False, model=None, proven=True)
