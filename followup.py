"""Post hoc, exact support search. Cross-check every small row and 81-site winners."""
import itertools as it
import json
import sys
import time
from functools import cache
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from connectivity import graph
from push_sum import push_sum
from queue_mm1 import queue

out = Path(sys.argv[2])
small = json.loads((out / "oracle.json").read_text())
start = time.perf_counter_ns()
results = {}


def valuation(x):
    return 1 + valuation(x//3) if x % 3 == 0 else 0


def search(n, k):
    full = (1 << n) - 1

    @cache
    def mask(w):
        if not w:
            return 1
        x, d = mask(w[:-1]), w[-1]
        return (x | x << d | x >> (n-d) | x >> d | x << (n-d)) & full

    @cache
    def cost(w):
        return n - mask(w).bit_count()

    categories = {name: {"examined": 0, "m": n, "ties": 0, "frontier": [n]*(k+1)}
                  for name in ["free", "connected", "exact_intact"]}
    levels = {i: valuation(i) for i in range(1, n//2+1)}
    for index, w in enumerate(it.combinations_with_replacement(levels, k+1)):
        losses = [cost(w[:j]+w[j+1:]) for j in range(k+1)]
        v = {levels[s] for s in w}
        if n < 81:
            assert small[str(n)][index] == [list(w), losses, len(v) == k, v == {0}]
        ordered = sorted(losses)
        for title, allowed in (("free", True), ("connected", v == {0}),
                               ("exact_intact", len(v) == k)):
            if not allowed:
                continue
            r = categories[title]
            r["examined"] += 1
            for j, x in enumerate(ordered):
                if x < r["frontier"][j]:
                    r["frontier"][j] = x
            if ordered[-1] < r["m"]:
                r.update(m=ordered[-1], ties=0, example=w, losses=losses)
            if ordered[-1] == r["m"]:
                r["ties"] += 1
    for title, r in categories.items():
        w = r["example"]
        test = []
        for j in range(k+2):
            keep = w[:j]+w[j+1:]
            y = [1] + [0]*(n-1)
            for d in keep:
                edges = [[i, (i+d) % n] for i in range(n)]
                sizes = graph(dict(nodes=n, edges=edges))["component_sizes"]
                assert len(sizes) == 3**levels[d]
                y = push_sum(dict(initial=y, edges=edges+[[b,a] for a,b in edges],
                                  steps=1))["estimates"]
            if j < len(w):
                missing = [i for i, a in enumerate(y) if a == 0]
                assert len(missing) == r["losses"][j]
                q = queue(dict(arrival_rate=len(missing)/n, service_rate=(r["m"]+0.5)/n))
                assert q["stable"]
                test.append({"missing_indices": missing, "W": q["mean_system_time"]})
            else:
                tv = sum(abs(a-1/n) for a in y)/2
                assert (tv < 1e-11) == (len({levels[d] for d in w}) == k)
                r["intact_TV"] = tv
        r["witnesses"] = test
    return categories


for k in (2, 3, 4):
    results[3**k] = search(3**k, k)
duration = time.perf_counter_ns()-start
(out / "followup.json").write_text(json.dumps(results, indent=2)+"\n")
(out / "followup-metrics.json").write_text(json.dumps({"wall_ns": duration})+"\n")
print("Post hoc support search + finalist checks (ns):", duration)
