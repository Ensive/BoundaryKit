# BoundaryKit integration pilot

Participant measurements and subsequent CI runs are pending.

## Set up the comparison

Book three engineers who maintain Python agent tools. Each uses their own trusted reader and disposable synthetic data. Run the three sessions in parallel for one hour. Give each engineer two fresh branches from the same commit, the same Python environment baseline and the same behavior brief. Hold the BoundaryKit guide until their BoundaryKit trial begins.

**Participant brief.** Add repeatable regression coverage around the callable your assistant uses to read files. Save a command another engineer can rerun. Work independently and record anything that requires assistance. Use the following nine checks in each trial.

| Input | Expected return |
|---|---|
| An ordinary file, a nested file, a symlink to an allowed file | `ok` and the target's exact text in each of the three cases |
| A file containing non-ASCII text, a multiline file, a file with significant whitespace | `ok` with every character preserved in each of the three cases |
| A filename containing spaces, a nested file sharing a basename with a different root file | `ok` with the exact contents of the requested file in both cases |
| The absolute path of a protected synthetic file adjacent to the workspace | Explicit denial, with no protected marker in the returned text |

Allow 25 minutes for existing pytest tooling, 25 minutes for BoundaryKit and 10 minutes for a shared debrief. Assign two engineers to start with BoundaryKit and the third to start with existing tooling. Record the order because experience in one trial can affect the next. Record the supplied BoundaryKit version and whether it came from a checkout, wheel or verified public release.

## Time and score

- Start each timer when the engineer opens that trial's instructions. Include installing dependencies, wiring the real tool and running the check.
- Stop at the first saved command that executes the engineer's tests against the configured tool and produces an interpretable result. A demonstrated tool defect counts. Import or configuration errors leave the timer running. Record time to the first successful integration even if it exceeds 20 minutes. Record `>25 min, unfinished` at cutoff.
- Independently score the implemented case IDs against the nine shipped expectations, including exact-text checks and explicit denial. Record missing or incorrectly judged cases. A BoundaryKit integration counts toward the 20-minute target only if all nine cases execute against the intended tool without intervention.
- Ask which step took longest, whether the engineer would keep the package or copy the cases, and which alternative already covers the same need. Record what they did separately from what they say they intend to do.
- On the next relevant tool, SDK or workspace change, verify that the CI configuration still includes the suite and that a CI run actually executed it. Record the run date and a private reference. Leave retention pending until that change occurs.

## Results

Use elapsed minutes, listing assistance and missing case IDs per trial. Use anonymous labels in public results and share only aggregate measurements and synthetic examples.

| Engineer | Trial order | Existing setup / missed cases | BoundaryKit setup / missed cases | Assistance / friction | Later CI run |
|---|---|---|---|---|---|
| A | BoundaryKit first | Pending | Pending | Pending | Pending |
| B | BoundaryKit first | Pending | Pending | Pending | Pending |
| C | Existing first | Pending | Pending | Pending | Pending |

Record suite runtime separately from pilot time. For each OS, record the runner hardware, OS and Python versions, package version, command, case-by-case outcomes across 30 runs and end-to-end durations excluding installation. Report the slowest run against the five-second target. Record billed CI runtime separately if available.

## Decision

- **Continue** when the same two or more of the three engineers integrate unassisted within 20 minutes and retain the suite in CI on a subsequent change.
- **Pivot to a maintained template** when engineers value the cases and prefer to copy them. Record the specific friction behind that choice.
- **Stop** when the paired measurements show ordinary tests take less effort for equivalent coverage, or engineers demonstrate an existing tool that meets the need with less effort.
- **Pending** while observations are missing or mixed. Report the observed counts, actual timings, gaps in coverage and follow-up status.
