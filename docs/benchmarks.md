# Benchmarks

Generated on 2026-12-15 by `python benchmarks/bench.py`. This file is written by that script, not edited by hand.

Every number below was produced by one command, `python benchmarks/bench.py`, on one machine: Linux-7.3.4-x86_64-with-glibc2.35, x86_64, 1 CPUs, Python 3.10.12 (CPython). Each cell is a single run of one solver on one instance, timed with `time.perf_counter()`, so expect small variation between runs and larger differences on other hardware. Regenerate the table on your own machine with that command; `--quick` runs a small subset in a few seconds.

"Proven optimal" means the answer is a proof: a complete solver's SAT or UNSAT, an exact search that reached the optimum, or a model checked against the formula. `no` means a heuristic answer that may be bettered; `unknown` means an incomplete search ran out of its budget without finding anything.

| Instance family | Size | Solver | Time (s) | Answer | Proven optimal |
| --- | ---: | --- | ---: | ---: | :---: |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:brute-force | 0.538 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:dpll | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:cdcl | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | np-lab:walksat | 0.001 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | pysat:minisat22 | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=20) | 20 | pysat:glucose4 | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:dpll | 0.007 | UNSAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:cdcl | 0.001 | UNSAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | np-lab:walksat | 4.026 | unknown | no |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | pysat:minisat22 | 0.000 | UNSAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=40) | 40 | pysat:glucose4 | 0.000 | UNSAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:dpll | 0.022 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:cdcl | 0.004 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | np-lab:walksat | 0.006 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | pysat:minisat22 | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=60) | 60 | pysat:glucose4 | 0.000 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:dpll | 0.101 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:cdcl | 0.012 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | np-lab:walksat | 10.120 | unknown | no |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | pysat:minisat22 | 0.001 | SAT | yes |
| random 3-SAT, 4.3 clauses per variable (n=100) | 100 | pysat:glucose4 | 0.001 | SAT | yes |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:dpll | 0.026 | UNSAT | yes |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:cdcl | 0.051 | UNSAT | yes |
| pigeonhole PHP(7,6), unsatisfiable | 42 | np-lab:walksat | 3.313 | unknown | no |
| pigeonhole PHP(7,6), unsatisfiable | 42 | pysat:minisat22 | 0.005 | UNSAT | yes |
| pigeonhole PHP(7,6), unsatisfiable | 42 | pysat:glucose4 | 0.003 | UNSAT | yes |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:dpll | 0.183 | UNSAT | yes |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:cdcl | 0.612 | UNSAT | yes |
| pigeonhole PHP(8,7), unsatisfiable | 56 | np-lab:walksat | 5.381 | unknown | no |
| pigeonhole PHP(8,7), unsatisfiable | 56 | pysat:minisat22 | 0.024 | UNSAT | yes |
| pigeonhole PHP(8,7), unsatisfiable | 56 | pysat:glucose4 | 0.067 | UNSAT | yes |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:dpll | 0.001 | SAT | yes |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:cdcl | 0.000 | SAT | yes |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | np-lab:walksat | 0.000 | SAT | yes |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | pysat:minisat22 | 0.000 | SAT | yes |
| planted 3-SAT, satisfiable by construction (n=40) | 40 | pysat:glucose4 | 0.000 | SAT | yes |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:brute-force | 0.252 | 239 | yes |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:held-karp | 0.011 | 239 | yes |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:nearest-neighbour | 0.000 | 268 | no |
| Euclidean TSP, random points (n=10, seed 0) | 10 | np-lab:2-opt | 0.000 | 239 | no |
| Euclidean TSP, random points (n=10, seed 0) | 10 | ortools:cpsat | 0.007 | 239 | yes |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:held-karp | 0.578 | 258 | yes |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:nearest-neighbour | 0.000 | 286 | no |
| Euclidean TSP, random points (n=14, seed 0) | 14 | np-lab:2-opt | 0.000 | 258 | no |
| Euclidean TSP, random points (n=14, seed 0) | 14 | ortools:cpsat | 0.014 | 258 | yes |
| Euclidean TSP, random points (n=20, seed 0) | 20 | np-lab:nearest-neighbour | 0.000 | 332 | no |
| Euclidean TSP, random points (n=20, seed 0) | 20 | np-lab:2-opt | 0.000 | 316 | no |
| Euclidean TSP, random points (n=20, seed 0) | 20 | ortools:cpsat | 0.039 | 299 | yes |
| Euclidean TSP, random points (n=30, seed 0) | 30 | np-lab:nearest-neighbour | 0.000 | 534 | no |
| Euclidean TSP, random points (n=30, seed 0) | 30 | np-lab:2-opt | 0.003 | 471 | no |
| Euclidean TSP, random points (n=30, seed 0) | 30 | ortools:cpsat | 0.917 | 449 | yes |
| Euclidean TSP, random points (n=50, seed 0) | 50 | np-lab:nearest-neighbour | 0.000 | 679 | no |
| Euclidean TSP, random points (n=50, seed 0) | 50 | np-lab:2-opt | 0.011 | 552 | no |
| Euclidean TSP, random points (n=50, seed 0) | 50 | ortools:cpsat | 5.015 | 542 | no |

- **Instances**: random 3-SAT at the 4.3 clauses-per-variable ratio and pigeonhole formulas from `nplab.families`, Euclidean points from `nplab.random_euclidean`, all seeded, so the same instances come back on every run.
- **Solvers**: np-lab's own solvers through `nplab.benchmark`, plus the PySAT and OR-tools adapters from `nplab.adapters` when installed. Nothing is vendored: the adapters call the libraries as installed.
- **Adapters**: PySAT included, OR-tools included
- **Reproduce**: `python benchmarks/bench.py` (about a minute; `--quick` for a few seconds).
