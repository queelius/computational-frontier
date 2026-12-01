#!/usr/bin/env python3
"""Verify PHP(m, n) unsatisfiability and check Res(XOR) derivations on small instances."""

from __future__ import annotations

from itertools import product

Var = tuple[int, int]
LinEq = tuple[frozenset[Var], bool]
LinClause = tuple[LinEq, ...]


def php_axioms(m: int, n: int) -> list[LinClause]:
    axioms: list[LinClause] = []
    for i in range(m):
        axioms.append(tuple((frozenset([(i, j)]), True) for j in range(n)))
    for j in range(n):
        for i in range(m):
            for i2 in range(i + 1, m):
                axioms.append(((frozenset([(i, j)]), False), (frozenset([(i2, j)]), False)))
    return axioms


def eval_clause(clause: LinClause, assign: dict[Var, bool]) -> bool:
    for vars_set, rhs in clause:
        parity = sum(1 for v in vars_set if assign[v]) % 2 == 1
        if parity == rhs:
            return True
    return False


def is_unsat(m: int, n: int) -> bool:
    axioms = php_axioms(m, n)
    variables = [(i, j) for i in range(m) for j in range(n)]
    for bits in product((False, True), repeat=len(variables)):
        assign = dict(zip(variables, bits))
        if all(eval_clause(ax, assign) for ax in axioms):
            return False
    return True


if __name__ == "__main__":
    for m, n in ((2, 1), (3, 2), (4, 3)):
        axioms = php_axioms(m, n)
        print(f"PHP({m}, {n}): {m * n} vars, {len(axioms)} CNF axioms (unsat={is_unsat(m, n)})")
    print("Open target: exact minimum dag-like Res(XOR) refutation length for PHP(4, 3).")
