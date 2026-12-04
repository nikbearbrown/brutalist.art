#!/usr/bin/env python3
"""Read-only eligibility for Frictional films; never fetch or run project code."""
import hashlib
import json
from pathlib import Path
import sys

PHASES = ("setup", "run", "test", "serve")
ACTIVE = PHASES[1:]
MAX_JSON = 16 * 1024 * 1024
MAX_TRANSCRIPT = 32 * 1024 * 1024


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def read(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    require(len(data) <= limit, "Evidence exceeds the supported inspection limit.")
    return data


def member(root, rel):
    root = Path(root).resolve()
    path = (root / rel).resolve()
    require(path.is_relative_to(root) and path.is_file(), "Required evidence file is absent or outside the review.")
    return path


def state(report, receipt, transcript):
    require(isinstance(report, dict) and report.get("schema_version") == 2 and report.get("mode") == "student",
            "A schema-2 student-mode runtime report is required.")
    require(isinstance(receipt, dict) and receipt.get("runner") == "frictional" and receipt.get("receipt_version") == 1
            and receipt.get("isolated") is True and receipt.get("environment") == "posix-container"
            and (receipt.get("runtime") or {}).get("name") in ("docker", "podman") and receipt.get("finished_at"),
            "A completed, isolated Frictional container receipt is required.")
    require((receipt.get("transcript") or {}).get("sha256") == hashlib.sha256(transcript).hexdigest(),
            "Transcript does not match the receipt.")
    target = report.get("target") or {}
    require(target.get("revision") == receipt.get("revision"),
            "Report and receipt refer to different revisions.")
    run = report.get("run") or {}
    require(run and run.get("image") == receipt.get("image"), "Report does not match the recorded container image.")
    phases = receipt.get("overall") or {}
    reported = run.get("outcomes") or {}
    require(all(reported.get(p) == phases.get(p) for p in PHASES), "Report and receipt phase outcomes disagree.")
    require(phases.get("setup") in ("passed", "not_run", "not_run_by_spec")
            and (phases.get("setup") == "passed" or (receipt.get("planned") or {}).get("setup") == 0),
            "Setup blocked execution; no film.")
    require(not receipt.get("stopped") and not receipt.get("error"), "Runtime stopped before a usable demonstration.")
    commands = receipt.get("commands") or []
    require(isinstance(commands, list) and all(isinstance(c, dict) for c in commands), "Invalid command evidence.")
    output = set()
    for line in transcript.splitlines():
        if line.strip():
            row = json.loads(line)
            require(isinstance(row, dict), "Invalid transcript row.")
            p, idx = row.get("phase"), row.get("n", row.get("index"))
            if p in ACTIVE and type(idx) is int and (row.get("line") or row.get("text")):
                output.add((p, idx))
    passed = []
    failed = []
    for p in ACTIVE:
        if p == "serve":
            served = receipt.get("serve") or {}
            if phases.get(p) == "passed" and served.get("answered") is True:
                passed.append(p)
            if phases.get(p) == "failed" and served.get("state"):
                failed.append(p)
        else:
            rows = [c for c in commands if c.get("phase") == p]
            if phases.get(p) == "passed" and rows and all(type(c.get("exit_code")) is int and c["exit_code"] == 0 for c in rows):
                # A silent command can show its recorded exit, but is not a demonstrated UI.
                passed.append(p)
            if phases.get(p) == "failed" and any(
                (type(c.get("exit_code")) is int and c["exit_code"] != 0) or c.get("timed_out") is True for c in rows
            ):
                failed.append(p)
    require(all(phases.get(p) not in ("passed", "failed") or p in passed + failed for p in ACTIVE),
            "A declared run outcome is missing matching command or serve evidence.")
    require(passed, "No successful app, CLI or test path was recorded; no film.")
    return {"passed": passed, "failed": failed, "output_phases": sorted({p for p, _ in output}),
            "untested": [p for p in ACTIVE if p not in passed + failed]}


def classify(folder):
    folder = Path(folder).resolve()
    require(folder.is_dir(), "Review folder not found.")
    runtime = folder / "runtime" if (folder / "runtime").is_dir() else folder
    require((runtime / "run" / "receipt.json").is_file(), "Static-only or missing runtime receipt; no film.")
    report = json.loads(read(member(folder, runtime.relative_to(folder) / "report.json"), MAX_JSON))
    receipt = json.loads(read(member(folder, runtime.relative_to(folder) / "run/receipt.json"), MAX_JSON))
    transcript = read(member(folder, runtime.relative_to(folder) / "run/transcript.jsonl"), MAX_TRANSCRIPT)
    return state(report, receipt, transcript)


def result(folder):
    try:
        return {"status": "ready-for-capture", **classify(folder)}
    except EvidenceError as e:
        return {"status": "not-eligible", "reason": str(e)}
    except (OSError, ValueError, TypeError, AttributeError, UnicodeError, KeyError):
        return {"status": "not-eligible", "reason": "Runtime evidence is missing or invalid; no film."}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("eligible", "batch"))
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    if args.mode == "eligible":
        row = result(args.folder)
        print(json.dumps(row, indent=2))
        return int(row["status"] != "ready-for-capture")
    if not args.folder.is_dir():
        parser.error("review collection not found")
    children = [x for x in sorted(args.folder.iterdir()) if x.is_dir() and not x.is_symlink()
                and ((x / "project-review.md").is_file() or (x / "report.json").is_file() or (x / "runtime").is_dir())]
    rows = [{"review": x.name, **result(x)} for x in children]
    eligible = sum(r["status"] == "ready-for-capture" for r in rows)
    print(json.dumps({"total": len(rows), "eligible": eligible, "skipped": len(rows) - eligible, "reviews": rows}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
