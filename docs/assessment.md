# postfiatd network architecture assessment

Pinned source: postfiatd commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line citations were
verified with `grep -n` against a local checkout of that commit.
`evidence/inventory.json` is the unedited output of `tools/inventory.py`
(158 files scanned, 532 file:line entries, 6 categories).
`evidence/simulation-output.txt` is the unedited output of
`tools/simulate.py` (Python 3 standard library only, fixed seeds).
Simulation numbers are model outputs under the stated assumptions, not
measurements of a running network.

## 1. Peer overlay and topology

- Peer discovery/connection policy constants live in
  `src/xrpld/peerfinder/detail/Tuning.h`: `outPercent = 15` (line 52),
  `minOutCount = 10` (line 59), `defaultMaxPeers = 21` (line 63),
  `maxHops = 6` for endpoint gossip (line 110),
  `numberOfEndpoints = 2 * maxHops` (line 113).
- Overlay tuning in `src/xrpld/overlay/detail/Tuning.h`:
  `convergedLedgerLimit = 24` (line 32), `divergedLedgerLimit = 128`
  (line 36), `dropSendQueue = 192` (line 49), `targetSendQueue = 128`
  (line 52).
- Simulation (200 nodes, each dialing 10 outbound peers uniformly at
  random, edges undirected): degree min/median/max 12/20/29, mean 19.58;
  every sampled source reached all 200 nodes, mean shortest path 2.010
  hops, maximum 3 hops. Removing the 5 highest-degree nodes left the
  graph fully connected (195/195 reachable from node 0, mean 1.990
  hops). Under uniform random dialing, the probability that all 10
  outbound slots are attacker-controlled is (1-h)^10 for honest dialable
  fraction h: ~1e-6 at h=0.75, 0.000977 at h=0.5. These are properties
  of the random-graph model, not of the live peer set; real dialing is
  biased by bootcache/livecache contents and address availability.

## 2. Validator list and quorum

- `ValidatorList::calculateQuorum` is at
  `src/xrpld/app/misc/detail/ValidatorList.cpp:1845`. A command-line
  `minimumQuorum_` override is honoured verbatim with a warning log
  (lines 1851-1857). If too many publisher lists are unavailable, quorum
  is disabled by returning `numeric_limits<size_t>::max()` (line 1895).
- The quorum formula (lines 1933-1934) is
  `max(ceil(effectiveUnlSize * 0.67), ceil(unlSize * 0.60))`. The
  accompanying comment (lines ~1898-1932) states the 67% value balances
  fork safety, liveness, and UNL overlap, notes the original XRPL value
  is 80%, and states the 67% value is for devnet/testnet and should be
  reverted to 80% for mainnet. The 60% floor is the negative-UNL
  absolute minimum quorum.
- Simulation of the formula: UNL 10/20/35/100 gives quorum 7/14/24/67
  at 67% versus 8/16/28/80 at 80%; tolerated Byzantine validators
  (n - q, liveness side) 3/6/11/33 versus 2/4/7/20. Per the source
  comment's derivation, a 67% quorum keeps fork safety only while the
  two UNLs' unique validators sum to less than 0.33*n of the smaller
  UNL (e.g. < 6.60 validators at n=20, < 11.55 at n=35).

## 3. Ledger close and consensus timing

- Parameters in `src/xrpld/consensus/ConsensusParms.h`:
  `validationVALID_WALL` 5 min (line 51), `validationVALID_LOCAL` 3 min
  (line 59), `validationVALID_EARLY` 3 min (line 66),
  `proposeFRESHNESS` 20 s (line 69), `proposeINTERVAL` 12 s (line 72),
  `minCONSENSUS_PCT = 67` (line 79), `ledgerIDLE_INTERVAL` 15 s
  (line 82), `ledgerMIN_CONSENSUS` 1950 ms (line 86),
  `ledgerMAX_CONSENSUS` 15 s (line 95).
- Avalanche cutoffs (lines 146-156): init 0% time -> 50% votes, mid
  50% -> 65%, late 85% -> 70%, stuck 200% -> 95%.
- Simulation (validation arrivals exponential, mean 2500 ms, model
  assumption; time-to-quorum floored at `ledgerMIN_CONSENSUS`):
  UNL 20/quorum 14 gives p50 2757 ms, p95 4323 ms, p99 5113 ms;
  UNL 35/quorum 24 gives p50 2817 ms, p95 3970 ms, p99 4434 ms; no
  trial exceeded the 15 s `ledgerMAX_CONSENSUS` bound. Larger UNLs
  tighten the tail because the quorum-th order statistic concentrates.

## 4. Propagation: flood, tx reduce-relay, squelch

- Proposal/validation broadcast sends to every peer
  (`OverlayImpl::broadcast`, `src/xrpld/overlay/detail/OverlayImpl.cpp:1203`
  and `:1229`); relay variants skip peers the hash router marks as
  already-seen via `shouldRelay` (lines 1210-1227, 1236-1253).
- Transaction reduce-relay defaults in `src/xrpld/core/Config.h`:
  `TX_REDUCE_RELAY_ENABLE = false` (line 275),
  `TX_REDUCE_RELAY_MIN_PEERS = 20` (line 285),
  `TX_RELAY_PERCENTAGE = 25` (line 288). When enabled and peer count
  exceeds the minimum, relay targets are
  `MIN_PEERS + (total - minRelay) * PERCENTAGE / 100`
  (`OverlayImpl.cpp:1324`); non-selected peers receive the hash via
  `addTxQueue` instead of the body.
- Squelch (proposal/validation reduce-relay) constants in
  `src/xrpld/overlay/ReduceRelayCommon.h`: squelch duration bounded by
  `MIN_UNSQUELCH_EXPIRE` 300 s (line 38) and
  `MAX_UNSQUELCH_EXPIRE_PEERS` 3600 s (line 41),
  `MAX_SELECTED_PEERS = 5` relay sources per validator (line 51),
  `WAIT_ON_BOOTUP` 10 min before the feature activates (line 54),
  `MAX_TX_QUEUE_SIZE = 10000` aggregated hashes per peer (line 59).
- Simulation on the section-1 graph: flooding reached 200/200 nodes in
  3 steps to 95% with 3380 sends and duplicate ratio 0.800. Tx
  reduce-relay (min 20 peers, 25%) barely differed (3271 sends,
  duplicate ratio 0.799) because median degree 20 rarely exceeds the
  20-peer minimum, so the reduction branch seldom engages at default
  peer counts. The simplified squelch bound (at most 5 forwarders per
  hop after the first) cut sends to 680 (duplicate ratio 0.454) but
  reached only 192/200 nodes and needed 5 steps to 95% — the
  coverage/latency cost that the real peer-selection and unsquelch
  timers exist to bound. The squelch model is a bound, not a faithful
  reimplementation of `Squelch` peer selection.

## 5. Method and limits

Inventory regexes are category keyword scans; they establish where the
surfaces are, not that every match is security-relevant. Simulations
assume uniform random dialing, undirected edges, exponential validation
arrivals, and simplified relay gating. No compiled node was run, no live
network was observed, and no claim is made about deployed topology,
validator-set composition, or real propagation latency. See
`docs/claim-index.md` for the claim-by-claim boundary.
