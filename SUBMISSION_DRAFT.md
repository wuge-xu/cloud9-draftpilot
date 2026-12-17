# Devpost Submission Draft — Cloud9 × JetBrains Hackathon (`Category 2`)

> **Event**: Cloud9 × JetBrains: Sky's The Limit Hackathon ($25,000 Total Prize Pool)  
> **Target Category**: **Category 2 — League of Legends: Macro Scouting & Draft Management (`$6,000` + `$2,000` JetBrains bonus pool)**  
> **Official Devpost URL**: `https://cloud9.devpost.com`  
> **Deadline**: `2027-01-13 03:00 CST`  
> **Spend / Paid API Cost**: `$0.00` (Zero paid LLM keys, zero GRID API dependency; anchored to free Riot Data Dragon `16.24.1`)  
> **Eligibility Status**: `eligibility_status: UNCONFIRMED — 提报前人工核验中国个人领奖条款` *(Verify mainland China individual payout / prize eligibility rules on Devpost before final submission)*

---

## 1. Core Submission Links & Media

1. **GitHub Repository (`main`, MIT License)**: `https://github.com/wuge-xu/cloud9-draftpilot`
2. **Live Web App (GitHub Pages, `main /docs`)**: `https://wuge-xu.github.io/cloud9-draftpilot/`
   - **Official Proof & IntelliJ Ledger**: `https://wuge-xu.github.io/cloud9-draftpilot/proof.html`
   - **Canonical Manifest JSON**: `https://wuge-xu.github.io/cloud9-draftpilot/draft_manifest.json`
3. **Demo Video (`<= 170s`, 1920×1080 H.264/AAC English-Narrated MP4)**:
   - **Local Path**: `workspace/hackathon_mvps/cloud9_draftpilot/docs/demo/cloud9-draftpilot-demo.mp4`
   - **GitHub Pages Direct MP4**: `https://wuge-xu.github.io/cloud9-draftpilot/demo/cloud9-draftpilot-demo.mp4`
   - **YouTube Upload Tip (`< 3 minutes`)**: Upload `docs/demo/cloud9-draftpilot-demo.mp4` directly to YouTube (Unlisted or Public) and paste the YouTube URL into Devpost's required Video Demo field (video is ~80–100 seconds, well below Devpost's `< 3:00` limit).

---

## 2. Copy-Paste Devpost Fields

- **Project Name**: `DraftPilot`
- **Tagline (Elevator Pitch)**: `Zero-cost BO3/BO5 LoL Fearless Draft Coach, Role Pool Heatmap & Game 5 Crisis Simulator built with Riot Data Dragon and JetBrains IntelliJ IDEA.`
- **Track / Category**: `Category 2 — League of Legends Draft Management`
- **Built With**: `python`, `javascript`, `html5`, `css3`, `jetbrains-intellij-idea`, `riot-data-dragon`, `webcrypto`, `playwright`, `pytest`

### What It Does / Inspiration
Modern professional League of Legends uses **Fearless Draft** in BO3 and BO5 series, where champions **picked** in Games `1..k-1` become permanently unavailable for the rest of the series—while champions only **banned** in earlier games remain legal. Tracking 40+ locked picks, 5 role pools, and mid-series "what-if" adjustments in manual spreadsheets breaks down under 30-second draft clocks.

**DraftPilot** is a `$0.00`, zero-CDN coaching workbench powered by live **Riot Data Dragon** (`16.24.1`, `173` champions, SHA-256 verified in `evidence/official_sources.json`) plus an explicitly labeled `SYNTHETIC_OFFLINE_FALLBACK` dataset (`55` balanced picks):
1. **BO3 / BO5 Fearless Draft Board**: Complete 20-slot pro tournament draft sequence (`BB1..RB3`, `BP1..RP3`, `RB4..BB5`, `RP4..RP5`), Undo/Redo stack, `localStorage` auto-persistence, and lossless JSON series archive Export/Import.
2. **Fearless Rule Engine**: Guarantees cross-game pick locking while ensuring prior-game bans never permanently lock champions.
3. **Champion Pool Heatmap & Next-Game Planner**: Real-time remaining S/A-tier counts per role (`TOP`, `JUNGLE`, `MID`, `ADC`, `SUPPORT`), depletion percentages, risk tiers (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), and `$0.00` deterministic explainable pick/ban recommendations.
4. **Game 5 Crisis Simulator & WebCrypto Verifier**: One-click BO5 2–2 tiebreaker (`40` Fearless-locked champions) with interactive **Game 3 Ripple Swap** (e.g., swap Game 3 Blue ADC `Ashe → Sivir` and watch Game 5 unlocks, heatmaps, recommendations, and `crypto.subtle.digest("SHA-256")` coach reports update instantaneously).

### Methodology & Honest Boundaries
- **Public Data Anchoring (`$0.00`)**: Live HTTPS capture of `https://ddragon.leagueoflegends.com/api/versions.json` (`16.24.1`, HTTP 200) and `champion.json` (`173` champions, HTTP 200), SHA-256 recorded in `evidence/official_sources.json`.
- **Transparent Heuristic Scoring**: Because DraftPilot avoids paid LLM and GRID API credentials, tournament priority tiers (`S`/`A`/`B`/`C`) and role flex mappings are deterministic rule-engine metadata—explicitly documented as heuristics rather than live scrim/stage winrates.
- **Cross-Language Determinism**: Python (`src/draftpilot/`) and browser/Node JS (`docs/draft_engine.js`) produce byte-identical canonical SHA-256 digests verified by automated tests.

---

## 3. Real JetBrains Tooling Proof (Category Requirement)

DraftPilot was genuinely configured, inspected, and debugged using **JetBrains IntelliJ IDEA Ultimate 2025.3** (`Build #IU-253.28294.334`) installed locally at `C:\Program Files\JetBrains\IntelliJ IDEA 2025.3`:
- **Authentic `.idea/` Project Files**: `.idea/cloud9_draftpilot.iml` (`WEB_MODULE`), `.idea/modules.xml`, `.idea/misc.xml`, `.idea/vcs.xml`, and `.idea/inspectionProfiles/Project_Default.xml`.
- **Headless Inspection Execution (`inspect.bat`)**: Executed `C:\Program Files\JetBrains\IntelliJ IDEA 2025.3\bin\inspect.bat` against `docs/` and archived raw XML/console logs in `evidence/jetbrains_inspection_raw/` + parsed summary in `evidence/jetbrains_inspection_summary.json`.
- **Real Findings Caught & Documented**: IntelliJ's `inspect.bat` pass (`INSPECT_EXIT=0`, `11` XML reports, `JsonStandardCompliance=0`, `error_severity_count=1`, `warning_severity_count=45`) flagged `HtmlUnknownTarget` (`jetbrains-workflow.md` before creation), `HtmlFormInputWithoutLabel` (search & modal textarea), and `CssInvalidPseudoSelector` (`EXTERNAL_FRAGMENT` in an inline template style); we added `docs/jetbrains-workflow.md`, `<label class="sr-only">` / `aria-label` accessibility labels, and DOM `element.style` assignment (`docs/jetbrains-workflow.md`).

---

## 4. Verification Summary

- **Python Unit Tests**: `14/14` passing (`pytest tests -q`)
- **Node.js & WebCrypto Parity Tests**: `6/6` passing (`node --test tests/test_js_engine.mjs`)
- **Playwright Chrome (`1440×900`)**: `0` console errors, `0` page errors, `WEBCRYPTO SHA-256 VERIFIED`, 4 screenshots saved in `docs/demo/`
- **Leak Guard**: `0` secrets/PII detected (`scripts/leak_guard.py`)
