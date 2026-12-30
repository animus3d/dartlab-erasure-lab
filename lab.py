"""One erased communication round: release engines vs exact walk counting (stdlib)."""
import gzip
import hashlib
import itertools as it
import json
import math
import platform
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("run")
OUT.mkdir(exist_ok=True)
TOL = 1e-11
PICKS = {
    9: {"free": (1, 3, 3), "connected": (1, 2, 4)},
    27: {"free": (1, 3, 9, 9), "connected": (1, 2, 8, 13)},
}
PREDICT = {9: {"free": 2, "connected": 3}, 27: {"free": 6, "connected": 8}}


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cuts(word):
    return [word[:j] + word[j + 1:] for j in range(len(word))]


def schedules(n, t):
    return it.combinations_with_replacement(range(1, n // 2 + 1), t)


@cache
def walk(n, word):
    # Independent oracle: count endpoints, never use a stochastic matrix.
    paths = Counter(sum(s*d for s, d in zip(signs, word)) % n
                    for signs in it.product((-1, 0, 1), repeat=len(word)))
    return [paths[i] for i in range(n)]


def reference():
    answer = {}
    for n, t in [(9, 3), (27, 4)]:
        cells = []
        for w in schedules(n, t):
            missing = [walk(n, v).count(0) for v in cuts(w)]
            intact = len(set(walk(n, w))) == 1
            connected = all(math.gcd(d, n) == 1 for d in w)
            cells.append([w, missing, intact, connected])
        answer[n] = cells
    return answer


def summarize(cells):
    result = {}
    for name, subset in [
        ("free", cells), ("connected", [c for c in cells if c[3]]),
        ("exact_intact", [c for c in cells if c[2]])
    ]:
        minima = [max(c[1]) for c in subset]
        value = min(minima)
        winners = [c for c in subset if max(c[1]) == value]
        result[name] = {"count": len(subset), "m": value, "winners": len(winners),
                        "example": winners[0], "histogram": dict(sorted(Counter(minima).items())),
                        "best_protected_slots": max(c[1].count(0) for c in subset)}
    return result


def baseline():
    start = time.perf_counter_ns()
    answer = reference()
    summary = {n: summarize(cells) for n, cells in answer.items()}
    elapsed = time.perf_counter_ns() - start
    dump(OUT / "oracle.json", answer)
    dump(OUT / "oracle-summary.json", summary)
    dump(OUT / "oracle-metrics.json", {"wall_ns": elapsed})
    return elapsed


if sys.argv[1] == "--oracle":
    print("Exact no-Genome baseline ns:", baseline())
    sys.exit(0)

engine_dir = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(engine_dir))
import causal, connectivity, push_sum, queue_mm1, ramsey, regret_matching

manifest = json.loads((engine_dir / "SHA256SUMS.json").read_text())
hashes = {Path(m.__file__).name: sha(Path(m.__file__)) for m in
          (causal, connectivity, push_sum, queue_mm1, ramsey, regret_matching)}
assert all(manifest[k] == v for k, v in hashes.items())
calls, elapsed = Counter(), Counter()
errors = defaultdict(float)
checks = Counter()


def call(fn, *args):
    name = fn.__module__ + "." + fn.__name__
    calls[name] += 1
    t0 = time.perf_counter_ns()
    out = fn(*args)
    elapsed[name] += time.perf_counter_ns() - t0
    trace.write((json.dumps([name, args, out], separators=(",", ":"), allow_nan=False) + "\n").encode())
    return out


def check(label, a, b):
    e = abs(a - b)
    assert e <= TOL, (label, a, b)
    checks[label] += 1
    errors[label] = max(errors[label], e)


def step(x, edges):
    directed = edges + [[v, u] for u, v in edges]
    res = call(push_sum.push_sum, dict(initial=x, steps=1, edges=directed))
    check("mass_error", res["mass_error"], 0)
    check("weight_error", res["weight_error"], 0)
    return res["estimates"]


def warmup():
    red = call(ramsey.ramsey, {"nodes": 5})["red_edges"]
    blue = [list(e) for e in it.combinations(range(5), 2) if list(e) not in red]
    p = [1, 0, 0, 0, 0]
    for edges in [red, blue]:
        assert call(connectivity.graph, {"nodes": 5, "edges": edges})["component_sizes"] == [5]
        assert set(Counter(it.chain.from_iterable(edges)).values()) == {2}
        p = step(p, edges)
    tv = sum(abs(x - 1/5) for x in p) / 2
    check("C5_TV", tv, 4/45)
    return {"red": red, "blue": blue, "impulse": p, "TV": tv}


@cache
def snapshot(n, d):
    edges = [[i, (i+d) % n] for i in range(n)]
    sizes = call(connectivity.graph, dict(nodes=n, edges=edges))["component_sizes"]
    assert len(sizes) == math.gcd(n, d)
    return edges, len(sizes) == 1


def run_word(n, w, x):
    for d in w:
        x = step(x, snapshot(n, d)[0])
    return x


@cache
def impulse(n, word):
    p = run_word(n, word, [1] + [0]*(n-1))
    counts = walk(n, word)
    for prob, count in zip(p, counts):
        check("path_probability", prob, count / (3**len(word)))
    return p


@cache
def loss(n, word):
    p = impulse(n, word)
    # Symmetric circulants make row 0 equal to column 0.
    x = [int(z < 1/n - TOL) for z in p]
    local = run_word(n, word, x)[0]
    lam = sum(x)/n
    check("deficit", lam - local, sum(abs(z - 1/n) for z in p)/2)
    assert 3**len(word) == n
    # Check both sides of the transition, not just the successful setting.
    threshold = round(n * (lam-local))
    safe = []
    for m in sorted({0, max(0, threshold-1), threshold}):
        mu = local + (m + 0.5)/n
        out = call(queue_mm1.queue, dict(arrival_rate=lam, service_rate=mu))
        assert out["stable"] == (m >= walk(n, word).count(0))
        if out["stable"]:
            safe.append(m)
            check("queue_time", out["mean_system_time"], n/(m+0.5-threshold))
        else:
            assert out["mean_system_time"] is None
    return min(safe)


def row(n, word):
    p = impulse(n, word)
    return [word, [loss(n, v) for v in cuts(word)],
            max(p) - min(p) < TOL, all(snapshot(n, d)[1] for d in word)]


def game(n, t):
    # Each two-slot protection mask is achievable. Any smaller mask is dominated.
    words, payoff = [], []
    for i, j in it.combinations(range(t), 2):
        other = iter(3**k for k in range(1, t-1))
        w = tuple(1 if pos in (i, j) else next(other) for pos in range(t))
        words.append(w)
        payoff.append([int(s == 0) for s in row(n, w)[1]])
        assert [k for k, a in enumerate(payoff[-1]) if a] == [i, j]
    solved = call(regret_matching.regret, {"payoffs": payoff, "steps": 10000})
    for field in ["lower_value", "upper_value"]:
        check("minimax", solved[field], 2/t)
    for prob in solved["row_policy"]:
        check("uniform_mix", prob, 1/len(words))
    return dict(words=words, payoff=payoff, regret=solved)


def deployment(payoff):
    # One unit = a deployment. Enumerate all pair draws in each assignment cell.
    rows, paired, strata = [], [], []
    for z, blocks in enumerate([3, 3, 2, 2]):
        for pair in payoff:
            for a in range(4):
                t = int(a < (3 if z < 2 else 1))
                y0, y1 = payoff[0][z], pair[z]
                rows.extend([dict(Z=z, T=t, Y=y1 if t else y0)]*blocks)
                paired.extend([y1-y0]*blocks)
        strata.append([z, payoff[0][z], sum(p[z] for p in payoff)/len(payoff)])
    protocol = dict(treatment="T", outcome="Y", estimand="ATE", selection="unselected",
                    observed=["Z", "T", "Y"], confounders=["Z"], adjust=["Z"],
                    mediators=[], colliders=[], edges=[["Z","T"],["Z","Y"],["T","Y"]],
                    consistency=True, exchangeability=True, measurement=True,
                    temporal_order=True, no_interference=True, positivity=True)
    blocked = call(causal.identify, dict(protocol, adjust=[]))
    assert blocked["reason"] == "open backdoor"
    fit = call(causal.estimate, protocol, rows)
    means = []
    for t in (0, 1):
        group = [r["Y"] for r in rows if r["T"] == t]
        means.append(Fraction(sum(group), len(group)))
    truth = Fraction(sum(paired), len(rows))
    check("ATE", fit["estimate"], float(truth))
    return dict(units=len(rows), conditional_means=strata, crude_means=list(map(str, means)),
                crude=str(means[1]-means[0]), truth=str(truth), adjusted=fit, unadjusted=blocked)


def investigate():
    result = {"warmup": warmup(), "grid": {}, "games": {}, "ablation": []}
    oracle = json.loads((OUT / "oracle.json").read_text())
    for n, t in [(9, 3), (27, 4)]:
        cells = [row(n, w) for w in schedules(n, t)]
        assert json.loads(json.dumps(cells)) == oracle[str(n)]
        result["grid"][n] = summary = summarize(cells)
        for arm, pick in PICKS[n].items():
            cell = next(c for c in cells if c[0] == pick)
            assert arm == "free" or cell[3]
            result["ablation"].append(dict(n=n, arm=arm, pick=pick, loss=cell[1],
                                            picked_m=max(cell[1]), forecast=PREDICT[n][arm],
                                            optimal_m=summary[arm]["m"]))
    for n, t in [(9, 3), (27, 4), (81, 5)]:
        result["games"][n] = game(n, t)
    result["deployment"] = deployment(result["games"][27]["payoff"])
    result.update(engine_hashes=hashes, call_counts=dict(calls), checks=checks,
                  largest_abs_error=errors, protocol_sha256=sha(HERE / "protocol.md"),
                  oracle_sha256=sha(OUT / "oracle.json"))
    return result


started = datetime.now(timezone.utc).isoformat()
wall, cpu = time.perf_counter_ns(), time.process_time_ns()
with gzip.GzipFile(OUT / "calls.jsonl.gz", "wb", mtime=0) as trace:
    results = investigate()
wall_ns, cpu_ns = time.perf_counter_ns()-wall, time.process_time_ns()-cpu
dump(OUT / "results.json", results)
metrics = dict(utc_start=started, python=sys.version, os=platform.platform(),
               wall_ns=wall_ns, cpu_ns=cpu_ns, engine_ns=dict(elapsed),
               script_sha256=sha(HERE / "lab.py"), results_sha256=sha(OUT / "results.json"),
               calls_sha256=sha(OUT / "calls.jsonl.gz"))
dump(OUT / "metrics.json", metrics)
print(json.dumps(metrics, indent=2))
