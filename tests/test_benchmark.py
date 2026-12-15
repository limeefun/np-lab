"""The benchmark harness: the solver interface, the rows it produces, the report."""
import pytest

from nplab import cdcl, dpll, random_euclidean, random_ksat, tsp_held_karp, tsp_nearest_neighbor, walksat
from nplab.benchmark import (
    BuiltinSATSolver,
    BuiltinTSPSolver,
    Row,
    SATSolution,
    TSPSolution,
    benchmark_header,
    format_markdown,
    machine_info,
    run_sat,
    run_tsp,
    timed,
)
from nplab.families import pigeonhole


class FakeSATSolver:
    """A SAT solver with a canned answer, for testing the harness itself."""

    def __init__(self, name, satisfiable, proven=True):
        self.name = name
        self.max_size = None
        self._answer = SATSolution(satisfiable, None, proven)

    def solve(self, clauses):
        return self._answer


class FakeTSPSolver:
    def __init__(self, name, cost, tour, proven=True):
        self.name = name
        self.max_size = None
        self._answer = TSPSolution(cost, tour, proven)

    def solve(self, matrix):
        return self._answer


def test_builtin_sat_reports_a_proven_model():
    clauses = [[1, 2], [-1]]
    result = BuiltinSATSolver("dpll", dpll).solve(clauses)
    assert result.satisfiable is True
    assert result.proven is True
    assert result.model == {1: False, 2: True}


def test_builtin_sat_reports_proven_unsat():
    result = BuiltinSATSolver("dpll", dpll).solve([[1], [-1]])
    assert result.satisfiable is False
    assert result.proven is True


def test_incomplete_search_with_no_answer_is_unknown_not_unsat():
    hard = pigeonhole(3)
    result = BuiltinSATSolver("walksat", lambda c: walksat(c, max_flips=1, restarts=1), proven=False).solve(hard)
    assert result.satisfiable is None
    assert result.proven is False


def test_incomplete_search_that_finds_a_model_counts_as_proven():
    result = BuiltinSATSolver("walksat", walksat, proven=False).solve([[1, 2], [-1, 2]])
    assert result.satisfiable is True
    assert result.proven is True  # the model was checked against the formula


def test_a_model_that_does_not_satisfy_is_rejected():
    with pytest.raises(ValueError, match="does not satisfy"):
        BuiltinSATSolver("liar", lambda c: {1: False}).solve([[1]])


def test_builtin_tsp_checks_the_tour_and_the_cost():
    matrix = random_euclidean(6, seed=3)
    result = BuiltinTSPSolver("held-karp", tsp_held_karp).solve(matrix)
    assert result.proven_optimal is True
    assert result.cost is not None
    assert result.tour is not None


def test_builtin_tsp_rejects_a_bad_tour():
    matrix = random_euclidean(4, seed=1)
    with pytest.raises(ValueError, match="invalid tour"):
        BuiltinTSPSolver("liar", lambda m: (0.0, [0, 0])).solve(matrix)


def test_builtin_tsp_rejects_a_cost_that_does_not_match_the_tour():
    matrix = random_euclidean(4, seed=1)
    cost, tour = tsp_nearest_neighbor(matrix)
    with pytest.raises(ValueError, match="cost that does not match"):
        BuiltinTSPSolver("liar", lambda m: (cost + 1, tour)).solve(matrix)


def test_run_sat_times_each_solver_and_records_the_columns():
    clauses = random_ksat(10, 43, 3, seed=0)
    rows = run_sat("random 3-SAT", clauses, 10, [BuiltinSATSolver("dpll", dpll), BuiltinSATSolver("cdcl", cdcl)])
    assert [row.solver for row in rows] == ["dpll", "cdcl"]
    assert all(row.family == "random 3-SAT" and row.size == 10 for row in rows)
    assert all(row.seconds >= 0 for row in rows)
    assert all(row.evidence == "witness verified" for row in rows)


def test_run_sat_skips_a_solver_above_its_size_limit():
    clauses = [[1, 2], [-1]]
    solvers = [BuiltinSATSolver("small-only", dpll, max_size=5), BuiltinSATSolver("any", dpll)]
    rows = run_sat("tiny", clauses, 10, solvers)
    assert [row.solver for row in rows] == ["any"]


def test_run_sat_raises_when_two_proven_solvers_disagree():
    solvers = [FakeSATSolver("a", True), FakeSATSolver("b", False)]
    with pytest.raises(ValueError, match="but another proven solver says"):
        run_sat("contradiction", [[1]], 1, solvers)


def test_run_sat_allows_an_incomplete_solver_to_disagree():
    solvers = [FakeSATSolver("complete", False), FakeSATSolver("heuristic", True, proven=False)]
    rows = run_sat("mixed", [[1], [-1]], 1, solvers)
    assert [row.answer for row in rows] == ["UNSAT", "SAT"]


def test_run_sat_rejects_a_solver_with_the_wrong_return_type():
    class Wrong:
        name = "wrong"
        max_size = None

        def solve(self, clauses):
            return None

    with pytest.raises(TypeError, match="must return SATSolution"):
        run_sat("wrong", [[1]], 1, [Wrong()])


def test_run_tsp_records_the_optimum_and_the_heuristic():
    matrix = random_euclidean(7, seed=2)
    solvers = [
        BuiltinTSPSolver("held-karp", tsp_held_karp),
        BuiltinTSPSolver("nearest", tsp_nearest_neighbor, proven=False),
    ]
    rows = run_tsp("euclidean", matrix, solvers)
    assert [row.solver for row in rows] == ["held-karp", "nearest"]
    assert rows[0].evidence == "solver verdict" and rows[1].evidence == "none"
    assert float(rows[1].answer) >= float(rows[0].answer)


def test_run_tsp_raises_when_two_proven_solvers_disagree():
    matrix = [[0, 1, 2], [1, 0, 3], [2, 3, 0]]
    solvers = [
        FakeTSPSolver("a", 6.0, [0, 1, 2, 0]),
        FakeTSPSolver("b", 7.0, [0, 2, 1, 0]),
    ]
    with pytest.raises(ValueError, match="but another proven solver proves"):
        run_tsp("triangle", matrix, solvers)


def test_run_tsp_rejects_an_invalid_tour():
    matrix = [[0, 1], [1, 0]]
    with pytest.raises(ValueError, match="invalid tour"):
        run_tsp("pair", matrix, [FakeTSPSolver("bad", 0.0, [0, 0])])


def test_run_tsp_rejects_a_solver_with_the_wrong_return_type():
    class Wrong:
        name = "wrong"
        max_size = None

        def solve(self, matrix):
            return 1

    with pytest.raises(TypeError, match="must return TSPSolution"):
        run_tsp("wrong", [[0]], [Wrong()])


def test_timed_returns_the_result_and_the_seconds():
    result, seconds = timed(lambda: 42)
    assert result == 42
    assert seconds >= 0


def test_machine_info_records_python_and_the_machine():
    info = machine_info()
    assert info["python"].startswith("3.")
    assert info["machine"]
    assert int(info["cpu_count"]) >= 1


def test_benchmark_header_states_the_caveat():
    text = benchmark_header({"machine": "test-box", "processor": "cpu", "cpu_count": "1",
                             "python": "3.10.0", "implementation": "CPython"})
    assert "test-box" in text and "3.10.0" in text
    assert "one machine" in text


def test_format_markdown_renders_every_row():
    rows = [
        Row("random 3-SAT", 20, "dpll", 0.0012, "SAT", "witness verified"),
        Row("euclidean", 10, "nearest", 0.0, "268", "none"),
    ]
    text = format_markdown(rows, extra={"Note": "a note"})
    assert "| Instance family | Size | Solver | Time (s) | Answer | Answer evidence |" in text
    assert "| random 3-SAT | 20 | dpll | 0.001 | SAT | witness verified |" in text
    assert "| euclidean | 10 | nearest | 0.000 | 268 | none |" in text
    assert "**Note**: a note" in text


def test_format_markdown_without_notes():
    assert format_markdown([Row("f", 1, "s", 0.0, "1", "solver verdict")]).count("\n") == 3


def test_run_tsp_skips_a_solver_above_its_size_limit():
    matrix = random_euclidean(6, seed=1)
    solvers = [
        BuiltinTSPSolver("small-only", tsp_held_karp, max_size=4),
        BuiltinTSPSolver("any", tsp_held_karp),
    ]
    rows = run_tsp("euclidean", matrix, solvers)
    assert [row.solver for row in rows] == ["any"]
