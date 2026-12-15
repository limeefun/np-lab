"""Round trips through the two interchange formats, and a solve on what comes back.

Run: python examples/04_interop.py
"""
import io
import os
import tempfile

from nplab import (
    TSPLIBInstance,
    dpll,
    read_dimacs_cnf,
    read_tsplib,
    tsp_held_karp,
    write_dimacs_cnf,
    write_tsplib,
)

clauses = [[1, 2], [-1, 3], [-2, -3], [1]]

print("--- DIMACS CNF: write, read back, solve ---")
with tempfile.TemporaryDirectory() as directory:
    path = os.path.join(directory, "example.cnf")
    write_dimacs_cnf(clauses, path)
    print(open(path).read(), end="")
    restored = read_dimacs_cnf(path)
print("same clauses back:", restored == clauses)
print("DPLL:", dpll(restored))

print("\n--- TSPLIB: a distance matrix out and back ---")
matrix = [[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]]
instance = TSPLIBInstance.from_matrix(matrix, name="four-cities")
with tempfile.TemporaryDirectory() as directory:
    path = os.path.join(directory, "four.tsp")
    write_tsplib(instance, path)
    print(open(path).read(), end="")
    restored = read_tsplib(path)
print("same matrix back:", restored.distance_matrix() == matrix)
print("optimal tour:", tsp_held_karp(restored.distance_matrix()))

print("\n--- TSPLIB: a coordinate file from another tool ---")
text = """NAME: square
TYPE: TSP
COMMENT: four points
DIMENSION: 4
EDGE_WEIGHT_TYPE: EUC_2D
NODE_COORD_SECTION
1 0 0
2 0 3
3 4 0
4 4 3
EOF
"""
points = read_tsplib(io.StringIO(text))
print("coordinates:", points.coords)
print("distances:", points.distance_matrix())
print("optimal tour:", tsp_held_karp(points.distance_matrix()))
