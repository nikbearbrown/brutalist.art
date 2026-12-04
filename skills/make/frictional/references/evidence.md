# Frictional film evidence ledger

Use `film-evidence.json` schema version 2. All media and evidence paths are relative to the private reel. The checker reads files only; it does not run code or treat the ledger as proof that a frame shows what the narrator claims.

- `teaching_contract: "code-then-result-v1"`.
- `audit`: `report`, `receipt`, `transcript` and their respective `*_sha256` hashes. Use the approved student-mode runtime report, a completed Frictional Docker/Podman receipt, and the transcript with the hash recorded by that receipt. Avoid storing these outside the private reel. If the original artifacts cannot safely be copied, stop and use a clean, separately authorized evidence bundle instead of rewriting a receipt or hash.
- `excerpts[]`: `beat_id`, `path` (project-relative), `start_line`, `end_line`, `sha256` of the whole source file and verbatim `text`. Code on screen must match the frozen source.
- `captures[]`: unique `id`, `path`, `sha256`, `method` (`playwright-serve`, `transcript-replay`, `test-output`, `terminal-capture`, or `report-page`), `phase` (`run`, `test`, `serve`, or `report`), `outcome` (`passed`, `failed`, or `reference` for a report), and `beats`. Declare the exact file the compiler uses: `media/<beat_id>.mp4`. A report capture is context, not runtime footage.
- `code_result_pairs[]`: `code_beat`, next `result_beat`, `observation`, and `media: {path, sha256}`. The result beat uses a declared runtime capture, not a report page; its `shot.evidence_media` is that exact file path. One or more pairs must demonstrate a passed path.
- `next_steps[]`: `beat_id`, `change` taken from the audit, plus any acceptance check copied into the on-screen explanation.
- `verdict`: `beat_id`, `working`, `failed`, `not_run` (arrays of exact phase names `run`, `test`, or `serve`), and `untested` (specific unsupported claims). Partition all three phases using the gate's reported states. Show at least one real failed phase in a mixed run. Record any other unfilmable failure as a limitation, not as a demo. If none of the failure evidence can be shown safely, stop rather than make a misleading success-only cut.

Example: a CLI run prints the correct output, then a held-out test returns an assertion error. Show the run output and the test output as distinct runtime beats; the verdict records `working: ["run"]`, `failed: ["test"]`, `not_run: ["serve"]`. Neither a static report nor a sole failed setup qualifies. A test-only film must say it shows a test and cannot claim that the viewer saw the live app.

At minimum, inspect that the frozen source corresponds to the audit, the runtime clip is genuine, captures do not reveal private information, code and result match, and the film gives failures and uncertainty the same care as successes.
