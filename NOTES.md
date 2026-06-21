# NOTES

Short write-up, organised around the email questions (framing, ideas, the
choice, assumptions and tradeoffs, extensions), plus the complexity the README
asks for.

## Framing

I read the README and `models.py` together, since the cost model is what
defines the problem. Each area is a node and I choose the order I visit them.
`route_cost` only ever adds `distance(previous_exit, entry)` between consecutive
areas: the internal coverage path of each area is already planned, so I am only
optimising the empty flying between areas. Distance is plain Euclidean.

Because `entry != exit`, going A then B does not cost the same as B then A, so
this is an asymmetric TSP (ATSP). The baseline has no takeoff or landing point,
so the path is open: the first entry and the last exit are free. So the problem
is an open-path ATSP, minimise total inter-area transit. This is the NP-hard
routing family I first met in a bachelor optimisation course.

## Approach (`solve_basic`)

Brute force is exact but `n!` (14! is about 8.7e10), too slow to ship, and
because the problem is asymmetric and open-path I cannot even halve that count
the way a symmetric round-trip would let me. So I used dynamic programming
(bottom-up), which is a much better fit for this kind of problem.
The state is `(frozenset of visited areas, last area)` holding the cheapest way
to reach it. If two orders cover the same set and end at the same area, only the
cheaper one can be optimal, so the rest is discarded, which collapses `n!` into
`2^n`. I keep parent pointers to rebuild the route, and return `Route.cost`
through the package's own `route_cost`, so the reported cost is consistent with
the model by construction.

## Complexity (time and memory)

Time, from my implementation:
- cost matrix: O(n^2)
- DP fill: O(2^n * n^2)
- reconstruction: O(n)

Memory:
- cost matrix: O(n^2)
- DP table and parent pointers: O(2^n * n), one entry per (visited set, last
  area) state.

So the DP is O(2^n * n^2) in time and O(2^n * n) in memory, while brute force is
O(n!) in time but only O(n) in memory, since it never stores more than the
current order.

For n=14 the choice is already clear from the operation counts alone, no
measurement needed: brute force is about 14! ≈ 8.7e10 operations, the DP is
about 2^14 * 14^2 ≈ 3.2e6. That is around four orders of magnitude fewer, so the
DP wins easily.

The two methods also fail in different ways as n grows. Brute force grows as
n!, which explodes almost immediately, so even n=14 (~10^11 operations) is
already too much to run. The DP grows as 2^n, far gentler, so it lasts longer,
but it stores a best cost and a parent pointer (to rebuild the route at the end)
for every (visited set, last area) state, and there are 2^n * n of them. For the
26-area fixture that is already about 1.7e9 stored states. So the DP is stopped
by memory, while brute force is stopped by time much earlier. The exact n where
the DP runs out of memory is not a fixed number, it depends on how much RAM the
machine has.

This is exactly where the hardware matters: with enough memory the DP is clearly
better, but storing that many states on an embedded system can get hard fast, so
the tradeoff depends entirely on the hardware constraints we have.

## Assumptions and tradeoffs

I did not invent constraints: open path, endpoints as given, Euclidean cost, all
from the fixture. The real tradeoff is exactness against scale. `solve_basic` is
exact, but the `2^n` factor means it only stays practical while n is small to
moderate, and for larger missions it needs a different method (see extensions).
I handle n=0, n=1, and repeated coordinates (a zero distance is just a zero
edge).

## Validation

The shipped smoke tests only check length and self-consistent cost, so I added
`tests/test_solver.py`: optimality (DP cost equals brute force on `sample_small`
and on a hand-made asymmetric 4-area case), validity (exact permutation and
matching cost on mission_14), and the edge cases above. All 8 tests pass. I
wrote these tests with GitHub Copilot (GPT-5.4-mini), deciding myself what to
test, and I also used it for a quick review of my code to catch any silly
mistakes. The framing, the algorithm choice and the implementation itself are my
own.

## Optional extensions (not implemented)

The problem is genuinely interesting and I would have liked to do these, but I
am finalising my master's thesis right now. Briefly, this is how I would attack
them:

- **Flips:** track the last area's orientation in the state. That doubles the
  states, so it stays O(2^n * n^2), while brute force gets a further `2^n`
  factor.
- **Home point:** pin the start and end to `home` and add the closing edge. Same
  complexity, the open path just becomes a fixed loop.
- **Large missions:** exact is impossible, so I would go heuristic: a
  rolling-horizon, MPC-like scheme that solves the next 6 or 7 areas exactly with
  the same DP, commits one step, then slides forward. Good enough and fast, not a
  proven optimum, and I would say so in the output.

## One gotcha

A Python `set` is not hashable and cannot be a dict key. I did not know that, so
I looked it up, which is why the DP states use `frozenset` (the hashable
version).
