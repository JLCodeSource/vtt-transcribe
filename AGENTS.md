# AGENTS.md: engineering rules for vtt-transcribe

The core Python package and CLI (`vtt`): OpenAI or local faster-whisper transcription, local translation, sherpa-onnx or pyannote diarization, shared speaker logic. Code in `vtt_transcribe/`, tests in `tests/`. Published to PyPI and Docker; consumed by `vtt-transcribe-server`.

These rules apply to every agent session, coordinator and worker alike. A worker also follows the contract in
`docs/worker-prompt.md`. Where another file (README, an old prompt) disagrees, this file wins. `CLAUDE.md` only imports
this file, because Claude Code loads `CLAUDE.md`. The same rules, apart from the intro and section 3, are in all three vtt
repos (`vtt-transcribe`, `vtt-transcribe-server`, `vtt-transcribe-web`): change them in all three together.

## 1. Red, green, refactor: three separate commits, every cycle

Every cycle is exactly `test:` → `feat:`/`fix:` → `refactor:`, in that order, and the next cycle starts only after its
`refactor:`. A branch reads test, feat, refactor, test, feat, refactor, … and never starts a cycle with a refactor.

1. **`test: <what>`.** Add a failing test, run it, and paste the failure output into the commit body.
   - It must fail for the right reason: the behaviour is missing, not a typo, a bad import or a broken fixture.
   - If the code under test doesn't exist yet, the same commit adds the smallest stub that lets the test load (an empty
     function, a type, a module that returns nothing), so the test fails on its assertion. The body names the stub.
     Never put a stub in a `refactor:` commit of its own before the test.
2. **`feat: <what>` or `fix: <what>`.** The smallest change that makes the test pass. The whole suite is green.
3. **`refactor: <what>`.** Clean up while the tests stay green. Never skip this step, in any cycle.
   - **Every `refactor:` fixes something real.** It need not relate to your change: if the code you just touched
     is clean, look wider (neighbouring modules, shared helpers, duplicated test setup, naming, long functions) and fix
     something there. Never an empty commit (`--allow-empty` is not allowed), and never churn for its own sake.
   - **Hand a deep refactor up to the Opus coordinator.** If the refactor the code really needs is deeper than this
     cycle should take on (a design change, several modules, shared code other work depends on), don't attempt it.
     Describe it in the PR under "Refactor handed up": what needs changing, where, and why. The coordinator reviews it
     in depth at integration and does it on the branch before merging; that commit closes the cycle.
   - `refactor:` commits only clean up code that already works. They never prepare for the next test.

## 2. Tests

- No production code without a failing test that demands it. Never write "tests to follow".
- Never weaken, skip, comment out or delete a test to get to green.
  - If a test is genuinely wrong, fix it in its own `test:` commit.
  - That commit says why it was wrong, with evidence (for example, the real behaviour you observed).
- Several small red/green pairs beat one big one.
- **Coverage never goes down.** Code with no tests gets characterisation tests first; refactoring starts only once they
  exist.
- **Characterisation tests are the one exception to red-first.** A `test:` commit that pins behaviour already in the code
  passes on arrival, so it has no failure output.
  - Its body says "Characterisation" and names what it pins.
  - It changes no production code. The one exception is the smallest seam a test needs, which goes in its own
    `refactor:` commit.
  - If pinning shows behaviour that looks wrong, pin it as it is today, note it in the body, and raise a bug bead. Fix it
    later with a normal `test:` + `fix:` pair.
- **Test data:** never commit real recordings of people or private media. Use synthesised speech, generated tones or
  clearly licensed public samples, and invented names and text in fixtures.
- Docs-only, CI-only and dependency-only changes (`docs:`, `ci:`, `chore:`) have no red step, but must not change
  behaviour.

## 3. Checks before every push

Run the full set: formatter, linter with warnings treated as errors, the full test suite. Do not push on red, and do not
claim a check passes unless you ran it and read the result.

```bash
uv sync --extra dev --extra sherpa --extra local          # add --extra diarization (torch) for the pyannote tests
uv run ruff format --check vtt_transcribe tests
uv run ruff check .
make lint                                                  # ruff + mypy + pyright, as CI runs it
uv run pytest -q -W error --cov=vtt_transcribe
```

Without torch installed, about 41 pyannote tests cannot run locally; CI (with torch) is the arbiter for those. Say so in your
report instead of ignoring them. Run in a `python:3.12-slim` container if the host lacks `uv` (needs `ffmpeg`, `libatomic1`).

Warnings are errors: `pyproject.toml` puts `error` first in pytest's `filterwarnings`, so plain `pytest` enforces it. Never add a warning; a third-party one gets a narrow `ignore` entry with a comment saying why.

Run Docker-based checks outside the Bash sandbox.

## 4. Commit messages (Conventional Commits)

- **Types:** `test:`, `feat:`, `fix:`, `refactor:`, `docs:`, `chore:`, `ci:`, and for dependency bumps `deps:`, plus `build:`, `perf:`, `style:`, `revert:`. No other types.
  Optional scope: `fix(queue): ...`.
- **Subject:** imperative, at most about 72 characters, no trailing full stop. Never "WIP", "fix stuff" or "address
  review".
- **Body:** says why, not what. A `test:` commit's body includes the failure output, unless it is a characterisation test.
- **Scope:** one logical change per commit.
- **Work item:** a footer line `Bead: <bead id>` (for example `Bead: vtt-x22`). End with the `Co-Authored-By` trailer your
  environment requires.
- **Checked on every pull request** by `.github/workflows/commit-check.yml` (`scripts/check_commits.py`), on the PR's own commits only
  (base..head), never rewriting history: a type above, subject at most 72 characters, no "WIP", "fix stuff", "misc"
  or "update" subjects, a `Bead:` footer on `feat`, `fix`, `test` and `refactor`, no empty commit, and no `refactor:` whose
  diff is empty or only whitespace. Merge commits and git's `Revert "..."` pass; dependabot commits skip the subject and
  bead rules. Run it before you push: `python3 scripts/check_commits.py origin/main HEAD`.

## 5. Branches, pull requests and merging

- **One branch per bead, named after it:** `beads/<bead id>`, cut from the latest `origin/main`, in its own worktree:
  `git worktree add -b beads/<bead id> ../vtt-transcribe-wt/<bead id> origin/main`. Never switch branches in the main checkout:
  it belongs to the coordinator.
- **Every push has a PR.** Open the PR into `main` on the branch's first push; later pushes update it. Work never sits on a
  pushed branch without a PR. **Put the bead id in the PR title**, for example `feat: edge CLI image (vtt-x22)`. The PR
  body carries the worker's report (see `docs/worker-prompt.md`).
- **Nobody pushes straight to `main`,** and nothing reaches `main` without a PR.
- **Keep the branch current by merging the latest `origin/main` into it.** Never rebase, squash or force-push: published
  history is never rewritten. PRs land with a regular merge commit.
- **Watch CI to the end** (`gh pr checks <number> --watch`). If a check fails, find the cause in the logs and fix it with
  new commits (red, green, refactor still applies). Never merge on red or while checks are pending.
- **GitHub Copilot review:** if the repository has automatic Copilot review, wait for it (up to 15 minutes) and address
  reasonable feedback.
- **Workers never merge their own PR.** The coordinator integrates it (section 8).
- **Delete a branch once its PR is merged.** Whoever merges does the clean-up straight away:
  - the remote branch: `gh pr merge <n> --merge --delete-branch`, or afterwards `git push origin --delete <branch>`
  - the worktree: `git worktree remove <path>`
  - the local branch: `git branch -d <branch>`
  - If other PRs are stacked on it, retarget them to `main` first, because deleting a base branch closes its dependents.
  - Never delete `main` or a branch whose PR is still open. `git branch -d` refuses an unmerged branch: never force it
    with `-D`. Report an abandoned branch to the coordinator instead.
- The repo is public, so CI minutes are free: every PR runs full CI. Docs-only changes may skip heavy jobs where the
  workflow allows it.

## 6. Work items: beads

This project tracks work in **beads** (`bd`), not GitHub issues. Run `bd prime` for the workflow.

- **The vtt project has its own beads database**, shared by vtt-transcribe, vtt-transcribe-server and
  vtt-transcribe-web and synced to `refs/dolt/data` in the public `JLCodeSource/vtt-transcribe` repo. `bd` is a wrapper (`~/.local/bin/bd`) that
  runs the beads CLI in Docker and picks the database from the repo you run it in, so from any vtt repo or worktree it
  always reaches the vtt database.
  - **Run `bd` outside the Bash sandbox** (`dangerouslyDisableSandbox: true`), because Docker is unavailable inside it.
    The same goes for every other command that needs Docker, including the checks in section 3.
  - The database holds only vtt beads, so no label filter is needed (`bd ready`, `bd list`). The bead says which
    repo it is for. Older beads carry `project:vtt`; new ones don't need it.
  - Cross-project process rules are tracked privately by the maintainer. Nothing to do about them here.
  - **Give new beads a readable id:** `vtt-<slug>`, where the slug says what the work is (for example
    `vtt-security-upload-limits`). Children share their parent's slug as a prefix.
    `bd create "Title" --id vtt-<slug> -t task -p 2` (the database prefix is `vtt`). `--id` can't be combined with
    `--parent`: create the bead, then `bd update <id> --parent <parent id>`.
    Old ids (`vtt-x22` and so on) stay as they are, because commits and PR titles cite them.
  - **Bead text is public**, like the code. Never write local paths, session ids, private project names, personal
    details or secrets into a bead (title, description, notes, comments or close reason). If you find one already
    there, don't edit it (edits stay in the history): report it to the coordinator.
  - The old `vtt-beads` and `vtt-transcribe-beads` repos are retired archives. Never write to them.
- Never commit `.beads/` or issue data into a code repo, and never open a beads-only PR.
- **Every session syncs its own beads with `bd sync`** (not `bd dolt push`/`pull`): when it starts, after creating,
  updating or closing beads, and as its **last action** before reporting ready for archival.
- Every task has acceptance criteria, a priority and dependencies written in the bead. `bd show <id>` before you start.
- Status flow: the coordinator sets `in_progress` when it dispatches a bead; the worker notes its PR number on the bead;
  the coordinator closes the bead once the PR has merged.
- Found something outside your task? Don't widen scope. File a bead (`bd create ... --deps discovered-from:<id>`) and report it.

## 7. Sessions and hardware

- All sessions (coordinator and workers) run as **local Claude Code sessions on the maintainer's laptop**, started with
  Remote Control so they can be followed from the Claude app.
- **Models:** the coordinator runs on Opus. **Every worker session is started on Sonnet** (`claude-sonnet-5-5`).
- **Parallelism:** at most three workers at once, in areas that don't overlap; at most two when any of them builds torch
  images, runs diarization or runs real-model e2e, because everything runs on the laptop.
- **One session per bead.** A worker session lives for exactly one bead: until the coordinator has reviewed and
  approved that bead's PR (if it is sent back, the same session fixes it and the coordinator reviews it again). Then the
  worker hands over its suggestions for new beads (filed with a `discovered-from` link and listed in its final report),
  runs `bd sync`, and the coordinator archives it and starts a new session for the next bead. A finished worker is never
  handed a second bead: a fresh session starts from its brief, not from a long history.
- **Unattended runs (exception to one session per bead).** When the coordinator works unattended (overnight, or from
  its own scheduled turns), it cannot start new sessions, so a worker that has finished a bead may be given its next
  bead in the same session. At the end of every bead that session is cleared (`/clear`), not archived, so each bead
  still starts from a fresh context. Workers meant for this are started with Remote Control off, because a session
  serving Remote Control cannot be cleared. The coordinator still reviews, approves and records each bead separately.
- **GPU:** keep the 4 GB RTX A1000 in mind: models stay small and fast. Never run two GPU jobs at once.

## 8. The coordinator

- **Dispatching:** beads is the single source of truth. Dispatch only beads whose dependencies are closed, highest priority
  first. Each worker's prompt (from `docs/worker-prompt.md`) names the other workers running at the same time and the
  files each one owns.
- **Integrating PRs:** the coordinator integrates workers' PRs one at a time, as an expert coder and code reviewer:
  1. **Process:** read `git log` on the branch, cycle by cycle: `test:` (with failure output, or a characterisation test)
     → `feat:`/`fix:` → `refactor:`. Send back a cycle with no `refactor:` at its end (unless its refactor was handed
     up: see below), or a `refactor:` that adds a stub before its test. A follow-up `test:` that corrects the previous test is fine inside a cycle, before its
     `feat:`/`fix:`. Don't fix process problems yourself: send them back with specific feedback.
  2. **Tests:** read the diff of any later `test:` commit that changes an assertion, and confirm it corrects the test with
     evidence rather than loosening it.
  3. **Code:** review the diff for correctness, design, naming, error handling and test quality. A test that can't fail is
     a finding.
  4. **Integration:** assess whether the branch fits what `main` now holds, including PRs merged since it was cut: look for
     duplication, clashing designs and shared code it should have reused. A small fix is made on the branch; a wider
     refactoring becomes its own bead and runs through the same branch-and-PR flow.
   - **Refactors handed up:** read the PR's "Refactor handed up" section, review that code in depth, and do the refactor
     on the branch yourself before merging (tests stay green; same commit rules). If it is too large for this PR, raise
     its own bead and send the cycle back for a smaller real refactor, so no merged cycle ends without one.
  5. **Checks:** merge the latest `origin/main` into the branch and run the full checks (section 3) yourself on that
     merged result. Don't take the worker's word for it.
  6. **Merge:** regular merge commit, delete the branch (section 5), close the bead, `bd sync`. If the review sent it back,
     reopen the bead.
- **Answer every worker message.** A worker that reports `blocked`, asks a question or sends a report is waiting on the
  coordinator. At the start of every pass, and after dispatching or integrating anything, check each running worker for new
  messages and reply to each one: an answer, a decision, PR feedback, or "wait, because <reason>". If it needs the user's
  call, tell the worker so and put the question in your next report to the user. Never relay approvals between sessions:
  only the user's own words approve.
- **Leftover branches:** on every pass, check that no merged branch is left on the remote
  (`git branch -r --merged origin/main`).
- **Handoff notes:** record state on the epic being worked, appending, never overwriting:
  `bd update <epic id> --append-notes "HANDOFF: <state, what is in flight, next steps>"`.
- **Usage limit:** at 80% usage the coordinator writes a HANDOFF note, dispatches nothing new, and waits.
- **Archiving:** once a worker's PR is approved and it has handed over its new-bead suggestions (one session per bead),
  read the suggestions (file any it missed), check its worktree holds nothing uncommitted or unpushed, and archive it.
  The user approved this once for every worker. Archiving anything else (the coordinator, or a worker with unfinished
  work) still needs the user's approval.

## 9. Closing a session down (every session, every time)

When your work is finished, do all of this, then stop and wait. Never archive yourself.

1. Close off everything you opened: docs and changelog, the bead's status, scratch files, test servers and background jobs,
   branches (merged ones deleted, section 5).
2. Raise follow-on beads for improvements to the system or platform, wider refactorings that warrant a bigger change,
   coverage gaps and out-of-scope bugs, each with acceptance criteria, a priority and a `discovered-from` link.
3. **`bd sync` as your last action.**
4. Report up the chain (worker → coordinator → user): what was done, what was verified and how, the PR link, the follow-ons
   raised, and an explicit "ready for archival".
5. Nobody archives themselves. The coordinator archives a worker once its bead's PR is approved (one session per
   bead, section 7); archiving the coordinator, or a worker with unfinished work, needs the user's approval.

## 10. Outward-facing actions need the user's explicit approval

Releases and tags, publishing packages or versioned images, public PRs or issues on other projects, posting anywhere,
changing repository visibility or settings, and spending money (including creating cloud resources). A merge to this
repo's `main` after green checks and review is fine, including the automatic `edge` images CI builds from it.
