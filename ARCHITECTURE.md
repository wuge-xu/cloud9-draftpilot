# DraftPilot Architecture

## Dual-Runtime Deterministic Core (Python + Pure JS)

DraftPilot implements the exact same Fearless Draft rule engine, role heatmap, next-game depletion planner, `$0.00` explainable recommender, and canonical SHA-256 report serializer across:
- **Python package** (`src/draftpilot/`): `ddragon.py`, `fallback_data.py`, `fearless_engine.py`, `planner.py`, `report.py`, `__main__.py`.
- **Browser / Node.js engine** (`docs/draft_engine.js` + `docs/champions_data.js`): zero-CDN UMD module verified byte-for-byte against Python's `draft_manifest.json` using `crypto.subtle.digest("SHA-256", ...)`.

## Data Integrity & Zero-Cost Honesty

- **Live Public Source (`$0.00`)**: Riot Data Dragon `versions.json` (`16.24.1`) & `champion.json` (`173` champions), SHA-256 anchored in `evidence/official_sources.json`.
- **Offline Fallback**: `SYNTHETIC_OFFLINE_FALLBACK` (`55` balanced tournament picks, `11` per role) is explicitly labeled `is_synthetic: true`.
- **Heuristic Tiers**: Tournament priority tiers (`S`/`A`/`B`/`C`) are transparent deterministic rule-engine weights—never misrepresented as live GRID/Riot match winrates.

## Invariants Verified by Automated Tests

1. **Pick Lock vs. Ban Freedom**: Picks in Game `1..k-1` are permanently locked for Game `k..N`; Bans in Game `1..k-1` never lock in Game `k..N`.
2. **Retroactive Edit Safety**: Editing a Game 3 slot rejects any champion already locked in Games 1–2 or already present in Games 3–5, and immediately recomputes Game 5 heatmaps and recommendations.
3. **Canonical SHA-256 Parity**: `sha256_canonical(report)` in Python matches `webCryptoSha256Hex(report)` in Node.js and Chrome byte-for-byte.
