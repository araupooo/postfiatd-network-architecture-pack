# postfiatd network architecture assessment

Peer overlay, validator-list quorum, ledger-close timing, and message
propagation assessment of postfiatd at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`.

## Contents
- `docs/assessment.md` — scope, method, surface-by-surface analysis
- `docs/findings.md` — severity-rated findings and remediation
- `docs/claim-index.md` — claim-by-claim evidence mapping
  (SOURCE / SIMULATED / UNSUPPORTED)
- `tools/inventory.py` — stdlib inventory scanner (file:line surfaces)
- `tools/simulate.py` — stdlib deterministic topology/propagation/
  quorum simulations (fixed seeds)
- `evidence/inventory.json` — unedited inventory output
- `evidence/simulation-output.txt` — unedited simulation output
  (full SHA-256 of each scenario configuration)
- `evidence/fresh-clone-transcript.txt` — fresh-clone verification transcript
- `SHA256SUMS` — SHA-256 of every file in this pack except `SHA256SUMS` itself

## Primary digest
The primary digest of this pack is defined as **SHA-256 of the file
`SHA256SUMS`** (i.e. `sha256sum SHA256SUMS`). It is recorded outside the
pack, because a file cannot contain its own digest. Verify with:

```sh
sha256sum -c SHA256SUMS   # every listed file
sha256sum SHA256SUMS      # primary digest
```

## Reproduce
```sh
python3 tools/simulate.py
python3 tools/inventory.py --root <postfiatd-checkout-at-pinned-commit> --out /tmp/inventory.json
```
Python 3 standard library only; no network, no third-party packages.
