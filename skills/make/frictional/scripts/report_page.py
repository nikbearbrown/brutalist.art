#!/usr/bin/env python3
"""Render a Frictional report.json (schema 2) as a page for capture: next steps, the
container run and the GLP component table, exactly as the report states them.

    report_page.py --report AUDIT/report.json --out PAGE_DIR

Student mode only: refuses a report written in instructor mode, and never reads
instructor-notes.md. Text is HTML-escaped; nothing is added but headings.
"""
import argparse
import html
import json
from pathlib import Path
import sys

GLP_STATES = {"evidence_recorded": "Evidence recorded", "no_evidence": "No evidence in this project",
              "needs_course_data": "Needs course data"}
PRIORITY = {"P0": "P0 · fix first: it does not install or run", "P1": "P1 · core evidence missing or failing",
            "P2": "P2 · clarity and traceability"}

CSS = """
body { margin: 0; background: #F2F0E9; color: #3D3929; font-family: Georgia, serif; }
.wrap { width: 1680px; margin: 40px auto; }
.kicker { font: 600 20px ui-monospace, Menlo, monospace; letter-spacing: .08em; text-transform: uppercase; color: #8A7F6E; }
h1 { font-size: 46px; margin: 6px 0 20px; } h2 { font-size: 30px; margin: 28px 0 10px; }
.card { background: #fffefb; border: 2px solid #3D3929; border-radius: 14px; padding: 18px 24px; font-size: 24px; line-height: 1.4; }
.step { margin: 8px 0; } .check { color: #6B6355; font-size: 21px; }
table { border-collapse: collapse; width: 100%; font-size: 20px; }
td, th { text-align: left; padding: 8px 10px; border-bottom: 1px solid #D8D2C4; vertical-align: top; }
th { font: 600 17px ui-monospace, Menlo, monospace; text-transform: uppercase; color: #8A7F6E; }
.ok { color: #3E6B3A; font-weight: bold; } .need { color: #8A6A2A; } .none { color: #8A4A3A; }
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    report = json.loads(Path(a.report).read_text())
    if report.get("schema_version") != 2:
        print("report_page: needs a Frictional 0.2 report (schema version 2)", file=sys.stderr)
        return 2
    if report.get("mode") != "student":
        print("report_page: films use the student-mode report only", file=sys.stderr)
        return 2
    e = html.escape
    steps = report["next_steps"]
    if steps:
        body = "".join(f'<div class="step"><b>{e(PRIORITY[s["priority"]])}</b><br>{e(s["change"])}'
                       f'<div class="check">How you will know it worked: {e(s["check"])}</div></div>' for s in steps)
    else:
        body = "No next steps follow from what this audit could check. That is not a verdict on the work."
    run = report.get("run")
    run_html = ("Not run." if not run else
                f'{e(run["runtime"])} · image {e(run["image"])} · {e(run["spec_source"])}<br>' +
                " · ".join(f"{e(k)}: {e(v)}" for k, v in sorted(run["outcomes"].items())))
    rows = "".join(
        f'<tr><td><b>{e(r["id"])}</b> {e(r["name"])}</td><td class="{ {"evidence_recorded": "ok", "needs_course_data": "need"}.get(r["status"], "none") }">'
        f'{e(GLP_STATES[r["status"]])}</td></tr>' for r in report["glp"])
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Frictional report</title>'
            f'<style>{CSS}</style></head><body><div class="wrap">'
            f'<div class="kicker">Frictional report · report.json · {e(report["target"].get("name", ""))}</div>'
            f'<h1>What the audit found</h1>'
            f'<h2>Next steps</h2><div class="card" id="steps">{body}</div>'
            f'<h2>Container run</h2><div class="card" id="run">{run_html}</div>'
            f'<h2>Frictional components (no score is computed)</h2><div class="card"><table id="glp">'
            f'<tr><th>Component</th><th>Status</th></tr>{rows}</table></div>'
            f'</div></body></html>')
    dest = Path(a.out)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(page)
    print(json.dumps({"page": str(dest / "index.html"), "next_steps": len(steps)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
