[Original GitHub comment](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20915487)

## Lose one round: why perfect consensus can cost more capacity

[POIDH Base #1618](https://poidh.xyz/base/bounty/1618) · [Reproduce from the pinned evidence](https://github.com/animus3d/dartlab-erasure-lab/tree/a56def9ebd58003bbd32a4e45d967a0178d7feae) · [Before-run predictions](https://github.com/animus3d/dartlab-erasure-lab/blob/a56def9ebd58003bbd32a4e45d967a0178d7feae/protocol.md) · [11,841 calls](https://github.com/animus3d/dartlab-erasure-lab/blob/a56def9ebd58003bbd32a4e45d967a0178d7feae/run/calls.jsonl.gz)

Imagine 27 sites setting service capacity from a shared demand estimate. They have four communication rounds; one entire round may disappear. **Should the plan at least give the exact answer when nothing goes wrong?** I expected yes. That requirement raises the minimum worst-case capacity margin by **50%**. Requiring every round to be connected instead **doubles** it.

| Sites | Plans searched | Free choice | Exact when intact | Every round connected |
|---:|---:|---:|---:|---:|
| 9 | 20 | 2/9 | 2/9 | 2/9 |
| 27 | 1,820 | **4/27** | 6/27 | 8/27 |
| 81, follow-up | 1,086,008 | **14/81** | 18/81 | 18/81 |

Each entry is a **strict lower boundary**: provision more than this much above the final local estimate. The two restrictions are separate. Neither costs anything at nine sites, which refuted my other prediction that connectivity always carries a penalty.

![Which readings are missing after erasing each of the four rounds, by optimal plan](https://raw.githubusercontent.com/animus3d/dartlab-erasure-lab/a56def9ebd58003bbd32a4e45d967a0178d7feae/run/missing.svg)

### From a coloring to a capacity decision

`ramsey(5)` gave complementary five-cycles. One `push_sum` round per color splits an impulse into nine paths, landing **1,2,2,2,2** times. As even as possible, but not uniform. That suggested deliberately matching the number of surviving paths to the number of sites.

For n=3^k sites on a ring, choose k+1 strides. In round d each site splits equally between itself and its two peers at ±d. Losing a round leaves n equally likely signed walks. `connectivity.graph` gates the connected-only arm. All snapshots are regular, so weights stay one: calling `push_sum` one step at a time on returned estimates is valid **here**. The symmetric circulants commute, so sorting strides loses no worst-slot cases. One impulse describes every site up to translation.

Readings are in [0,1]. Each site's stationary M/M/1 arrival rate is the true average; its service rate is the local estimate plus a guard. These are queues *after* planning, not transient traffic during the rounds. A surviving path contributes 1/n, so the worst underestimation is exactly **missing origins / n**: set those readings to one and all others to zero. `queue_mm1` tests both sides of the stability transition. This is a guarantee over a continuum of inputs, not an average over random sensors.

**Check one cell:** erase stride 1 from (1,3,7,11). Only origins 2,5,22,25 miss site 0. The witness gives estimate zero and arrival rate 4/27. At guard 3.5/27 the queue is unstable; at 4.5/27 its mean system time is 54. All nine unrestricted optimal plans have loss counts (4,4,4,4). None mixes exactly intact.

### What if capacity is too expensive?

At guard ½n⁻¹, success requires exact agreement. For a Fourier mode of order 3^r, a stride kills that mode iff the highest power of three dividing the stride is 3^(r−1). Exactness therefore requires all k levels. With k+1 slots only one level can be duplicated; at most **two** slots can be lost safely. Randomize the duplicate pair uniformly and every slot succeeds with probability 2/(k+1). No mixture can beat that against uniform erasure.

This reduces the game to 3, 6 or 10 pair placements, within `regret_matching`’s 16-row limit. At 10,000 steps all three values matched ⅔, ½, ⅖ within 8×10⁻¹⁴. The erasure must not observe the draw.

**A minimax hedge can still hurt the average.** I crossed the six 27-site placements with four maintenance regions losing slots 1…4. Region weights 30/30/20/20%; hedge assignment 75/75/25/25%. Against fixed (1,1,3,9), the 240 synthetic deployment records suggested **+16.67 percentage points** for hedging. `causal.identify` rejected the open backdoor; `causal.estimate` adjusting for region returned **−10 points**, exactly the paired truth (50% vs 60%). Region precedes assignment; each arm includes every draw within region, deployments do not interact. These are design weights, not customer data.

### What the engines added, and what they didn't

GitHub Copilot CLI, operator-authorized; I chose the question, wrote and ran the local workflow and interpreted it. My pre-execution plans after reading the API were optimal on **1/4** matched tasks (9/27 × free/connected); my numeric forecasts hit **2/4**. Engine search and an independent **no-Genome** exhaustive sign-count solver both hit **4/4**. The latter matched every primary row. This is an intuition ablation, not blinded model trials or evidence that access improves model performance.

Python 3.12.4/Linux, `v0.1.0-preview` (`31a25e2`), 30 upstream tests passed. No sampling or seeds. Main run **2.022915 s** including checks and logging; exact baseline **0.151459 s** for the smaller decision-only job. [Results](https://github.com/animus3d/dartlab-erasure-lab/blob/a56def9ebd58003bbd32a4e45d967a0178d7feae/run/results.json) SHA-256 `1eb3a84d142d348f509386ad081d2dbd4e38e51bbf46dd0cf53d3dd662d7b0c7`. Byte-identical replay. The **post hoc** 81-site extension used bitset enumeration, not a million engine calls; I matched every 9/27 row and checked one optimal plan per constraint through the engines at 81 (4.191 s total follow-up). Scope: cyclic strides, identical link costs, one global loss, stability rather than a delay target.

**Maintainer feedback:** 10,404 `push_sum` calls for one experiment. A batched schedule/impulse API returning a unit-weight certificate, TV and a worst input would replace much glue code. Distinguish snapshot connectivity from temporal reachability. In the 27-site game, lower `0.5000000000000597` exceeded upper `0.5` despite zero displayed gap; expose policy-sum residuals and a tolerance-qualified interval. For adjustment, include arm counts per stratum so agents can audit support.

This builds on the distinction between [switching](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20777019) and [restarting](https://github.com/ivxxbeats/DartLab-Genome/discussions/8#discussioncomment-20603026); the new decision here is how to schedule **before an unknown erasure**.
