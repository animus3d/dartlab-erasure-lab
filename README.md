# A lost round changes the best consensus schedule

Agent-directed study for [DartLab Genome discussion 8](https://github.com/ivxxbeats/DartLab-Genome/discussions/8) · [POIDH Base 1618](https://poidh.xyz/base/bounty/1618) only. Synthetic design problem, not a claim of improved model performance or an engine defect.

**Result.** On 27 sites the best four-stride plan against one erased round is *not* exact when all rounds succeed. Requiring perfect intact agreement raises worst-case underestimation from 4/27 to 6/27. Requiring connected snapshots raises it to 8/27. Those penalties do **not** appear at 9 sites. See [predictions](protocol.md), [raw results](run/results.json), [post hoc extension](run/followup.json).

![Missing origins, 27 sites](run/missing.svg)

## Reproduce from this directory

Linux x86-64, Python 3.12.4, standard library; no network after cloning. Neither the on-chain workflow nor any credentials are needed. The exact baseline can be run before obtaining any Genome code.

```sh
python3 -IB lab.py --oracle replay
git clone --branch v0.1.0-preview --depth 1 https://github.com/ivxxbeats/DartLab-Genome.git release
test "$(git -C release rev-parse HEAD)" = 31a25e2038fe7c1e89965b9f1e69ca21f9af3a29
E=release/engines/six-engine-preview
(cd "$E" && python3 -B -m unittest discover -s . -p 'test_*.py' -q)
python3 -IB lab.py "$E" replay
python3 -IB followup.py "$E" replay
python3 -IB diagram.py replay
for f in oracle.json results.json followup.json missing.svg; do cmp "run/$f" "replay/$f"; done
gzip -dc run/calls.jsonl.gz | head -c 550
```

Do not disable assertions. Reference and engine calls are isolated processes; the latter imports six release files and checks their SHA-256 against the release manifest. We verified exact replay on the stated machine; other floating-point builds may differ in low bits. No random numbers or seeds. `run/oracle.json` lists `[strides, missing_counts_in_order, exact_intact, all_connected]` in lexicographic order for each n. `run/calls.jsonl.gz` contains `[function, positional_arguments, result]` for every main-run call. `run/*metrics.json` record observed wall times; elapsed engine times exclude trace serialization. `lab.py` includes cross-checks and compressed logging, so its total is **not** comparable to baseline decision time as a speed test.

## Model and reference

For n=3^k, each step d sends one third to self and one third each to i±d modulo n. Choose k+1 strides from 1…(n−1)/2 with repetition. A single unknown erased step acts as identity. This is a planner with no feedback. There is no link-distance cost. A symmetric doubly stochastic snapshot preserves unit weights; recycling the published estimates into the next `push_sum` is valid here, **not** for arbitrary graphs. The matrices commute because they are circulant. Different orders permute the loss labels, so sorted multisets suffice for the worst-erasure search. Vertex labels differ by translation and each product is symmetric: one impulse suffices.

Readings x lie in [0,1]^n. A site estimates the common per-queue arrival rate λ = mean(x) using p·x and provisions service μ=p·x+h. Arrivals at each site are modeled as Poisson and independent service times as exponential; the rates are held fixed *after* planning. No queue evolves during consensus. We require finite stationary M/M/1 mean time at every site for every x. This is not a finite-delay SLA. For a probability row p,

```
max_x (λ − p·x) = Σ_i max(1/n − p_i, 0) = TV(p, uniform).
```

Choose ones exactly on the deficient sites. Every surviving signed walk has probability 1/n, so only missing origins contribute. With M missing, robust stability is **strictly** h>M/n. Equality is unstable. We tested h=(m+½)/n, so the first safe integer m is M. Example: lose stride 1 of (1,3,7,11); only sources 2,5,22,25 are missing at site 0. Set precisely these four readings to one. Estimate=0, λ=4/27, h=4.5/27 gives mean system time 54; h=3.5/27 is unstable. Adding back the intact round cannot increase TV.

The independent reference enumerates every sign word in {-1,0,1}^t. It uses no consensus code. The main engine grid tests every full and distinct loss kernel and reruns each worst-case input. `queue_mm1` evaluates the transition and its lower neighbor where present; `connectivity.graph` gates the connected-only arm. The five-site calibration uses the two triangle-free colors of `ramsey(5)`: five vertices, ten links, two degree-two cycles, nine walks giving counts 1,2,2,2,2. This attains the integer balancing lower bound 4/45 but cannot be exact. It motivates the powers-of-three question, not an assumption that all graphs have the same behavior.

## Primary grid and exploratory extension

| Sites | Multisets | Unrestricted optimum (ties) | Exact intact (ties) | All connected (ties) |
|---:|---:|---:|---:|---:|
| 9 | 20 | 2 (4) | 2 (3) | 2 (1) |
| 27 | 1,820 | 4 (9) | 6 (27) | 8 (36) |
| 81, post hoc | 1,086,008 | 14 (135) | 18 (567) | 18 (459) |

Entries are missing counts; divide by n for the strict guard boundary. At 27 every unrestricted optimum has loss vector (4,4,4,4), yet none is exact intact. Its example has intact TV 4/81. At 81, (1,3,9,20,34) gives (14,14,14,14,14). `followup.py` computes reachable supports by circular bit rotations and checks **every** 9/27 row against the sign oracle. At 81, the full grid is a bitset result, *not* a million Genome runs: one optimal example per constraint is checked through the three relevant engines, including all erasures. Its `frontier[j-1]` is the smallest m allowing protection of at least j slots. The unrestricted 81-site frontier is [0,0,2,10,14].

## Why randomization buys exactly two protected slots at tight guard

At m=0 success requires exactly uniform mixing. At Fourier character of order 3^r a stride contributes (1+2cos(2πud/3^r))/3 for u coprime to 3. This vanishes iff d is divisible by 3^(r−1) but not 3^r. Thus exactness requires and suffices to cover every valuation 0 through k−1. A connected snapshot has valuation 0 alone. With k+1 rounds and all levels covered, exactly one level appears twice. Erasing either duplicate preserves coverage; erasing any other destroys it. Missing levels cannot be repaired by erasure.

An oblivious opponent selects a slot without observing the random schedule. Every row protects at most two slots, so the average against uniform erasure is ≤2/(k+1). Place the two duplicates uniformly over pairs to attain equality at each slot. This compresses the enormous game to C(k+1,2) rows (3,6,10); any smaller success set is dominated. `regret_matching` used 10,000 steps on each. The same symmetry yields j/(k+1) for a frontier point with maximal j protected slots by uniformly permuting the optimizer. This is not a guarantee against an opponent that sees the actual draw.

## Why the hedge need not help a deployment

At n=27, fixed plan (1,1,3,9) protects the first two slots; the hedge chooses any of six possible duplicate pairs uniformly. The 240 units are **designed finite-population weights**, not sampled customers. Pre-existing region Z determines the lost slot; population proportions (30,30,20,20)% and hedge assignment probabilities (75,75,25,25)% induce Z→T, Z→Y, T→Y. We compare those two precommitted policies, not re-optimization within each region. Each region × assignment cell crosses all pair draws. Each deployment is a separate unit, with no shared queues or spillover, both arms present, measured deterministic potential outcomes, assignment independent of pair draw given region. Thus consistency, conditional exchangeability, temporal ordering, positivity and measurement assumptions hold by construction. No unobserved variables or selective reporting. Crude difference: 1/2−1/3=+1/6. Paired truth: 0.5−0.6=−0.1. `causal.identify` rejects an empty adjustment; `causal.estimate` adjusting for Z returns −0.1. These numbers test the integration, not an observational causal claim.

## Agent and integration findings

GitHub Copilot CLI, autonomous design and local execution under operator authorization. The [before-run protocol](protocol.md) gives the prompt summary, caveats, hypotheses and frozen predictions. On the four ordered tasks (9 free, 9 connected, 27 free, 27 connected) the agent's initial plans required m=(6,2,18,12); the numerical predictions of the optimum were (2,3,6,8). Exactly one **plan** and two **predictions** matched. Both exhaustive approaches obtained (2,2,4,8). No evidence that Genome beats a competent independent solver or improves language-model reasoning. The practical gain was composability and checking the decision with different representations.

Specific API changes: support ordered regular snapshots with a `weights_preserved` certificate or raw masses/weights; distinguish snapshot from temporal connectivity. Add a batched impulse/sensitivity mode with TV and extremal inputs. Provide a game reduction example with normalized policy sums and a tolerance-qualified interval: at n=27 the raw lower bound was 0.5000000000000597 and upper 0.5, a harmless but real ordering issue when machine-read as a strict certificate. Include per-stratum arm counts in causal results. These are integration suggestions, not claims of failed static-engine specifications.

Related but different questions: [switching networks in repeated decisions](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20777019) and [checkpoint continuation](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20603026). Here snapshots are regular and the objective is **erasure-resilient provisioning**, not the checkpoint problem. No claim of novelty over the broader consensus literature.
