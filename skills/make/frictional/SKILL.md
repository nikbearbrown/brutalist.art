---
name: frictional
description: Turn a runnable Frictional audit into a Liam-narrated report walkthrough with actual code, captured behavior, evidence-backed riffs, and honest demos of observed failures. Skip static-only or non-runnable projects. No grading, project changes, or publication.
---

# frictional: show what ran, then explain the report

```text
frictional /path/to/project --audit /path/to/review
./art frictional --eligible /path/to/review
./art frictional --batch /path/to/review-collection
./art frictional --check /path/to/reel --project /path/to/project
```

This is the agent-driven film companion to the [Frictional audit skill](https://github.com/nikbearbrown/frictional).
The commands check evidence; they never execute a project or render a film by themselves.
Read [riff](../riff/SKILL.md), [ai-explainer](../ai-explainer/SKILL.md),
[the evidence contract](references/evidence.md), [pipeline safety](../../../docs/PIPELINE-SAFETY.md),
and [outro lock](../../../OUTRO-LOCK.md). Use Liam and the free local Brutalist path.

## 1. Gate: only film a runnable repository

Accept a direct audit folder or a five-part project review folder with a separate `runtime/` audit.
Start with the review and the student-mode runtime report. Match the receipt, transcript and target snapshot.
Require successful (or unnecessary) setup and at least one confirmed successful app, CLI or test path.
If setup blocks everything, all paths fail, or the only artifacts are static reports, no film: return the concise blocker.
A passing test can earn a **test-only** walkthrough; never imply anyone saw an app run just because a test passed.
When a project has a working path and another path failed, **show the real failure** when it matters: input, expected behavior, observed output, and what the failure does and does not establish. Do not demonstrate untested claims as failures.

The film request by itself is not permission to run new code, reopen a service, or fetch private artifacts.
If execution is separately authorized, use the upstream Frictional runtime pass for the same frozen snapshot.
Use authorized captures from that run or its receipt-linked transcript. No host execution, live service probing,
or capturing or reproducing exploit workflows. Never turn an inaccessible target or a failed setup into a fabricated demo.

## 2. Choose the story by reading the evidence

For the main path, identify what the user did, what the project returned, and what code or design choice connects them.
Read the current project review and targeted code, setup instructions, runtime outcome, and any actual evaluation artifacts.
Select one to three representative runnable examples rather than reading the report or code aloud.

1. **Executive summary:** Cold-open on a real working example. In plain language, name the audience, problem, artifact, and why it matters.
2. **Related work:** Show the closest alternative the report actually establishes. If none was checked, say so; do not invent superiority.
3. **Methods and feasibility:** Show relevant setup context briefly. Pair each short, verbatim, source-located code excerpt with its result in the very next beat. Label runtime conditions and inputs.
4. **Evaluation and riff:** Show what an actual test or demo proved, using the input, expected result and observed result. For a material mixed outcome, show the failed check beside what worked. Explain one specific trade-off and one limitation. Distinguish a reviewer recommendation from a result.
5. **Overall assessment:** Say what worked here, what failed here, and what was not checked; give one source-backed next step and its acceptance check. Close with Your Turn and the standard outro.

For end-of-command transcripts, label the replay accordingly. A reconstruction is not live footage.
An app action requires motion showing the change. A still or report card can establish only what is visible on it.
Use the renderer's real clip input, `media/<beat_id>.mp4`, for captured runtime beats.
Capture terminal output with the included transcript replay helper, or use real, permissioned recordings
of the same run. No mock dashboards, generated screenshots, fabricated traces, or log output presented as broader validation.
Record `CAPTURE.md` with source, receipt, phase, action, visible outcome, timestamps, and any edits/redaction.

## 3. Generate and verify the film

Write a beat sheet and [film evidence ledger](references/evidence.md); use the standard Brutalist
`SOURCES.md`, `FACTCHECK.md`, `SHOTLIST.md` and `PROMPTS.md` workflow. Keep all outputs in a private
reel outside the project. Match the frozen source bytes and keep any redacted derivative visibly labelled.
Never copy or show instructor notes, identities, credentials, private data, or raw unscreened logs.
Use only synthetic/sample input or authorized sanitized examples; review who will see the result before sharing.
Do not use student work as a public example, upload it, change access, or publish a film without explicit permission.

```sh
./art frictional --check REEL --project PROJECT
python3 runtime/scripts/generate_audio_kokoro.py REEL
python3 runtime/scripts/remotion_scenes.py REEL
./art final REEL --local --height 2160 --fps 30 --out REEL/exports/landscape
./art frictional --check REEL --project PROJECT
```

Time beats to measured narration; preserve the real action, its pauses and exit status. Watch the full master
and listen before delivery. The checker confirms binding and required evidence, not whether the footage proves the narration.
Deliver the film plus what worked, the failure or limitation shown, and the relevant report.
Do not stage uploads, publish, or write changes into the audited project.
