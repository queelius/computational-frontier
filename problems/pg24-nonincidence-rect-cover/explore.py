#!/usr/bin/env python3
"""Verify Singer difference sets for PG(2, q) (q = 2, 3, 4) and inspect non-incidence rectangles."""

from __future__ import annotations

SINGER_SETS: dict[int, tuple[int, tuple[int, ...]]] = {
    2: (7, (0, 1, 3)),
    3: (13, (0, 1, 3, 9)),
    4: (21, (0, 1, 4, 14, 16)),
}


def verify_singer(q: int) -> tuple[int, list[int]]:
    n, dset = SINGER_SETS[q]
    assert n == q * q + q + 1 and len(dset) == q + 1
    diffs = {(a - b) % n for a in dset for b in dset if a != b}
    assert len(diffs) == n - 1, f"Not a Singer difference set for q={q}"
    # Bitmask of points on line l
    lines = []
    for l in range(n):
        mask = 0
        for d in dset:
            mask |= 1 << ((l + d) % n)
        lines.append(mask)
    return n, lines


def non_incidence_stats(q: int) -> None:
    n, lines = verify_singer(q)
    non_inc_pairs = n * (n - (q + 1))
    # Compute maximum area |A| * |B| over all non-incidence rectangles for q=2,3
    if q <= 3:
        max_area = 0
        max_shape = (0, 0)
        for pmask in range(1, 1 << n):
            lmask = 0
            for l, pts in enumerate(lines):
                if (pts & pmask) == 0:
                    lmask |= 1 << l
            if lmask:
                area = pmask.bit_count() * lmask.bit_count()
                if area > max_area:
                    max_area = area
                    max_shape = (pmask.bit_count(), lmask.bit_count())
        area_lb = (non_inc_pairs + max_area - 1) // max_area
        print(
            f"PG(2,{q}): {n}x{n}, {non_inc_pairs} non-incident pairs, "
            f"max rect area={max_area} (shape {max_shape}), volume lb >= {area_lb}, trivial ub <= {n}"
        )
    else:
        print(
            f"PG(2,{q}): {n}x{n}, {non_inc_pairs} non-incident pairs (verified Singer set {SINGER_SETS[q][1]}), "
            f"trivial ub <= {n}. Open target: exact c_0(PG(2,4))."
        )


if __name__ == "__main__":
    for q in (2, 3, 4):
        non_incidence_stats(q)
