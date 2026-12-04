#!/usr/bin/env python3
"""Write a terminal replay page from a Frictional run's transcript, for capture_web.py.

The page shows only what the container run recorded: each command as it was run and
its output lines, in their recorded order, appearing at their recorded times
(optionally sped up, and labelled so). It invents nothing. Lines are HTML-escaped.

    transcript_page.py --run AUDIT/run --phases setup,test --out PAGE_DIR [--speed 4] [--max-lines 40]

Writes PAGE_DIR/index.html and prints the expected final line, for an `expect` step.
"""
import argparse
import html
import json
from pathlib import Path
import re
import sys

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>
  body {{ margin: 0; background: #F2F0E9; font-family: ui-monospace, Menlo, monospace; }}
  .frame {{ margin: 20px auto; width: 1820px; }}
  .label {{ font-family: Georgia, serif; color: #3D3929; font-size: 30px; margin: 0 0 14px 4px; }}
  .term {{ background: #1B1B1B; color: #E8E4DA; border-radius: 14px; padding: 26px 30px; height: 900px;
           overflow: hidden; font-size: 28px; line-height: 1.4; box-shadow: 0 6px 24px rgba(0,0,0,.18); }}
  .cmd {{ color: #F0B48A; }} .cmd::before {{ content: "$ "; color: #9DBF8C; }}
  .bad {{ color: #E8A59B; }} .good {{ color: #9DBF8C; }} .done {{ color: #9DBF8C; }} .fail {{ color: #E8A59B; }}
  .term .label {{ color: #E2C99A; font-style: italic; font-size: 28px; }}
  .line {{ white-space: pre-wrap; overflow-wrap: anywhere; display: none; }}
</style></head>
<body><div class="frame">
<div class="label">{label}</div>
<div class="term" id="term">{lines}</div>
</div>
<script>
const items = Array.from(document.querySelectorAll('.line'));
const term = document.getElementById('term');
const start = performance.now();
function tick() {{
  const now = (performance.now() - start) / 1000;
  for (const el of items) if (el.style.display !== 'block' && Number(el.dataset.t) <= now) {{
    el.style.display = 'block'; term.scrollTop = term.scrollHeight;
  }}
  if (items.some(el => el.style.display !== 'block')) requestAnimationFrame(tick);
}}
requestAnimationFrame(tick);
</script></body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, help="the audit's run/ folder (receipt.json, transcript.jsonl)")
    ap.add_argument("--phases", default="setup,test", help="comma list of phases to show, in order")
    ap.add_argument("--out", required=True)
    ap.add_argument("--speed", type=float, default=1.0, help="replay speed-up; >1 is labelled on the page")
    ap.add_argument("--max-lines", type=int, default=40, help="output lines kept per command (head and tail)")
    ap.add_argument("--lead", type=float, default=1.0, help="seconds before the first line")
    ap.add_argument("--pause", type=float, default=1.0, help="added reading pause between commands (disclosed on the page)")
    ap.add_argument("--orders", help="history only: comma list of commit orders to show, e.g. 1,2")
    a = ap.parse_args(argv)

    run = Path(a.run)
    receipt = json.loads((run / "receipt.json").read_text())
    rows = [json.loads(x) for x in (run / "transcript.jsonl").read_text().splitlines() if x.strip()]
    phases = [p.strip() for p in a.phases.split(",") if p.strip()]
    commands = [c for c in receipt.get("commands", []) if c.get("phase") in phases and c.get("phase") != "history"]
    commands.sort(key=lambda c: (phases.index(c["phase"]), c.get("index", 0)))
    if "history" in phases:
        # Tests re-run at each recorded commit, oldest first (receipt["history"]).
        test_cmds = [c.get("cmd", "") for c in receipt.get("commands", []) if c.get("phase") == "test"]
        total = len(receipt.get("history") or [])
        keep = {int(x) for x in a.orders.split(",")} if a.orders else None
        for h in receipt.get("history") or []:
            if keep is not None and h.get("order") not in keep:
                continue
            commands.append({"phase": "history", "order": h.get("order"), "commit": h.get("commit", ""),
                             "cmd": test_cmds[0] if test_cmds else "(test command)", "total": total,
                             "outcome": h.get("outcome"), "category": h.get("failure_category")})
    if not commands:
        print("transcript_page: no commands in those phases", file=sys.stderr)
        return 1

    out_lines, clock, last = [], a.lead, ""
    def style(stream, text):
        if stream == "note":
            return "label"
        if re.search(r"\b(FAIL|FAILED|Error|Traceback|AssertionError)\b", text):
            return "bad"
        if re.match(r"\s*(OK|Successfully)\b", text):
            return "good"
        return ""

    for c in commands:
        if c["phase"] == "history":
            out_lines.append((clock, "label", f"commit {c['commit'][:7]} ({c['order']} of {c['total']}, oldest first)"))
            clock += 0.5
            mine = [r for r in rows if r.get("phase") == "history" and r.get("order") == c["order"]]
        else:
            mine = [r for r in rows if r.get("phase") == c["phase"] and r.get("n", r.get("index")) == c.get("index")]
        out_lines.append((clock, "cmd", c.get("cmd", "")))
        if len(mine) > a.max_lines:
            half = a.max_lines // 2
            skipped = len(mine) - 2 * half
            mine = mine[:half] + [{"t": mine[half]["t"], "stream": "note", "line": f"… {skipped} lines not shown …"}] + mine[-half:]
        base = mine[0]["t"] if mine else 0.0
        for r in mine:
            out_lines.append((clock + 0.4 + max(0.0, (r["t"] - base)) / a.speed, style(r.get("stream"), r.get("line", "")),
                              r.get("line", "")))
        clock = out_lines[-1][0] + 0.6
        if c["phase"] == "history":
            ok = c.get("outcome") == "passed"
            last = "[passed]" if ok else f"[failed{': ' + c['category'] if c.get('category') else ''}]"
        else:
            took = c.get("seconds")
            ok = c.get("exit_code") == 0 and not c.get("timed_out")
            last = f"[exit {c.get('exit_code')}{', timed out' if c.get('timed_out') else ''}" + \
                (f", {took:.1f} s]" if isinstance(took, (int, float)) else "]")
        out_lines.append((clock, "done" if ok else "fail", last))
        clock += a.pause

    body = "\n".join(
        f'<div class="line {cls}" data-t="{t:.2f}">{html.escape(text)}</div>' for t, cls, text in out_lines)
    image = html.escape(str(receipt.get("image", "container")))
    if receipt.get("timing") == "end-of-command":
        timing = "each command's lines appear together, as recorded at its end"
    elif a.speed == 1:
        timing = "lines keep their recorded spacing within each command"
    elif a.speed > 1:
        timing = f"lines keep their recorded order, sped up {a.speed:g}x"
    else:
        timing = f"lines keep their recorded order, slowed {1 / a.speed:g}x to be read"
    label = (f"Recorded output of the Frictional container run ({image}): {timing}; pauses between commands "
             "are added for reading. Nothing here was typed for the film.")
    dest = Path(a.out)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(PAGE.format(title="Frictional run replay", label=html.escape(label), lines=body))
    print(json.dumps({"page": str(dest / "index.html"), "final_line": last, "seconds": round(clock, 2),
                      "commands": len(commands)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
