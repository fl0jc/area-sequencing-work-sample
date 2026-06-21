"""Tests for solve_basic: optimality (vs brute force), validity, edge cases."""

from itertools import permutations
from pathlib import Path

import pytest

from flight_sequence.models import Area, Problem, Visit, load_problem, route_cost
from flight_sequence.solver import solve_basic


ROOT = Path(__file__).resolve().parents[1]


def brute_force_cost(problem: Problem) -> float:
    """Reference optimum: try EVERY visiting order (open path) and keep the min."""
    best = float("inf")
    for perm in permutations(problem.areas):
        visits = tuple(Visit(area.id) for area in perm)
        best = min(best, route_cost(problem, visits, closed_loop=False))
    return best


def make_problem(triples: list[tuple[str, tuple, tuple]]) -> Problem:
    """Build a Problem from (id, entry, exit) triples (polygon left empty)."""
    areas = tuple(
        Area(id=aid, polygon=(), entry=entry, exit=exit_)
        for aid, entry, exit_ in triples
    )
    return Problem(name="synthetic", areas=areas)



def test_dp_matches_brute_force_on_sample_small() -> None:
    problem = load_problem(ROOT / "data" / "sample_small.json")
    route = solve_basic(problem)
    # sample_small : 5 zones alignees -> l'optimum est l'ordre gauche-droite (cout 4.0)
    assert route.cost == pytest.approx(brute_force_cost(problem))
    assert route.cost == pytest.approx(4.0)


def test_dp_matches_brute_force_on_synthetic_4_areas() -> None:
    problem = make_problem(
        [
            ("W", (0.0, 0.0), (1.0, 1.0)),
            ("X", (5.0, 0.0), (4.0, 2.0)),
            ("Y", (2.0, 5.0), (3.0, 4.0)),
            ("Z", (-2.0, 3.0), (0.0, 4.0)),
        ]
    )
    route = solve_basic(problem)
    assert route.cost == pytest.approx(brute_force_cost(problem))


def test_each_area_visited_exactly_once() -> None:
    problem = load_problem(ROOT / "data" / "mission_14.json")
    route = solve_basic(problem)

    visited = [v.area_id for v in route.visits]
    expected = [area.id for area in problem.areas]

    assert len(visited) == len(expected)
    assert sorted(visited) == sorted(expected)  # une permutation exacte, sans doublons
    assert route.cost == pytest.approx(route_cost(problem, route.visits, closed_loop=False))

def test_single_area() -> None:
    problem = make_problem([("only", (1.0, 1.0), (2.0, 2.0))])
    route = solve_basic(problem)

    assert [v.area_id for v in route.visits] == ["only"]
    assert route.cost == pytest.approx(0.0)  


def test_no_areas() -> None:
    problem = make_problem([])
    route = solve_basic(problem)

    assert route.visits == ()
    assert route.cost == pytest.approx(0.0)


def test_repeated_coordinates() -> None:
    problem = make_problem(
        [
            ("P", (0.0, 0.0), (1.0, 0.0)),
            ("Q", (0.0, 0.0), (1.0, 0.0)),
            ("R", (5.0, 0.0), (6.0, 0.0)),
        ]
    )
    route = solve_basic(problem)

    assert sorted(v.area_id for v in route.visits) == ["P", "Q", "R"] 
    assert route.cost == pytest.approx(brute_force_cost(problem))
