from __future__ import annotations

from .models import Problem, Route, Visit, distance, route_cost


def solve_basic(problem: Problem) -> Route:
    areas = problem.areas
    n = len(areas)

    if n <= 1: #case limit for 0 or 1 area 
        visits = tuple(Visit(area.id, flipped=False) for area in areas)
        return Route(visits=visits, cost=route_cost(problem, visits, closed_loop=False))

    #main algo 
    matrix_cost = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                matrix_cost[i][j] = distance(areas[i].exit, areas[j].entry)

    dynamic_programming_dict = {(frozenset({j}), j): 0.0 for j in range(n)}   
    parent = {}

    for s in range(1, n):                            
        for (S, last) in [state for state in dynamic_programming_dict if len(state[0]) == s]: #O(n^2 * 2^n) time complexity
            base = dynamic_programming_dict[(S, last)]
            for k in range(n): #O(n) time complexity
                if k in S:
                    continue
                key = (S | {k}, k) 
                candidate = base + matrix_cost[last][k]
                if candidate < dynamic_programming_dict.get(key, float("inf")):
                    dynamic_programming_dict[key] = candidate
                    parent[key] = (S, last)             


    full = frozenset(range(n))
    best_last = min(range(n), key=lambda j: dynamic_programming_dict[(full, j)])

    ordre = []
    key = (full, best_last)
    while key in parent:
        ordre.append(key[1])
        key = parent[key]
    ordre.append(key[1])                               
    ordre.reverse()

    visits = tuple(Visit(areas[i].id, flipped=False) for i in ordre)
    return Route(visits=visits, cost=route_cost(problem, visits, closed_loop=False))


def solve_with_flips(problem: Problem) -> Route:
    """Optional extension: allow area direction choices."""
    raise NotImplementedError("optional extension")


def solve_closed_loop(problem: Problem) -> Route:
    """Optional extension: use problem.home when present."""
    raise NotImplementedError("optional extension")


def solve_large(problem: Problem) -> Route:
    """Optional extension: handle larger missions."""
    raise NotImplementedError("optional extension")
