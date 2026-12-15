"""Round trips and errors for the DIMACS CNF reader and writer."""
import io

import pytest

from nplab import (
    dumps_dimacs_cnf,
    loads_dimacs_cnf,
    parse_dimacs,
    read_dimacs_cnf,
    to_dimacs,
    write_dimacs_cnf,
)

FORMULA = [[1, -2, 3], [-1, 2], [3, -3], [-3]]


def test_text_round_trip_is_lossless():
    text = dumps_dimacs_cnf(FORMULA)
    assert loads_dimacs_cnf(text) == FORMULA


def test_text_round_trip_matches_the_existing_text_functions():
    # The file pair is a wrapper: the text functions stay the public behaviour.
    assert dumps_dimacs_cnf(FORMULA) == to_dimacs(FORMULA)
    assert loads_dimacs_cnf(to_dimacs(FORMULA)) == parse_dimacs(to_dimacs(FORMULA))


def test_file_round_trip(tmp_path):
    path = tmp_path / "formula.cnf"
    write_dimacs_cnf(FORMULA, path)
    assert read_dimacs_cnf(path) == FORMULA
    # A second write of what was read gives byte-identical text.
    write_dimacs_cnf(read_dimacs_cnf(path), path)
    assert path.read_text() == dumps_dimacs_cnf(FORMULA)


def test_round_trip_through_pathlib_string_and_open_file(tmp_path):
    path = tmp_path / "f.cnf"
    write_dimacs_cnf(FORMULA, str(path))
    assert read_dimacs_cnf(str(path)) == FORMULA
    with open(path) as handle:
        assert read_dimacs_cnf(handle) == FORMULA
    buffer = io.StringIO()
    write_dimacs_cnf(FORMULA, buffer)
    assert buffer.getvalue() == dumps_dimacs_cnf(FORMULA)


def test_empty_formula_round_trip():
    assert dumps_dimacs_cnf([]) == "p cnf 0 0\n"
    assert loads_dimacs_cnf(dumps_dimacs_cnf([])) == []


def test_unsatisfiable_unit_pair_round_trip():
    formula = [[1], [-1]]
    assert loads_dimacs_cnf(dumps_dimacs_cnf(formula)) == formula


def test_comment_lines_are_ignored():
    text = "c a comment\nc another\np cnf 2 2\n1 2 0\n-1 0\n"
    assert loads_dimacs_cnf(text) == [[1, 2], [-1]]


def test_missing_file_raises_oserror(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_dimacs_cnf(tmp_path / "nope.cnf")


def test_parse_error_names_the_file_and_the_line(tmp_path):
    path = tmp_path / "bad.cnf"
    path.write_text("p cnf 2 2\n1 2\n")
    with pytest.raises(ValueError) as excinfo:
        read_dimacs_cnf(path)
    message = str(excinfo.value)
    assert "bad.cnf" in message
    assert "line 2" in message


def test_header_mismatch_is_rejected(tmp_path):
    path = tmp_path / "bad.cnf"
    path.write_text("p cnf 2 3\n1 0\n-1 0\n")
    with pytest.raises(ValueError, match="declared 3 clauses"):
        read_dimacs_cnf(path)


def test_writer_rejects_a_zero_literal():
    with pytest.raises(ValueError):
        dumps_dimacs_cnf([[1, 0]])


def test_written_file_parses_in_a_plain_dimacs_reader(tmp_path):
    # A tool that only understands the format, not our API: header then clauses.
    path = tmp_path / "plain.cnf"
    write_dimacs_cnf([[1, 2], [-2]], path)
    lines = path.read_text().splitlines()
    assert lines[0] == "p cnf 2 2"
    assert lines[1:] == ["1 2 0", "-2 0"]
