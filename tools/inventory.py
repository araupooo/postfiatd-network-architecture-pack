#!/usr/bin/env python3
"""Inventory network-architecture surfaces in a postfiatd checkout.

Standard library only. Deterministic: files and entries are sorted.
Usage: inventory.py --root <checkout> --out <inventory.json>
"""
import argparse
import json
import pathlib
import re
import sys

PINNED = "0085a1ff885d6a446369cf73a4430f75af22be55"

# category -> (relative dirs, regex)
CATEGORIES = {
    "peer_overlay": (
        ["src/xrpld/overlay"],
        r"\b(OverlayImpl::|PeerImp::|for_each|broadcast|relay|sendq|checkIdlePeers|convergedLedgerLimit|divergedLedgerLimit)\b",
    ),
    "peerfinder_topology": (
        ["src/xrpld/peerfinder"],
        r"\b(defaultMaxPeers|minOutCount|outPercent|maxConnectAttempts|secondsPerConnect|maxHops|numberOfEndpoints|bootcacheSize|liveCacheSecondsToLive|connectionBackoff)\b",
    ),
    "validator_list_quorum": (
        ["src/xrpld/app/misc"],
        r"\b(calculateQuorum|quorum_|minimumQuorum_|trustedSigningKeys_|listThreshold_|updateTrusted|publisherLists_)\b",
    ),
    "ledger_close_timing": (
        ["src/xrpld/consensus", "src/xrpld/app/consensus"],
        r"\b(ledgerMIN_CONSENSUS|ledgerMAX_CONSENSUS|ledgerIDLE_INTERVAL|ledgerMIN_CLOSE|ledgerABANDON_CONSENSUS|avalancheCutoffs|getNeededWeight|minCONSENSUS_PCT|avCT_CONSENSUS_PCT)\b",
    ),
    "propagation_relay": (
        ["src/xrpld/overlay", "src/xrpld/core"],
        r"\b(Squelch|shouldRelay|TX_REDUCE_RELAY_ENABLE|TX_REDUCE_RELAY_MIN_PEERS|TX_RELAY_PERCENTAGE|MAX_SELECTED_PEERS|MIN_UNSQUELCH_EXPIRE|MAX_UNSQUELCH_EXPIRE_PEERS|addTxQueue|HashRouter)\b",
    ),
    "validation_freshness": (
        ["src/xrpld/consensus", "src/xrpld/app/consensus"],
        r"\b(validationVALID_WALL|validationVALID_LOCAL|validationVALID_EARLY|proposeFRESHNESS|proposeINTERVAL|checkValidation|addValidation)\b",
    ),
}

SUFFIXES = {".h", ".cpp", ".hpp", ".cc"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    if not root.is_dir():
        print(f"root not a directory: {root}", file=sys.stderr)
        return 2

    entries = []
    scanned = set()
    for category in sorted(CATEGORIES):
        dirs, pattern = CATEGORIES[category]
        rx = re.compile(pattern)
        for rel in dirs:
            base = root / rel
            if not base.is_dir():
                continue
            for path in sorted(base.rglob("*")):
                if path.suffix not in SUFFIXES or not path.is_file():
                    continue
                relpath = path.relative_to(root).as_posix()
                scanned.add(relpath)
                try:
                    lines = path.read_text(errors="replace").splitlines()
                except OSError:
                    continue
                for lineno, line in enumerate(lines, 1):
                    if rx.search(line):
                        entries.append({
                            "category": category,
                            "file": relpath,
                            "line": lineno,
                            "text": line.strip()[:160],
                        })
    entries.sort(key=lambda e: (e["category"], e["file"], e["line"], e["text"]))
    # De-duplicate identical category/file/line rows.
    deduped, seen = [], set()
    for e in entries:
        key = (e["category"], e["file"], e["line"])
        if key not in seen:
            seen.add(key)
            deduped.append(e)

    by_category = {}
    for e in deduped:
        by_category[e["category"]] = by_category.get(e["category"], 0) + 1

    doc = {
        "pinned_commit": PINNED,
        "files_scanned": len(scanned),
        "entry_count": len(deduped),
        "by_category": dict(sorted(by_category.items())),
        "entries": deduped,
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    print(f"files_scanned={len(scanned)} entries={len(deduped)}")
    for k in sorted(by_category):
        print(f"{k}={by_category[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
