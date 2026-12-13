#!/usr/bin/env python3
"""Deterministic topology / propagation / ledger-close simulations.

Standard library only, fixed seeds, no network, no wall-clock input.
Parameters are taken from the pinned source constants cited in
docs/assessment.md (peerfinder Tuning, ConsensusParms, ReduceRelayCommon,
ValidatorList::calculateQuorum, Config reduce-relay defaults).
Each scenario prints the full SHA-256 of its canonical JSON configuration.
"""
import hashlib
import json
import math
import random
from collections import deque


def digest(cfg):
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def build_graph(n, out_degree, rng):
    """Each node dials out_degree distinct peers; edges treated undirected
    for reachability (a peer connection carries traffic both ways)."""
    adj = {i: set() for i in range(n)}
    for i in range(n):
        targets = set()
        while len(targets) < min(out_degree, n - 1):
            t = rng.randrange(n)
            if t != i:
                targets.add(t)
        for t in targets:
            adj[i].add(t)
            adj[t].add(i)
    return adj


def bfs_distances(adj, src, banned=frozenset()):
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in sorted(adj[u]):
            if v not in dist and v not in banned:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def topology():
    cfg = {"scenario": "topology", "n": 200, "out_degree": 10,
           "default_max_peers": 21, "seed": 42, "sources": 20}
    print("== topology ==")
    print("config_sha256=" + digest(cfg))
    rng = random.Random(cfg["seed"])
    adj = build_graph(cfg["n"], cfg["out_degree"], rng)
    degrees = sorted(len(adj[i]) for i in adj)
    print(f"nodes={cfg['n']} out_degree={cfg['out_degree']} "
          f"degree_min={degrees[0]} degree_median={degrees[len(degrees)//2]} "
          f"degree_max={degrees[-1]} degree_mean={sum(degrees)/len(degrees):.2f}")
    all_hops, diameters, reached = [], [], []
    for s in range(cfg["sources"]):
        d = bfs_distances(adj, s * 10)
        reached.append(len(d))
        diameters.append(max(d.values()))
        all_hops.extend(d.values())
    print(f"reachable_min={min(reached)}/{cfg['n']} "
          f"mean_hops={sum(all_hops)/len(all_hops):.3f} "
          f"max_hops_over_sources={max(diameters)}")
    # Hub removal: drop the 5 highest-degree nodes, re-measure reachability.
    hubs = sorted(adj, key=lambda i: (-len(adj[i]), i))[:5]
    d = bfs_distances(adj, 0, banned=frozenset(hubs))
    print(f"hubs_removed={hubs} reachable_from_0={len(d)}/{cfg['n']-5} "
          f"mean_hops={sum(d.values())/max(len(d),1):.3f}")
    # Eclipse bound: an attacker must occupy all out_degree slots; with
    # honest fraction h of dialable addresses, P(all slots attacker) =
    # (1-h)**out_degree under uniform random dialing (model assumption).
    for honest in (0.9, 0.75, 0.5):
        print(f"eclipse_p_all_outbound_attacker honest_fraction={honest} "
              f"p={(1-honest)**cfg['out_degree']:.6f}")
    return adj


def propagate(adj, mode, rng, tx_min_peers=20, tx_pct=25, max_selected=5):
    """One message from node 0. Returns (steps_to_67, steps_to_95,
    total_sends, duplicates). Modes: flood (send to all neighbours except
    sender), tx_reduce (relay to min_peers + pct of remainder, rest get
    hash-only queue, modelled as not receiving the body this round),
    squelch (at most max_selected relay sources per validator: each node
    forwards only if it is among first max_selected receivers at its hop;
    simplified bound, see assessment)."""
    n = len(adj)
    seen = {0}
    frontier = {0}
    sends = duplicates = 0
    step = 0
    t67 = t95 = None
    parent = {0: -1}
    while frontier and len(seen) < n and step < 50:
        step += 1
        nxt = set()
        for u in sorted(frontier):
            nbrs = [v for v in sorted(adj[u]) if v != parent.get(u, -1)]
            if mode == "flood":
                targets = nbrs
            elif mode == "tx_reduce":
                unseen = [v for v in nbrs if v not in seen]
                if len(nbrs) <= tx_min_peers:
                    targets = nbrs
                else:
                    k = tx_min_peers + (len(nbrs) - tx_min_peers) * tx_pct // 100
                    pool = list(nbrs)
                    rng.shuffle(pool)
                    targets = pool[:k]
                    # hash-only queue reaches the rest one step later via
                    # a later fetch; modelled by still marking unseen
                    # neighbours as reached next step through queue.
                    for v in unseen:
                        if v not in targets:
                            nxt.add(v)
                            parent.setdefault(v, u)
            elif mode == "squelch":
                targets = nbrs  # forwarding gate applied below
            else:
                raise ValueError(mode)
            for v in targets:
                sends += 1
                if v in seen:
                    duplicates += 1
                elif v not in nxt:
                    nxt.add(v)
                    parent.setdefault(v, u)
        if mode == "squelch":
            # Only max_selected of the newly reached nodes relay onward;
            # the rest receive but do not forward this validator's message.
            ordered = sorted(nxt)
            frontier = set(ordered[:max_selected]) if step > 1 else set(ordered)
            seen |= nxt
        else:
            seen |= nxt
            frontier = nxt
        if t67 is None and len(seen) >= math.ceil(0.67 * n):
            t67 = step
        if t95 is None and len(seen) >= math.ceil(0.95 * n):
            t95 = step
    return t67, t95, sends, duplicates, len(seen)


def propagation(adj):
    cfg = {"scenario": "propagation", "seed": 7, "tx_min_peers": 20,
           "tx_relay_percentage": 25, "max_selected_peers": 5,
           "modes": ["flood", "tx_reduce", "squelch"]}
    print("== propagation ==")
    print("config_sha256=" + digest(cfg))
    for mode in cfg["modes"]:
        rng = random.Random(cfg["seed"])
        t67, t95, sends, dup, reached = propagate(adj, mode, rng)
        print(f"mode={mode} reached={reached}/{len(adj)} steps_to_67pct={t67} "
              f"steps_to_95pct={t95} sends={sends} duplicates={dup} "
              f"duplicate_ratio={dup/max(sends,1):.3f}")


def quorum_and_close():
    cfg = {"scenario": "quorum_close", "unl_sizes": [10, 20, 35, 100],
           "quorum_pct": 0.67, "negative_unl_floor_pct": 0.60,
           "avalanche": [[0, 50], [50, 65], [85, 70], [200, 95]],
           "ledger_min_consensus_ms": 1950, "ledger_max_consensus_s": 15,
           "ledger_idle_interval_s": 15, "propose_freshness_s": 20,
           "propose_interval_s": 12, "seed": 1234, "trials": 2000}
    print("== quorum_and_ledger_close ==")
    print("config_sha256=" + digest(cfg))
    for unl in cfg["unl_sizes"]:
        q67 = max(math.ceil(unl * 0.67), math.ceil(unl * 0.60))
        q80 = math.ceil(unl * 0.80)
        # Byzantine bound from source comment: t <= n - q (liveness side).
        print(f"unl={unl} quorum_67pct={q67} quorum_80pct={q80} "
              f"max_byzantine_tolerated_67={unl-q67} "
              f"max_byzantine_tolerated_80={unl-q80} "
              f"max_unique_between_two_unls_67_lt={0.33*unl:.2f}")
    # Validation arrival model: each trusted validator's validation arrives
    # after Exp(mean=2500ms) network+processing delay (model assumption);
    # ledger can be validated once quorum-th arrival lands, bounded below
    # by ledgerMIN_CONSENSUS. Deterministic seed.
    rng = random.Random(cfg["seed"])
    for unl in (20, 35):
        q = max(math.ceil(unl * 0.67), math.ceil(unl * 0.60))
        times = []
        for _ in range(cfg["trials"]):
            arrivals = sorted(rng.expovariate(1 / 2500.0) for _ in range(unl))
            times.append(max(arrivals[q - 1], cfg["ledger_min_consensus_ms"]))
        times.sort()
        print(f"unl={unl} quorum={q} time_to_quorum_ms "
              f"p50={times[len(times)//2]:.0f} p95={times[int(len(times)*0.95)]:.0f} "
              f"p99={times[int(len(times)*0.99)]:.0f} "
              f"frac_over_max_consensus_15s="
              f"{sum(1 for t in times if t > 15000)/len(times):.4f}")
    print("avalanche_cutoffs=" + ",".join(
        f"{t}%time->{p}%votes" for t, p in cfg["avalanche"]))


def main():
    adj = topology()
    propagation(adj)
    quorum_and_close()
    print("done")


if __name__ == "__main__":
    main()
