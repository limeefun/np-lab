import subprocess
import sys

import pytest

from nplab.__main__ import main


def test_cli_sat_sat_and_unsat(tmp_path, capsys):
    ok = tmp_path / "ok.cnf"
    ok.write_text("p cnf 2 2\n1 2 0\n-1 2 0\n")
    assert main(["sat", str(ok)]) == 0
    assert "SAT" in capsys.readouterr().out
    bad = tmp_path / "bad.cnf"
    bad.write_text("p cnf 1 2\n1 0\n-1 0\n")
    assert main(["sat", str(bad)]) == 1
    assert "UNSAT" in capsys.readouterr().out


def test_cli_tsp_and_subset_sum(capsys):
    assert main(["tsp", "--n", "7", "--seed", "1"]) == 0
    out = capsys.readouterr().out
    assert "2-opt" in out and "optimal" in out
    assert main(["subset-sum", "3", "34", "4", "12", "5", "2", "--target", "9"]) == 0
    assert main(["subset-sum", "2", "4", "--target", "5"]) == 1


def test_module_entry_point():
    r = subprocess.run([sys.executable, "-m", "nplab", "subset-sum", "1", "2", "3", "--target", "5"],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0 and "subset" in r.stdout


def test_cli_version(capsys):
    from nplab import __version__

    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == __version__


def test_cli_knapsack_found_and_not_found(capsys):
    assert main(["knapsack", "--capacity", "10", "5:10", "4:40", "6:30"]) == 0
    out = capsys.readouterr().out
    assert "best value: 70" in out and "4:40" in out and "6:30" in out
    assert main(["knapsack", "--capacity", "2", "5:10"]) == 1
    assert "no item fits the capacity" in capsys.readouterr().out
    assert main(["knapsack", "--capacity", "3"]) == 1


def test_cli_vertex_cover_found_and_not_found(capsys):
    edges = "0-1,1-2,2-3,3-0"
    assert main(["vertex-cover", "--n", "4", "--edges", edges]) == 0
    assert "size 2" in capsys.readouterr().out
    assert main(["vertex-cover", "--n", "4", "--edges", edges, "--k", "1"]) == 1
    assert "no vertex cover of size <= 1" in capsys.readouterr().out
    assert main(["vertex-cover", "--n", "4", "--edges", edges, "--k", "2"]) == 0
    assert main(["vertex-cover", "--n", "4", "--edges", "0-1,,1-2,"]) == 0  # empty parts are ignored


def test_cli_independent_set_found_and_not_found(capsys):
    path = "0-1,1-2,2-3,3-4"
    assert main(["independent-set", "--n", "5", "--edges", path]) == 0
    assert "size 3" in capsys.readouterr().out
    assert main(["independent-set", "--n", "3", "--edges", "0-1,1-2,2-0", "--k", "2"]) == 1
    assert "no independent set of size >= 2" in capsys.readouterr().out
    assert main(["independent-set", "--n", "3", "--edges", "0-1,1-2,2-0", "--k", "1"]) == 0


def test_cli_clique_found_and_not_found(capsys):
    assert main(["clique", "--n", "4", "--edges", "0-1,1-2,2-0,2-3", "--k", "3"]) == 0
    assert "maximum clique: [0, 1, 2]" in capsys.readouterr().out
    assert main(["clique", "--n", "4", "--edges", "0-1,1-2,2-3", "--k", "3"]) == 1
    assert "no clique of size >= 3" in capsys.readouterr().out


def test_cli_coloring_found_and_not_found(capsys):
    cycle4 = "0-1,1-2,2-3,3-0"
    assert main(["coloring", "--n", "4", "--edges", cycle4, "--k", "2"]) == 0
    assert "2-coloring" in capsys.readouterr().out
    assert main(["coloring", "--n", "3", "--edges", "0-1,1-2,2-0", "--k", "2"]) == 1
    assert "no 2-coloring" in capsys.readouterr().out
    assert main(["coloring", "--n", "3", "--edges", "0-1,1-2,2-0"]) == 0
    assert "3-coloring" in capsys.readouterr().out


def test_cli_hamiltonian_found_and_not_found(capsys):
    assert main(["hamiltonian", "--n", "4", "--edges", "0-1,1-2,2-3,3-0"]) == 0
    assert "Hamiltonian cycle: 0-1-2-3-0" in capsys.readouterr().out
    assert main(["hamiltonian", "--n", "4", "--edges", "0-1,1-2,2-3"]) == 1
    assert "no Hamiltonian cycle" in capsys.readouterr().out


def test_cli_set_cover_found_and_not_found(capsys):
    assert main(["set-cover", "--universe", "3", "--subset", "0,1", "--subset", "2"]) == 0
    assert "cover: [0, 1]" in capsys.readouterr().out
    assert main(["set-cover", "--universe", "3", "--subset", "0,1"]) == 1
    assert "no cover" in capsys.readouterr().out


def test_cli_reduction_sat3_is(tmp_path, capsys):
    src = tmp_path / "triangle.cnf"
    src.write_text("p cnf 3 1\n1 2 3 0\n")
    assert main(["reductions", "sat3-is", str(src)]) == 0
    out = capsys.readouterr().out
    assert "3 vertices" in out and "k = 1" in out


def test_cli_reports_bad_input_without_a_traceback(tmp_path, capsys):
    assert main(["knapsack", "--capacity", "5", "3"]) == 2
    assert capsys.readouterr().err.startswith("error: ")
    assert main(["clique", "--n", "3", "--edges", "0-x"]) == 2
    assert capsys.readouterr().err.startswith("error: ")
    assert main(["sat", str(tmp_path / "missing.cnf")]) == 2
    assert capsys.readouterr().err.startswith("error: ")


def test_cli_knapsack_picks_a_solver_for_big_capacities(capsys):
    assert main(["knapsack", "--capacity", "200000", "5:10", "4:40"]) == 0
    assert "knapsack_brute_force" in capsys.readouterr().out
    many = [f"1:{i}" for i in range(21)]
    assert main(["knapsack", "--capacity", "200000", *many]) == 0
    assert "heuristic" in capsys.readouterr().out


def test_cli_set_cover_switches_to_greedy_for_many_subsets(capsys):
    subsets = [arg for _ in range(21) for arg in ("--subset", "0")]
    assert main(["set-cover", "--universe", "1", *subsets]) == 0
    assert "cover: [0]" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ["knapsack", "--capacity", "5", "3"],
    ["knapsack", "--capacity", "5", "3:x"],
    ["clique", "--n", "3", "--edges", "0-x"],
    ["clique", "--n", "3", "--edges", "01"],
    ["set-cover", "--universe", "2", "--subset", "a,b"],
])
def test_cli_reports_bad_arguments(argv, capsys):
    assert main(argv) == 2
    err = capsys.readouterr().err
    assert err.startswith("error: ") and len(err.splitlines()) == 1
