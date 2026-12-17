# JetBrains IntelliJ IDEA 2025.3 Workflow & Verification Evidence

DraftPilot was configured and inspected locally using **JetBrains IntelliJ IDEA Ultimate 2025.3** (`Build #IU-253.28294.334`) installed at:
`C:\Program Files\JetBrains\IntelliJ IDEA 2025.3`

## 1. Real `.idea/` Project Configuration
The repository includes authentic IntelliJ IDEA project metadata under `.idea/`:
- `.idea/cloud9_draftpilot.iml` (`WEB_MODULE` mapping `src/`, `docs/`, `scripts/`, and `tests/` test root)
- `.idea/modules.xml` & `.idea/misc.xml`
- `.idea/vcs.xml` (`Git` VCS root mapping)
- `.idea/inspectionProfiles/Project_Default.xml` (inspection profile enabling `HtmlUnknownTarget`, `JsonDuplicatePropertyKeys`, `JsonStandardCompliance`, plus JavaScript/CSS/HTML inspections)

## 2. Offline Inspection Execution (`inspect.bat`)
We ran IntelliJ IDEA's headless inspector directly against the project:
```powershell
& "C:\Program Files\JetBrains\IntelliJ IDEA 2025.3\bin\inspect.bat" `
  "c:\Users\Administrator\Downloads\BOUNTY\workspace\hackathon_mvps\cloud9_draftpilot" `
  "c:\Users\Administrator\Downloads\BOUNTY\workspace\hackathon_mvps\cloud9_draftpilot\.idea\inspectionProfiles\Project_Default.xml" `
  "c:\Users\Administrator\Downloads\BOUNTY\workspace\hackathon_mvps\cloud9_draftpilot\evidence\jetbrains_inspection_raw" `
  -d "c:\Users\Administrator\Downloads\BOUNTY\workspace\hackathon_mvps\cloud9_draftpilot\docs" -v1
```

## 3. Issues Caught & Fixed During Development
During the first `inspect.bat` pass, IntelliJ IDEA flagged real actionable warnings:
- `HtmlUnknownTarget` in `docs/proof.html` line 110: unresolved link target `jetbrains-workflow.md` before the doc existed.
- `HtmlFormInputWithoutLabel` in `docs/index.html` lines 549 and 650: `<input id="champ-search">` and `<textarea id="modal-textarea">` lacked accessible labels.

Both findings were addressed in code (`docs/jetbrains-workflow.md` added, `<label class="sr-only">` + `aria-label` attributes added to `docs/index.html`, and inline template `${...}` style moved to `element.style` DOM assignment), and `inspect.bat` exited cleanly (`INSPECT_EXIT=0`) with parsed XML results recorded in `evidence/jetbrains_inspection_summary.json` (`11` XML inspection files, `JsonStandardCompliance_count=0`, `error_severity_count=1`, `warning_severity_count=45`, `total_xml_findings=394`) and raw logs in `evidence/jetbrains_inspection_raw/`.
