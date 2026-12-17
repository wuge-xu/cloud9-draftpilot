# DraftPilot — LoL Fearless Draft Coach (`Cloud9 × JetBrains Hackathon · Category 2`)

> **Zero-Cost (`$0.00`) Interactive BO3 / BO5 Fearless Draft Board, Champion Pool Heatmap, Next-Game Depletion Planner & Game 5 Crisis Simulator**  
> **Live Web App (GitHub Pages)**: `https://wuge-xu.github.io/cloud9-draftpilot/`  
> **Official Sources & IntelliJ Proof Ledger**: `https://wuge-xu.github.io/cloud9-draftpilot/proof.html`

---

## What DraftPilot Solves

In **Fearless Draft** (used across modern BO3/BO5 pro League of Legends), champions picked in Game 1..k-1 are permanently locked for the rest of the series—while bans only apply to the current game. Coaches juggling spreadsheets mid-series struggle to track:
1. Which picks are permanently Fearless-locked vs. which prior-game bans are **still legal**.
2. Which role pools (`TOP`, `JUNGLE`, `MID`, `ADC`, `SUPPORT`) are approaching **critical depletion** in Game 4 or Game 5.
3. How changing a single pick in Game 3 ripples through Game 5's available champion pool and recommendations.

**DraftPilot** replaces spreadsheet guesswork with a zero-CDN, deterministic `$0.00` workbench backed by live **Riot Data Dragon** (`16.24.1`, `173` champions) + an explicitly labeled synthetic offline fallback (`SYNTHETIC_OFFLINE_FALLBACK`).

---

## Core Features

- **BO3 / BO5 Fearless Draft Board**: Full 20-step pro tournament draft sequence (`BB1..RB3`, `BP1..RP3`, `RB4..BB5`, `RP4..RP5`), Undo/Redo history, `localStorage` persistence, and lossless JSON archive Export/Import.
- **Fearless Rule Engine**: Enforces cross-game pick locking while guaranteeing prior-game bans remain legal in subsequent games.
- **Champion Pool Heatmap & Next-Game Planner**: Real-time per-role remaining S/A-tier counts, depletion percentages, risk tiers (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), and `$0.00` explainable rule-based pick/ban recommendations (zero paid LLM / zero GRID API dependency).
- **Game 5 Crisis Simulator**: One-click BO5 2–2 tiebreaker (`40` Fearless-locked champions) with interactive **Game 3 Ripple Swap** (e.g., swap Game 3 Blue ADC `Ashe → Sivir`) + live browser **WebCrypto (`crypto.subtle.digest`)** SHA-256 coach report verification (`WEBCRYPTO SHA-256 VERIFIED`).

---

## Real JetBrains Tooling Evidence

Built and inspected locally with **JetBrains IntelliJ IDEA Ultimate 2025.3 (`IU-253.28294.334`)**:
- Real `.idea/` project configuration (`cloud9_draftpilot.iml`, `modules.xml`, `misc.xml`, `vcs.xml`, `inspectionProfiles/Project_Default.xml`).
- Headless inspection executed via `C:\Program Files\JetBrains\IntelliJ IDEA 2025.3\bin\inspect.bat` with raw XML/logs and parsed summary saved in `evidence/jetbrains_inspection_summary.json` and documented in `docs/jetbrains-workflow.md`.

---

## Quickstart & Verification

```bash
# 1. Run Python unit tests (14/14)
python -m pytest tests -q

# 2. Run Node.js & WebCrypto SHA-256 parity tests (6/6)
node --test tests/test_js_engine.mjs

# 3. Rebuild zero-CDN JS bundle & canonical manifest
python scripts/build_bundle.py

# 4. Run CLI Game 5 Crisis report
PYTHONPATH=src python -m draftpilot --crisis
```

Open `docs/index.html` over any static HTTP server (e.g., `python -m http.server -d docs 8080`) or visit `https://wuge-xu.github.io/cloud9-draftpilot/`.

## License

MIT — see [`LICENSE`](LICENSE).
