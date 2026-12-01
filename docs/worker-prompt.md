# Worker contract for vtt-transcribe

Every worker session follows this contract and `AGENTS.md`, which it loads automatically (through `CLAUDE.md`). The
coordinator fills in the task section below and starts the worker with it, **on Sonnet** (`claude-sonnet-5-5`).

## Your task

- **Bead:** `<bead id>`. Start by running `bd sync`, then `bd show <bead id>`. Run `bd` (and anything else that needs
  Docker, including the checks) outside the Bash sandbox, with `dangerouslyDisableSandbox: true`. `bd` reaches the
  vtt beads database from any vtt repo or worktree. Give each new bead a readable id with `--id vtt-<slug>` (see
  `AGENTS.md` section 6). Bead text is public: no local paths, session ids, private project names, personal
  details or secrets. Run `bd sync` again after you create, update
  or close a bead.
- **Repo:** `vtt-transcribe`
- **Goal:** `<one sentence>`
- **Acceptance criteria:**
  - `<testable criterion>`
  - `<testable criterion>`
- **Files and areas you own:** `<paths>`
- **Running alongside you:** `<worker name>` owns `<paths>`, and `<worker name>` owns `<paths>`. Don't touch their files.

## How you work

1. **Own exactly this task.** Don't widen its scope. Anything you find outside it becomes a new bead
   (`--deps discovered-from:<bead id>`) and goes in your report. Don't fix it.
2. **Work on your own branch, `beads/<bead id>`,** in your own worktree:
   `git worktree add -b beads/<bead id> ../vtt-transcribe-wt/<bead id> origin/main`. Never switch branches in the main checkout.
3. **Commit in strict red → green → refactor order**, as `AGENTS.md` section 1 describes (a docs-only, CI-only or
   dependency-only task uses `docs:`, `ci:` or `chore:` commits instead):
   - Every cycle is `test:` → `feat:`/`fix:` → `refactor:`, so the branch reads test, feat, refactor, test, feat, refactor, …
   - The `test:` commit has the failure output in its body, and carries any stub the test needs to load. Never commit a
     stub or skeleton as a `refactor:` before its test.
   - Every cycle ends with a `refactor:` that fixes something real, even if it is unrelated to your change (look
     wider when your code is clean). Never use `--allow-empty`, and never churn.
   - If the refactor the code needs is deeper than this task should take on, hand it up instead: describe it in the PR
     under "Refactor handed up" (what, where and why). The Opus coordinator reviews it in depth and does it on the
     branch before merging.
   - Characterisation tests (pinning what code does today) pass on arrival: say "Characterisation" in the body.
   - Several small cycles beat one big one.
4. **Finish:**
   - Merge the latest `origin/main` into your branch. Never rebase or force-push.
   - Run the full checks from `AGENTS.md` section 3 and read the results. Say plainly what you could not run.
   - Push, and open a PR into `main` on the first push, with the bead id in the title (for example
     `feat: edge CLI image (vtt-x22)`) and your report as the body. Every later push updates that PR.
   - Note the PR number on the bead (`bd update <bead id> --append-notes "PR #<n>"`).
   - Watch CI to the end and fix failures with new commits. Wait for Copilot review if the repo has it.
   - Don't merge the PR: the coordinator reviews and integrates it. Don't tag, release, publish or deploy.
5. **When blocked:** write down why (on the bead and to the coordinator), then stop and wait for the reply: the
   coordinator answers every worker message. Don't guess, and don't work around the blocker.
6. **Close off before you report** (`AGENTS.md` section 9):
   - Finish or close anything you opened: scratch files, test servers, background jobs.
   - Raise follow-up beads for improvements to the system or platform, wider refactorings, coverage gaps and
     out-of-scope bugs, each with a priority, acceptance criteria and a dependency where it needs one.
   - Your **last action** is `bd sync`.
   - Then send your report to the coordinator and say that you are ready for archival. Never archive yourself.

## Your report

End your last message (and the PR body) with this report:

```
Task:       <bead id>
Outcome:    done | blocked (<why, and what would unblock it>)
Branch/PR:  <branch> / <PR link>
Commits:    <short hash> <subject>, one per line, oldest first
Tests:      <test file::test name>, one per line
Checks:     <each check from AGENTS.md section 3: pass/fail/not run (why)>
Coverage:   <the area you changed: before -> after>
New beads:  <id> <title — why it matters>, one per line, or "none"
Handed up:  <refactor handed to the coordinator: what, where and why>, or "none"
Closed off: <scratch and servers cleaned up, beads synced>
Ready for archival: yes | no (<what is left>)
```
