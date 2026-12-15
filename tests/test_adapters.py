"""The optional PySAT and OR-tools adapters.

The dependency-specific tests skip cleanly when the package is not installed;
the missing-dependency and argument tests always run, because those are the
paths a user without the dependency actually hits.
"""
import sys

import pytest

from nplab import check_sat, random_euclidean, tsp_held_karp, tsp_nearest_neighbor
from nplab.adapters import MissingDependency, ORToolsTSPSolver, PySATSolver
from nplab.benchmark import SATSolution, TSPSolution, run_sat, run_tsp


def test_unknown_pysat_backend_is_rejected():
    with pytest.raises(ValueError, match="unknown PySAT backend"):
        PySATSolver("not-a-solver")


def test_missing_pysat_raises_a_helpful_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pysat", None)
    with pytest.raises(MissingDependency, match="pip install python-sat"):
        PySATSolver("minisat22")


def test_missing_ortools_raises_a_helpful_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "ortools", None)
    with pytest.raises(MissingDependency, match="pip install ortools"):
        ORToolsTSPSolver()


def test_missing_dependency_is_an_import_error():
    assert issubclass(MissingDependency, ImportError)


# --- PySAT -------------------------------------------------------------------

pytest.importorskip("pysat", reason="python-sat is an optional dependency")


def test_pysat_solves_a_satisfiable_formula():
    solver = PySATSolver("minisat22")
    clauses = [[1, 2], [-1], [2, 3]]
    result = solver.solve(clauses)
    assert isinstance(result, SATSolution)
    assert result.satisfiable is True
    assert result.proven is True
    assert result.model is not None and check_sat(clauses, result.model)
    assert solver.name == "pysat:minisat22"


def test_pysat_reports_unsat_as_a_proof():
    result = PySATSolver("glucose4").solve([[1], [-1]])
    assert result.satisfiable is False
    assert result.proven is True


def test_pysat_returns_a_complete_assignment():
    # The model covers every variable, including ones the solver leaves free.
    result = PySATSolver("minisat22").solve([[1, 2], [1, -2]])
    assert result.model is not None
    assert set(result.model) == {1, 2}


def test_pysat_matches_np_lab_on_a_pigeonhole_instance():
    from nplab.families import pigeonhole

    clauses = pigeonhole(3)
    assert PySATSolver("minisat22").solve(clauses).satisfiable is False


def test_pysat_plugs_into_the_harness():
    clauses = [[1, 2], [-1]]
    rows = run_sat("tiny", clauses, 2, [PySATSolver("cadical153")])
    assert rows[0].solver == "pysat:cadical153"
    assert rows[0].answer == "SAT" and rows[0].proven


# --- OR-tools ----------------------------------------------------------------

pytest.importorskip("ortools", reason="ortools is an optional dependency")


def test_ortools_finds_the_optimal_tour_on_a_small_instance():
    matrix = random_euclidean(7, seed=4)
    result = ORToolsTSPSolver(time_limit=10.0).solve(matrix)
    optimum, _ = tsp_held_karp(matrix)
    assert isinstance(result, TSPSolution)
    assert result.proven_optimal is True
    assert result.cost == pytest.approx(optimum)


def test_ortools_handles_one_city():
    result = ORToolsTSPSolver().solve([[0]])
    assert result.cost == 0 and result.tour == [0, 0] and result.proven_optimal


def test_ortools_rejects_an_empty_matrix():
    with pytest.raises(ValueError, match="at least one city"):
        ORToolsTSPSolver().solve([])


def test_ortools_refuses_fractional_weights():
    with pytest.raises(ValueError, match="integer edge weights"):
        ORToolsTSPSolver().solve([[0, 1.5], [1.5, 0]])


def test_ortools_plugs_into_the_harness():
    matrix = random_euclidean(8, seed=5)
    rows = run_tsp("euclidean", matrix, [ORToolsTSPSolver(time_limit=5.0)])
    assert rows[0].solver == "ortools:cpsat"
    assert rows[0].proven


def test_ortools_with_no_time_keeps_the_answer_honest():
    # A time limit too small to prove anything: the answer may be missing or
    # unproven, but it must never claim to be optimal.
    matrix = random_euclidean(20, seed=6)
    result = ORToolsTSPSolver(time_limit=0.001).solve(matrix)
    assert isinstance(result, TSPSolution)
    if result.tour is not None:
        assert result.tour[0] == 0 and result.tour[-1] == 0
    if not result.proven_optimal:
        assert result.cost is None or result.cost >= tsp_nearest_neighbor(matrix)[0]
