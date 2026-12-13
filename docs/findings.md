# Findings

Severity scale: Critical / High / Medium / Low / Informational.
No Critical or High findings. F-01 is Medium conditional on network
phase; the rest are Low or Informational. All citations verified with
`grep -n` at pinned commit `0085a1ff885d6a446369cf73a4430f75af22be55`.

## F-01 (Medium, conditional): 67% validation quorum documented as devnet/testnet-only

`ValidatorList::calculateQuorum`
(`src/xrpld/app/misc/detail/ValidatorList.cpp:1845`) returns
`max(ceil(effectiveUnlSize * 0.67), ceil(unlSize * 0.60))`
(lines 1933-1934). The in-source comment states the original XRPL value
is 80%, the 67% value is for devnet/testnet, and it should be reverted
to 80% for mainnet. At 67%, fork safety requires the two UNLs' unique
validators to sum to < 0.33*n of the smaller UNL (source derivation,
lines ~1898-1932); simulation: UNL 35 gives quorum 24 vs 28 at 80%.
Risk is conditional: correct for a test network, unsafe to carry into a
value-bearing network unchanged, and nothing in the code enforces the
revert. Remediation: gate the percentage on network identity/config
with a failing check for production networks, or revert to 0.80 and
accept slower liveness on small test UNLs.

## F-02 (Low): command-line quorum override honoured verbatim

`calculateQuorum` returns `minimumQuorum_` unchanged when set
(`ValidatorList.cpp:1851-1857`), logging only a warning. A small
override (e.g. 1) makes any single trusted validation finalise a
ledger locally. This is an operator footgun rather than a remote flaw,
but the warning is easy to miss in logs. Remediation: require an
explicit unsafe-flag acknowledgement and surface the override in the
`server_info`/validator RPC output.

## F-03 (Low): tx reduce-relay defaults make the feature inert at default peer counts

`TX_REDUCE_RELAY_ENABLE = false`, `TX_REDUCE_RELAY_MIN_PEERS = 20`,
`TX_RELAY_PERCENTAGE = 25` (`src/xrpld/core/Config.h:275,285,288`),
while `defaultMaxPeers = 21`
(`src/xrpld/peerfinder/detail/Tuning.h:63`). Even when enabled, the
reduction branch in `OverlayImpl::relay`
(`src/xrpld/overlay/detail/OverlayImpl.cpp:1311,1324`) engages only
when peer count exceeds the 20-peer minimum plus disabled-feature
peers. Simulation at median degree 20: sends 3271 vs 3380 flooding
(duplicate ratio 0.799 vs 0.800) — negligible saving. Operators
enabling the feature at default peer counts get almost no bandwidth
reduction. Remediation: lower the default minimum or document the
peer-count precondition next to the config option.

## F-04 (Low): flood duplicate ratio 0.800 at default topology

Proposal/validation broadcast sends to every peer
(`OverlayImpl.cpp:1203,1229`); relay skips only hash-router-marked
peers (`shouldRelay`, lines 1215,1241). Simulation: 3380 sends to
deliver one message to 200 nodes, 2704 duplicates. Squelch bounds this
for validator messages (`MAX_SELECTED_PEERS = 5`,
`src/xrpld/overlay/ReduceRelayCommon.h:51`) but only after
`WAIT_ON_BOOTUP` 10 min (line 54) and within squelch windows of
300-3600 s (lines 38-41); the simplified bound simulation reached only
192/200 nodes, showing the coverage cost if selection is poor.
Remediation: none required; monitor duplicate ratio via existing
traffic counters before tightening defaults.

## F-05 (Informational): small default peer set concentrates topology risk

`defaultMaxPeers = 21`, `minOutCount = 10`, `outPercent = 15`
(`src/xrpld/peerfinder/detail/Tuning.h:52,59,63`). Simulation shows the
random graph is robust (full reachability after removing 5 hubs; mean
path 2.010 hops), but eclipse resistance rests entirely on the 10
outbound slots and on bootcache/livecache address diversity
(`maxHops = 6`, line 110). Address-cache poisoning, not graph
structure, is the binding constraint. No code change recommended from
this evidence alone.

## F-06 (Informational): consensus timing margins are wide relative to modelled quorum arrival

`ledgerMIN_CONSENSUS` 1950 ms, `ledgerMAX_CONSENSUS` 15 s,
`ledgerIDLE_INTERVAL` 15 s, `proposeFRESHNESS` 20 s vs
`proposeINTERVAL` 12 s (`src/xrpld/consensus/ConsensusParms.h:69,72,82,86,95`);
avalanche cutoffs 50/65/70/95% votes (lines 149-156). Under exponential
validation arrivals (mean 2500 ms), time-to-quorum p99 was 5113 ms
(UNL 20) and 4434 ms (UNL 35), far inside the 15 s bound. The stuck
avalanche state demanding 95% votes trades liveness for safety on
partitioned UNLs; that is a deliberate posture, recorded here for
operators tuning `ledgerMAX_CONSENSUS` downward.
