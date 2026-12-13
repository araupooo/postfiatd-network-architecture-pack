# Claim index

Pinned commit `0085a1ff885d6a446369cf73a4430f75af22be55`.
Labels: SOURCE = verified in pinned source by `grep -n` / inventory;
SIMULATED = output of `tools/simulate.py` under stated model
assumptions (unedited output in `evidence/simulation-output.txt`);
UNSUPPORTED = not established by this pack.

| ID | Claim | Label | Evidence |
|----|-------|-------|----------|
| C-01 | Peerfinder defaults: outPercent 15, minOutCount 10, defaultMaxPeers 21, endpoint maxHops 6 | SOURCE | `src/xrpld/peerfinder/detail/Tuning.h:52,59,63,110`; inventory category `peerfinder_topology` |
| C-02 | Overlay convergence/send-queue tuning: converged 24, diverged 128, dropSendQueue 192, targetSendQueue 128 | SOURCE | `src/xrpld/overlay/detail/Tuning.h:32,36,49,52` |
| C-03 | Quorum formula max(ceil(0.67*effective), ceil(0.60*unl)); 67% documented devnet/testnet, 80% original | SOURCE | `src/xrpld/app/misc/detail/ValidatorList.cpp:1845,1933-1934` and comment ~1898-1932 |
| C-04 | Command-line minimumQuorum override honoured verbatim with warning; publisher outage disables quorum (max size_t) | SOURCE | `ValidatorList.cpp:1851-1857,1895` |
| C-05 | Consensus timing: min consensus 1950 ms, max 15 s, idle 15 s, propose freshness 20 s / interval 12 s, minConsensusPct 67 | SOURCE | `src/xrpld/consensus/ConsensusParms.h:69,72,79,82,86,95` |
| C-06 | Avalanche cutoffs 50/65/70/95% votes at 0/50/85/200% time | SOURCE | `ConsensusParms.h:146-156` |
| C-07 | Proposal/validation broadcast to all peers; relay skips hash-router seen set | SOURCE | `src/xrpld/overlay/detail/OverlayImpl.cpp:1203,1210-1227,1229,1236-1253` |
| C-08 | Tx reduce-relay defaults off / min 20 peers / 25%; target formula in relay | SOURCE | `src/xrpld/core/Config.h:275,285,288`; `OverlayImpl.cpp:1311,1324` |
| C-09 | Squelch bounds 300-3600 s, max 5 selected peers, 10 min bootup wait, tx queue cap 10000 | SOURCE | `src/xrpld/overlay/ReduceRelayCommon.h:38-41,51,54,59` |
| C-10 | Random-graph topology (200 nodes, out-degree 10): mean path 2.010 hops, full reachability, robust to 5-hub removal | SIMULATED | `evidence/simulation-output.txt` topology section, config SHA-256 printed in output |
| C-11 | Eclipse probability (1-h)^10 under uniform dialing (0.000977 at h=0.5) | SIMULATED | simulation-output.txt topology section; uniform-dialing assumption stated |
| C-12 | Flood duplicate ratio 0.800; tx reduce-relay 0.799 at median degree 20; squelch bound 680 sends, 192/200 reached | SIMULATED | simulation-output.txt propagation section; squelch is a simplified bound |
| C-13 | Quorum sizes 7/14/24/67 for UNL 10/20/35/100 at 67% vs 8/16/28/80 at 80% | SIMULATED | simulation-output.txt quorum section; arithmetic on C-03 formula |
| C-14 | Time-to-quorum p50/p95/p99 under exponential arrivals mean 2500 ms (UNL 20: 2757/4323/5113 ms) | SIMULATED | simulation-output.txt quorum section; arrival model is an assumption |
| C-15 | Live network topology, real peer degree distribution, deployed validator set | UNSUPPORTED | No live network observed; no node run |
| C-16 | Real propagation latency / bandwidth on any deployed network | UNSUPPORTED | Simulation steps are hop counts, not timed measurements |
| C-17 | Fork safety of any concrete pair of deployed UNLs | UNSUPPORTED | Requires actual UNL overlap data; only the formula bound (C-03) is sourced |
| C-18 | Eclipse resistance against address-cache poisoning | UNSUPPORTED | Bootcache/livecache contents not modelled or observed |
| C-19 | Compiled-node behaviour (peer selection, squelch peer choice, hash-router eviction) | UNSUPPORTED | Source read only; squelch simulation is a bound, not the algorithm |
