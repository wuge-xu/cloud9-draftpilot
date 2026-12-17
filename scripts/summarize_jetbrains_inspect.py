#!/usr/bin/env python3
"""Parse real IntelliJ IDEA inspect.bat XML outputs into evidence/jetbrains_inspection_summary.json."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "evidence" / "jetbrains_inspection_raw"
OUT_PATH = ROOT / "evidence" / "jetbrains_inspection_summary.json"


def main() -> int:
    xml_files = sorted(
        p for p in RAW_DIR.glob("*.xml") if p.name != ".descriptions.xml"
    )
    inspections: dict[str, dict[str, object]] = {}
    total_problems = 0
    error_count = 0
    warning_count = 0

    for xf in xml_files:
        tree = ET.parse(xf)
        root = tree.getroot()
        problems = root.findall("problem")
        severities: dict[str, int] = {}
        samples: list[dict[str, object]] = []
        for prob in problems:
            cls = prob.find("problem_class")
            sev = cls.attrib.get("severity", "INFO") if cls is not None else "INFO"
            severities[sev] = severities.get(sev, 0) + 1
            if sev == "ERROR":
                error_count += 1
            elif sev == "WARNING":
                warning_count += 1
            if len(samples) < 5:
                samples.append(
                    {
                        "file": (prob.findtext("file") or "").replace("$PROJECT_DIR$/", ""),
                        "line": int(prob.findtext("line") or 0),
                        "severity": sev,
                        "description": prob.findtext("description") or "",
                    }
                )
        total_problems += len(problems)
        inspections[xf.stem] = {
            "count": len(problems),
            "severities": severities,
            "samples": samples,
        }

    summary = {
        "tool": "JetBrains IntelliJ IDEA Ultimate 2025.3",
        "build_number": "IU-253.28294.334",
        "install_path": r"C:\Program Files\JetBrains\IntelliJ IDEA 2025.3",
        "inspected_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project_config_dir": ".idea/",
        "profile": ".idea/inspectionProfiles/Project_Default.xml",
        "scope_inspected": "docs/",
        "raw_output_dir": "evidence/jetbrains_inspection_raw/",
        "xml_report_files": [p.name for p in xml_files],
        "total_xml_findings": total_problems,
        "error_severity_count": error_count,
        "warning_severity_count": warning_count,
        "HtmlUnknownTarget_count": inspections.get("HtmlUnknownTarget", {}).get("count", 0),
        "HtmlFormInputWithoutLabel_count": inspections.get("HtmlFormInputWithoutLabel", {}).get("count", 0),
        "JsonStandardCompliance_count": inspections.get("JsonStandardCompliance", {}).get("count", 0),
        "inspections": inspections,
    }
    OUT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(
        f"[ok] Parsed {len(xml_files)} IntelliJ XML reports: "
        f"errors={error_count}, warnings={warning_count}, total={total_problems}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
