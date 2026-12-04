#!/usr/bin/env python3
"""Read-only evidence gate for a frictional walkthrough reel.

Checks hashes, the passing container run, verbatim code excerpts against the
project, code-then-result adjacency, quoted next steps and the absence of
instructor notes. It does not judge whether the film explains anything correctly.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from eligibility import ACTIVE, EvidenceError, MAX_TRANSCRIPT, read, require, state

METHODS = {"playwright-serve", "transcript-replay", "test-output", "terminal-capture", "report-page"}
def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inside(root, value, label):
    require(isinstance(value, str) and value.strip(), f"{label}: expected a relative path")
    rel = Path(value)
    require(not rel.is_absolute(), f"{label}: absolute path {value}")
    path = (root / rel).resolve()
    require(path.is_relative_to(root.resolve()), f"{label}: path escapes its folder: {value}")
    require(path.is_file() and path.stat().st_size > 0, f"{label}: missing or empty file {value}")
    return path


def hashed(root, value, digest, label):
    path = inside(root, value, label)
    require(isinstance(digest, str) and len(digest) == 64, f"{label}: missing sha256")
    require(sha256(path) == digest, f"{label}: sha256 does not match {value}")
    return path


def beats_of(sheet):
    beats = sheet.get("beats") if isinstance(sheet, dict) else sheet
    require(isinstance(beats, list) and beats, "beat_sheet.json has no beats")
    order = [b.get("beat_id") for b in beats]
    require(all(isinstance(x, str) for x in order) and len(set(order)) == len(order),
            "beat ids must be unique strings")
    return beats, {b["beat_id"]: i for i, b in enumerate(beats)}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def records_failures(outcome, captures):
    return not outcome["failed"] or any(c["outcome"] == "failed" for c in captures.values())


def check(reel, project):
    reel = Path(reel).resolve()
    require(reel.is_dir(), "reel folder not found")
    require(not any(p.name == "instructor-notes.md" for p in reel.rglob("*")),
            "instructor-notes.md must never be in a film reel")
    ev = json.loads(inside(reel, "film-evidence.json", "evidence").read_text())
    sheet = json.loads(inside(reel, "beat_sheet.json", "beat sheet").read_text())
    beats, index = beats_of(sheet)
    require(ev.get("schema_version") == 2, "film-evidence.json schema_version must be 2")
    require(ev.get("teaching_contract") == "code-then-result-v1", "teaching contract missing")
    audit = ev.get("audit") or {}
    report = json.loads(hashed(reel, audit.get("report"), audit.get("report_sha256"), "report").read_text())
    receipt = json.loads(hashed(reel, audit.get("receipt"), audit.get("receipt_sha256"), "receipt").read_text())
    transcript = read(hashed(reel, audit.get("transcript"), audit.get("transcript_sha256"), "transcript"), MAX_TRANSCRIPT)
    outcome = state(report, receipt, transcript)
    by_beat = {}
    ids = set()
    for cap in ev.get("captures") or []:
        require(cap.get("method") in METHODS, "Unknown capture method.")
        cid, phase, mark = cap.get("id"), cap.get("phase"), cap.get("outcome")
        require(isinstance(cid, str) and cid and cid not in ids, "Capture IDs must be unique.")
        ids.add(cid)
        if cap["method"] == "report-page":
            require(phase == "report" and mark == "reference", "A report page is not runtime evidence.")
        else:
            require(phase in ACTIVE and mark in ("passed", "failed") and phase in outcome[mark],
                    "Capture phase and outcome must agree with the actual receipt.")
        require(cap["method"] != "playwright-serve" or phase == "serve", "Browser app capture requires a serve phase.")
        require(cap["method"] != "test-output" or phase == "test", "Test capture requires a test phase.")
        hashed(reel, cap.get("path"), cap.get("sha256"), f"capture {cid}")
        targets = cap.get("beats")
        require(isinstance(targets, list) and targets, "Capture must have a film beat.")
        for beat_id in targets:
            require(beat_id in index and beat_id not in by_beat, "Capture has an unknown or reused beat.")
            require(cap.get("path") == f"media/{beat_id}.mp4", "Use the actual media/<beat_id>.mp4 compiler input.")
            require(beats[index[beat_id]].get("shot", {}).get("evidence_media") == cap["path"],
                    "The film beat must declare its bound capture.")
            by_beat[beat_id] = cap
    require(any(cap["outcome"] == "passed" for cap in by_beat.values()), "No positive runtime capture: no film.")
    require(records_failures(outcome, by_beat), "A mixed run must show a recorded failed phase.")
    require(project is not None, "Pass --project to verify source excerpts.")
    project = Path(project).resolve() if project else None
    excerpt_beats = set()
    for ex in ev.get("excerpts") or []:
        b = ex.get("beat_id")
        require(b in index, f"excerpt: unknown beat {b}")
        excerpt_beats.add(b)
        text = ex.get("text")
        require(isinstance(text, str) and text.strip(), f"excerpt {b}: empty text")
        props = beats[index[b]].get("shot", {}).get("remotion", {}).get("props", {})
        require(any(text in s for s in strings(props)), f"excerpt {b}: text is not in the beat's props")
        if project is not None:
            src = hashed(project, ex.get("path"), ex.get("sha256"), f"excerpt {b} source")
            lines = src.read_text(encoding="utf-8").splitlines()
            a, z = ex.get("start_line"), ex.get("end_line")
            require(isinstance(a, int) and isinstance(z, int) and 1 <= a <= z <= len(lines),
                    f"excerpt {b}: bad line range")
            require("\n".join(lines[a - 1:z]) == text, f"excerpt {b}: text does not match {ex.get('path')}:{a}-{z}")
    require(excerpt_beats, "no code excerpts: the film must walk through the code")

    paired = {}
    for pair in ev.get("code_result_pairs") or []:
        c, r = pair.get("code_beat"), pair.get("result_beat")
        require(c in excerpt_beats, f"pair: {c} is not an excerpt beat")
        require(c not in paired, f"pair: {c} has more than one result")
        require(r in index and index[r] == index[c] + 1, f"pair {c}: result must be the next beat")
        require(r not in excerpt_beats, f"pair {c}: result beat {r} is another excerpt")
        rb = beats[index[r]]
        require(str(rb.get("narration_text", "")).strip(), f"pair {c}: result beat {r} has no narration")
        media = pair.get("media") or {}
        hashed(reel, media.get("path"), media.get("sha256"), f"pair {c} media")
        require(rb.get("shot", {}).get("evidence_media") == media.get("path"),
                f"pair {c}: result beat {r} must name {media.get('path')} in shot.evidence_media")
        cap = by_beat.get(r)
        require(cap is not None and cap["outcome"] in ("passed", "failed")
                and cap["path"] == media.get("path") and cap["sha256"] == media.get("sha256"),
                f"pair {c}: result must be bound to the declared runtime capture")
        require(str(pair.get("observation", "")).strip(), f"pair {c}: observation missing")
        paired[c] = r
    require(set(paired) == excerpt_beats, "every excerpt beat needs exactly one code/result pair")

    require(any(by_beat[r]["outcome"] == "passed" for r in paired.values()), "No code pair demonstrates a passed path.")
    known = {s.get("change") for s in report.get("next_steps") or []}
    for step in ev.get("next_steps") or []:
        require(step.get("beat_id") in index, f"next step: unknown beat {step.get('beat_id')}")
        require(step.get("change") in known, "next step is not quoted verbatim from the audit report")

    for b in beats:
        measured = b.get("actual_duration_s")
        props = (b.get("shot", {}).get("remotion") or {}).get("props")
        if measured is not None and props is not None:
            got = props.get("durationSeconds")
            require(isinstance(got, (int, float)) and abs(got - float(measured)) <= 0.05,
                    f"beat {b['beat_id']}: props.durationSeconds must equal its measured actual_duration_s ({measured})")

    verdict = ev.get("verdict") or {}
    require(verdict.get("beat_id") in index, "verdict beat missing")
    for key, expected in (("working", outcome["passed"]), ("failed", outcome["failed"]), ("not_run", outcome["untested"])):
        got = verdict.get(key)
        require(isinstance(got, list) and all(isinstance(x, str) for x in got) and sorted(got) == sorted(expected),
                f"Verdict {key} must use the exact receipt-derived phase list.")
    return {"beats": len(beats), "excerpts": len(excerpt_beats), "captures": len(ev["captures"]),
            "next_steps": len(ev.get("next_steps") or []), "project_checked": project is not None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reel")
    parser.add_argument("--project", required=True, help="the project folder, to check excerpts against its files")
    args = parser.parse_args(argv)
    try:
        summary = check(args.reel, args.project)
    except (EvidenceError, OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        print(f"frictional check: FAIL — {exc}", file=sys.stderr)
        return 1
    note = "" if summary["project_checked"] else " (excerpts not checked against the project: pass --project)"
    print(f"frictional check: PASS — {summary['beats']} beats, {summary['excerpts']} code excerpts, "
          f"{summary['captures']} captures, {summary['next_steps']} next steps{note}. "
          "This checks evidence, not whether the film is right: watch it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
