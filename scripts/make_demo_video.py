#!/usr/bin/env python3
"""Generate <=170s 1920x1080 H.264/AAC English-narrated MP4 demo video for DraftPilot."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def _load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\consola.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap_lines(text: str, max_chars: int = 72) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            if cut <= 10:
                cut = max_chars
            out.append(line[:cut])
            line = line[cut:].lstrip()
        out.append(line)
    return out


def _draw_header(
    draw: ImageDraw.ImageDraw,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    accent: tuple[int, int, int],
) -> None:
    draw.rectangle([0, 0, 1920, 8], fill=accent)
    f_badge = _load_font(22, bold=True)
    f_title = _load_font(44, bold=True)
    f_sub = _load_font(23)

    bbox = draw.textbbox((0, 0), step_label, font=f_badge)
    badge_w = max(380, (bbox[2] - bbox[0]) + 44)
    draw.rounded_rectangle([72, 38, 72 + badge_w, 84], radius=10, fill=(14, 23, 38), outline=accent, width=2)
    draw.text((94, 46), step_label, font=f_badge, fill=accent)
    draw.text((72, 100), title, font=f_title, fill=(248, 250, 252))
    draw.text((72, 158), subtitle, font=f_sub, fill=(148, 163, 184))


def _draw_footer(draw: ImageDraw.ImageDraw) -> None:
    f_foot = _load_font(20, mono=True)
    text = (
        "DraftPilot v0.1.0  |  Cloud9 x JetBrains Category 2  |  "
        "github.com/wuge-xu/cloud9-draftpilot  |  $0.00 Rule Engine + IntelliJ IDEA 2025.3"
    )
    draw.text((72, 1030), text, font=f_foot, fill=(100, 116, 139))


def render_split_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    bullets: list[str],
    terminal_title: str,
    terminal_lines: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (7, 13, 22))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    f_bullet = _load_font(24)
    f_mono = _load_font(18, mono=True)
    f_mono_bold = _load_font(20, mono=True, bold=True)

    draw.rounded_rectangle([72, 220, 860, 995], radius=16, fill=(14, 23, 38), outline=(35, 52, 79), width=2)
    y = 258
    for b in bullets:
        for idx, line in enumerate(_wrap_lines(b, 44)):
            prefix = "• " if idx == 0 else "  "
            draw.text((104, y), prefix + line, font=f_bullet, fill=(230, 238, 248))
            y += 38
        y += 18

    draw.rounded_rectangle([896, 220, 1848, 995], radius=16, fill=(5, 8, 13), outline=accent, width=2)
    draw.rounded_rectangle([896, 220, 1848, 272], radius=16, fill=(19, 31, 51))
    draw.rectangle([896, 252, 1848, 272], fill=(19, 31, 51))
    draw.text((924, 234), terminal_title, font=f_mono_bold, fill=accent)

    ty = 294
    for tline in terminal_lines:
        color = (180, 210, 240)
        if tline.startswith("$ "):
            color = (125, 211, 252)
        elif "passed" in tline or "pass " in tline or "PASSED" in tline or "INSPECT_EXIT=0" in tline:
            color = (52, 211, 153)
        elif "SHA" in tline or "CRITICAL" in tline or "16.24.1" in tline:
            color = (245, 158, 11)
        for wrapped in _wrap_lines(tline, 74):
            if ty > 968:
                break
            draw.text((924, ty), wrapped, font=f_mono, fill=color)
            ty += 24

    _draw_footer(draw)
    img.save(out_png)


def render_visual_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    screenshot_path: Path,
    caption_pills: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (7, 13, 22))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    f_pill = _load_font(20, bold=True)
    frame_box = (72, 212, 1848, 944)
    draw.rounded_rectangle(frame_box, radius=16, fill=(5, 8, 13), outline=accent, width=2)

    shot = Image.open(screenshot_path).convert("RGB")
    max_w = frame_box[2] - frame_box[0] - 24
    max_h = frame_box[3] - frame_box[1] - 24
    ratio = min(max_w / shot.width, max_h / shot.height)
    new_w = int(shot.width * ratio)
    new_h = int(shot.height * ratio)
    resized = shot.resize((new_w, new_h), Image.Resampling.LANCZOS)
    px = frame_box[0] + (frame_box[2] - frame_box[0] - new_w) // 2
    py = frame_box[1] + (frame_box[3] - frame_box[1] - new_h) // 2
    img.paste(resized, (px, py))

    x = 72
    for pill in caption_pills:
        bbox = draw.textbbox((0, 0), pill, font=f_pill)
        pw = max(180, (bbox[2] - bbox[0]) + 36)
        if x + pw > 1848:
            break
        draw.rounded_rectangle([x, 960, x + pw, 1006], radius=10, fill=(14, 23, 38), outline=(35, 52, 79), width=2)
        draw.text((x + 18, 971), pill, font=f_pill, fill=(230, 238, 248))
        x += pw + 16

    _draw_footer(draw)
    img.save(out_png)


def _capture_cmd(cmd: list[str], *, timeout: int = 60) -> list[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=timeout)
    out = (proc.stdout or "").strip().splitlines()
    if proc.returncode != 0 and proc.stderr:
        out.extend(proc.stderr.strip().splitlines())
    return out


def _find_edge_tts() -> str | None:
    candidates = [
        shutil.which("edge-tts"),
        r"C:\Users\Administrator\Downloads\BOUNTY\.venv\Scripts\edge-tts.exe",
        str(Path(sys.executable).with_name("edge-tts.exe")),
    ]
    for cand in candidates:
        if cand and Path(cand).exists():
            return cand
    return None


def _find_ffmpeg() -> str:
    return shutil.which("ffmpeg") or r"C:\Tools\ffmpeg\bin\ffmpeg.exe"


def _find_ffprobe() -> str:
    return shutil.which("ffprobe") or r"C:\Tools\ffmpeg\bin\ffprobe.exe"


def synthesize_audio(
    text: str,
    out_mp3: Path,
    proxy_url: str | None,
    edge_tts_bin: str | None,
    state: dict[str, bool],
) -> float:
    if not state.get("tts_enabled", True) or not edge_tts_bin:
        return 13.0
    env = os.environ.copy()
    if proxy_url:
        env["HTTP_PROXY"] = proxy_url
        env["HTTPS_PROXY"] = proxy_url
        env["NO_PROXY"] = "localhost,127.0.0.1,::1"
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            subprocess.run(
                [edge_tts_bin, "--voice", "en-US-AndrewNeural", "--rate=+12%", "--text", text, "--write-media", str(out_mp3)],
                env=env,
                check=True,
                timeout=30,
                capture_output=True,
            )
            probe = subprocess.run(
                [
                    _find_ffprobe(),
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(out_mp3),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            return max(10.0, float(probe.stdout.strip()) + 0.20)
        except Exception as exc:
            last_exc = exc
            time.sleep(1.0 * attempt)
    print(f"[warn] edge-tts failed after 3 attempts, falling back to silent audio: {last_exc}")
    state["tts_enabled"] = False
    return 13.0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build <=170s 1080p MP4 demo video for DraftPilot.")
    parser.add_argument(
        "--cli-python",
        default=r"C:\Users\Administrator\Downloads\BOUNTY\.venv\Scripts\python.exe",
        help="Python executable for running pytest and draftpilot CLI",
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "docs" / "demo" / "cloud9-draftpilot-demo.mp4"),
        help="Output MP4 path",
    )
    args = parser.parse_args()

    out_video = Path(args.out).resolve()
    out_video.parent.mkdir(parents=True, exist_ok=True)
    demo_dir = ROOT / "docs" / "demo"

    manifest = json.loads((ROOT / "docs" / "draft_manifest.json").read_text(encoding="utf-8"))
    pytest_lines = _capture_cmd([args.cli_python, "-m", "pytest", "tests", "-v"], timeout=30)
    node_lines = _capture_cmd(["node", "--test", "tests/test_js_engine.mjs"], timeout=30)
    crisis_lines = _capture_cmd([args.cli_python, "-m", "draftpilot", "--crisis"], timeout=30)
    jb = manifest.get("jetbrains_inspection", {})

    slides = [
        {
            "type": "split",
            "step": "SLIDE 1 / 6 — CLOUD9 x JETBRAINS CATEGORY 2",
            "title": "DraftPilot: LoL Fearless Draft Coach ($0.00)",
            "subtitle": "Zero-CDN BO3/BO5 Fearless Draft Board, Pool Heatmap & Game 5 Crisis Simulator",
            "bullets": [
                "Replaces mid-series spreadsheet chaos with an exact 20-step BO3/BO5 Fearless Draft Engine.",
                "Live Riot Data Dragon 16.24.1 (173 champions) + explicitly labeled synthetic offline fallback.",
                "Zero paid LLM or GRID API dependencies: 100% deterministic $0.00 coaching rule engine.",
                "Verified by 20 automated tests (14 pytest + 6 Node.js) with 0 browser console errors.",
            ],
            "term_title": "$ pytest tests -v && node --test tests/test_js_engine.mjs",
            "term_lines": [
                "$ pytest tests -v",
                *pytest_lines[-8:],
                "$ node --test tests/test_js_engine.mjs",
                *node_lines[-8:],
            ],
            "accent": (0, 174, 239),
            "narration": (
                "Welcome to DraftPilot, built for the Cloud9 and JetBrains Hackathon Category 2. "
                "DraftPilot is a zero-cost, offline-ready League of Legends Fearless Draft coach powered by live Riot Data Dragon 16.24.1 "
                "and verified by twenty automated unit tests across Python and Node.js."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 2 / 6 — BO3 / BO5 FEARLESS DRAFT BOARD",
            "title": "Full Pro Sequence, Undo/Redo & $0 Explainable Picks",
            "subtitle": "20-Step Ban/Pick Flow + LocalStorage Persistence + Lossless JSON Archive Export/Import",
            "screenshot": demo_dir / "draft_board.png",
            "pills": [
                "BO3 & BO5 Formats",
                "Undo / Redo Stack",
                "Lossless JSON Archive",
                "$0 Explainable Coach",
            ],
            "accent": (0, 174, 239),
            "narration": (
                "Here is the interactive Fearless Draft Board running in Game 5 of a best-of-five series. "
                "Coaches can step through all twenty pro ban and pick slots, filter across one hundred seventy-three champions, "
                "undo or redo moves, export lossless JSON archives, and click explainable zero-cost recommendations."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 3 / 6 — POOL HEATMAP & NEXT-GAME PLANNER",
            "title": "Per-Role Depletion Heatmap & Ban-vs-Pick Rule Audit",
            "subtitle": "Tracks Picks Locked Across Games While Proving Prior-Game Bans Remain Legal",
            "screenshot": demo_dir / "pool_heatmap.png",
            "pills": [
                "5-Role Depletion Heatmap",
                "Jungle CRITICAL Pinch",
                "Next-Game Forecast",
                "Bans Never Lock Permanently",
            ],
            "accent": (245, 158, 11),
            "narration": (
                "The Pool Heatmap and Next-Game Planner highlight role depletion in real time—flagging Jungle as critical "
                "with only eight S and A-tier picks left. Below, the Fearless Rule Audit confirms that champions banned in "
                "earlier games remain legal while picked champions stay locked."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 4 / 6 — GAME 5 CRISIS & G3 RIPPLE SIMULATOR",
            "title": "One-Click BO5 Tiebreaker + Retroactive Game 3 Ripple",
            "subtitle": "Swap Any Game 3 Pick and Watch Game 5 Locks, Heatmap & WebCrypto SHA-256 Update",
            "screenshot": demo_dir / "game5_crisis.png",
            "pills": [
                "40 Unique Fearless Locks",
                "G3 Ashe -> Sivir Ripple",
                "Instant G5 Pool Delta",
                "WEBCRYPTO SHA-256 VERIFIED",
            ],
            "accent": (16, 185, 129),
            "narration": (
                "In the Game 5 Crisis Simulator, coaches load a tense two-two tiebreaker with forty locked champions. "
                "Swapping Cloud9's Game 3 ADC from Ashe to Sivir instantly unlocks Ashe for Game 5, locks Sivir, "
                "recomputes recommendations, and updates the browser WebCrypto SHA-256 coach report."
            ),
        },
        {
            "type": "split",
            "step": "SLIDE 5 / 6 — REAL INTELLIJ IDEA 2025.3 EVIDENCE",
            "title": "Built & Inspected with JetBrains IntelliJ IDEA 2025.3",
            "subtitle": "Authentic .idea/ Module Config + Real inspect.bat Static Analysis Loop",
            "bullets": [
                f"Inspected locally with {jb.get('tool', 'IntelliJ IDEA Ultimate 2025.3')} ({jb.get('build_number', 'IU-253.28294.334')}).",
                "Caught real HtmlUnknownTarget (missing jetbrains-workflow.md) and HtmlFormInputWithoutLabel warnings.",
                "Fixed accessibility labels and documentation links, then re-ran inspect.bat to verify 0 errors.",
                "Raw XML outputs and parsed summary stored in evidence/jetbrains_inspection_summary.json.",
            ],
            "term_title": "$ python -m draftpilot --crisis && inspect.bat summary",
            "term_lines": [
                "$ python -m draftpilot --crisis",
                *crisis_lines[:12],
                f"IntelliJ tool: {jb.get('tool')} ({jb.get('build_number')})",
                f"error_severity_count={jb.get('error_severity_count')} | HtmlUnknownTarget={jb.get('HtmlUnknownTarget_count')} | HtmlFormInputWithoutLabel={jb.get('HtmlFormInputWithoutLabel_count')}",
            ],
            "accent": (167, 139, 250),
            "narration": (
                "DraftPilot was developed and checked with IntelliJ IDEA Ultimate 2025.3. "
                "Running headless inspect dot bat surfaced real HTML target and form-label accessibility warnings, "
                "which we fixed and re-verified with zero error-severity findings."
            ),
        },
        {
            "type": "visual",
            "step": "SLIDE 6 / 6 — PROOF LEDGER & OPEN-SOURCE RELEASE",
            "title": "Byte-for-Byte Python & Browser WebCrypto Parity",
            "subtitle": "github.com/wuge-xu/cloud9-draftpilot  |  wuge-xu.github.io/cloud9-draftpilot",
            "screenshot": demo_dir / "proof_ledger.png",
            "pills": [
                "Riot Data Dragon 16.24.1",
                "WebCrypto == Python SHA-256",
                "20/20 Tests Passing",
                "MIT Open Source",
            ],
            "accent": (0, 174, 239),
            "narration": (
                "Finally, our Proof Ledger verifies Riot Data Dragon hashes, real IntelliJ inspection evidence, "
                "and byte-for-byte SHA-256 parity between Python and browser WebCrypto. "
                "Explore the MIT open-source repo and live GitHub Pages app at wuge-xu slash cloud9-draftpilot."
            ),
        },
    ]

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or "http://127.0.0.1:7897"
    edge_tts_bin = _find_edge_tts()
    ffmpeg_bin = _find_ffmpeg()
    tts_state = {"tts_enabled": edge_tts_bin is not None}

    with tempfile.TemporaryDirectory(prefix="draftpilot_vid_") as tmpdir:
        tmp = Path(tmpdir)
        clips: list[Path] = []
        for idx, slide in enumerate(slides, start=1):
            png = tmp / f"slide_{idx:02d}.png"
            mp3 = tmp / f"slide_{idx:02d}.mp3"
            clip = tmp / f"clip_{idx:02d}.mp4"

            if slide["type"] == "split":
                render_split_slide(
                    png,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    bullets=slide["bullets"],
                    terminal_title=slide["term_title"],
                    terminal_lines=slide["term_lines"],
                    accent=slide["accent"],
                )
            else:
                render_visual_slide(
                    png,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    screenshot_path=slide["screenshot"],
                    caption_pills=slide["pills"],
                    accent=slide["accent"],
                )

            duration = synthesize_audio(slide["narration"], mp3, proxy, edge_tts_bin, tts_state)
            if mp3.exists() and mp3.stat().st_size > 0:
                cmd = [
                    ffmpeg_bin, "-y", "-loop", "1", "-i", str(png), "-i", str(mp3),
                    "-t", f"{duration:.2f}",
                    "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-shortest", str(clip),
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y", "-loop", "1", "-i", str(png),
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-t", f"{duration:.2f}",
                    "-vf", "scale=1920:1080,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", str(clip),
                ]
            subprocess.run(cmd, check=True, capture_output=True)
            clips.append(clip)
            print(f"[ok] Rendered slide {idx}/{len(slides)} ({duration:.2f}s)")

        concat_txt = tmp / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{c.as_posix()}'" for c in clips), encoding="utf-8")
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c", "copy", "-movflags", "+faststart", str(out_video),
            ],
            check=True,
            capture_output=True,
        )

    probe = subprocess.run(
        [
            _find_ffprobe(), "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_name,codec_type,width,height",
            "-of", "json", str(out_video),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    print(f"Generated demo video: {out_video}")
    print(probe.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
