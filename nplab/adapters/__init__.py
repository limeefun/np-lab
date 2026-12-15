"""Optional adapters that let np-lab benchmark the solvers people already use.

Both adapters are thin: they import their dependency only when you create one,
raise :class:`MissingDependency` with the install command when it is absent, and
speak the same interface as np-lab's own solvers (``name``, ``max_size`` and
``solve``), so the benchmark harness treats every solver the same way.

Nothing is vendored: installing np-lab does not install PySAT or OR-tools, and
neither library's code is copied here. Install both with
``pip install np-hard-lab[adapters]``.
"""
from .errors import MissingDependency
from .ortools_adapter import ORToolsTSPSolver
from .pysat_adapter import PySATSolver

__all__ = ["MissingDependency", "ORToolsTSPSolver", "PySATSolver"]
